//! Only the producer reads files, allocates, stretches and prepares the click.
//! The WASAPI callback consumes a bounded SPSC queue and owns the transport.
use crate::{grid::Grid, SR};
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use memmap2::Mmap;
use pyo3::{exceptions::PyRuntimeError, prelude::*};
use std::{
    fs::File,
    path::PathBuf,
    sync::{
        atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering::*},
        mpsc, Arc,
    },
    thread,
    time::Duration,
};
const UNIT: u64 = 1_000_000;
const SECOND: u64 = 44100 * UNIT;
type Note = (u64, u64, f64, f64);
type Stereo = [f32; 2];
#[derive(Default)]
struct Clock {
    phase: AtomicU64,
    version: AtomicU64,
    playing: AtomicBool,
    volume: AtomicU32,
    callbacks: AtomicU64,
    starved: AtomicU64,
    peak: AtomicU32,
    error: AtomicBool,
    frames: AtomicU64,
}
#[derive(Clone, Copy, Default)]
struct Frame {
    audio: Stereo,
    tick: f32,
    after: u64,
    version: u64,
    done: bool,
}
struct Device {
    queue: rtrb::Consumer<Frame>,
    preview: rtrb::Consumer<Stereo>,
    clock: Arc<Clock>,
    mute: bool,
    live: Option<u64>,
}
impl Device {
    fn render(&mut self, out: &mut [f32], channels: usize) {
        let c = &self.clock;
        let gain = f32::from_bits(c.volume.load(Relaxed));
        let version = c.version.load(Acquire);
        let mut pos = None;
        let mut ended = false;
        let mut peak = 0f32;
        let mut missing = false;
        for chunk in out.chunks_exact_mut(channels) {
            let mut y = self.preview.pop().unwrap_or_default();
            while !ended {
                if self.queue.peek().is_ok_and(|f| f.version > version) {
                    break;
                }
                let Ok(f) = self.queue.pop() else {
                    missing = true;
                    break;
                };
                if f.version != version {
                    continue;
                }
                y[0] += f.audio[0] + f.tick;
                y[1] += f.audio[1] + f.tick;
                pos = Some(f.after);
                ended = f.done;
                break;
            }
            for (ch, v) in chunk.iter_mut().enumerate() {
                let a = match (ch, channels) {
                    (0, 1) => (y[0] + y[1]) * 0.5,
                    (0, _) => y[0],
                    (1, _) => y[1],
                    _ => 0.,
                };
                let sample = (a * gain).clamp(-1., 1.);
                peak = peak.max(sample.abs());
                *v = if self.mute { 0. } else { sample };
            }
        }
        if version == c.version.load(Acquire) {
            if let Some(p) = pos {
                c.phase.store(p, Release)
            }
            if ended {
                c.playing.store(false, Release)
            }
            if pos.is_some() {
                self.live = Some(version)
            }
            if ended {
                self.live = None
            }
            if missing && self.live == Some(version) && c.playing.load(Acquire) {
                c.starved.fetch_add(1, Relaxed);
            }
        }
        c.callbacks.fetch_add(1, Relaxed);
        c.peak.fetch_max(peak.to_bits(), Relaxed);
        c.frames.fetch_max((out.len() / channels) as u64, Relaxed);
    }
}
struct Source {
    map: Mmap,
    gain: f32,
}
impl Source {
    fn open(path: PathBuf, gain: f32) -> PyResult<Self> {
        let file = File::open(path)?;
        if file.metadata()?.len() % 8 != 0 {
            return Err(PyRuntimeError::new_err("PCM layout"));
        }
        // Published PCM files are immutable. Keep the read-only mapping alive
        // until its render command is superseded on the producer thread.
        let map = unsafe { Mmap::map(&file) }?;
        Ok(Self { map, gain })
    }
}
struct Config {
    tracks: Vec<Source>,
    notes: Vec<Note>,
    click: Option<(Grid, f32)>,
    lo: u64,
    hi: u64,
    repeat: bool,
    speed: u64,
    pitch: i32,
    version: u64,
}
impl Config {
    fn mix(&self, l: usize, n: usize) -> Vec<Stereo> {
        let mut buf = vec![[0.; 2]; n];
        for src in &self.tracks {
            let data: &[Stereo] = bytemuck::cast_slice(&src.map);
            if l < data.len() {
                for (v, x) in buf.iter_mut().zip(&data[l..]) {
                    v[0] += x[0] * src.gain;
                    v[1] += x[1] * src.gain;
                }
            }
        }
        if !self.notes.is_empty() {
            const RELEASE: u64 = 1984;
            let end = l as u64 + n as u64;
            for &(start, stop, f, gain) in &self.notes {
                if start >= end {
                    break;
                }
                if stop + RELEASE <= l as u64 {
                    continue;
                }
                for t in start.max(l as u64)..end.min(stop + RELEASE) {
                    let j = (t - start) as f64;
                    let phase = f * j;
                    let env = (j / (44100. * 0.006)).min(1.)
                        * ((stop + RELEASE - 1 - t) as f64 / (RELEASE - 1) as f64).min(1.)
                        * (0.57 + 0.43 * (-j / (44100. * 0.38)).exp());
                    buf[t as usize - l][0] += (gain
                        * env
                        * (phase.sin() + 0.18 * (2. * phase).sin() + 0.06 * (3. * phase).sin()))
                        as f32;
                }
            }
            for v in &mut buf {
                *v = [v[0].tanh(); 2]
            }
        }
        buf
    }
}
struct Render {
    cfg: Config,
    phase: u64,
    rem: u64,
    rate: u64,
    carry: Vec<Stereo>,
    pending: Vec<Frame>,
    ix: usize,
}
impl Render {
    fn block(&mut self) -> bool {
        let c = &self.cfg;
        if self.phase >= c.hi {
            return false;
        }
        let transform = c.speed != UNIT || c.pitch != 0;
        let ratio = c.speed as f64 / UNIT as f64;
        let frames = (((c.hi - self.phase) as u128 * self.rate as u128)
            .saturating_sub(self.rem as u128))
        .div_ceil(c.speed as u128 * SR as u128) as u64;
        let n = frames.min(if transform { self.rate / 4 } else { 1024 }) as usize;
        if n == 0 {
            return false;
        }
        let x0 = self.phase as f64 / UNIT as f64;
        let step = ratio * SR as f64 / self.rate as f64;
        let mut audio;
        if transform {
            // Overlap adjacent, padded exact renders. No work on the device thread.
            let extra = if n as u64 == frames { 0 } else { 512 };
            let left = (x0 as usize).saturating_sub(6200);
            let scale = self.rate as f64 / SR as f64;
            let head = ((x0 - left as f64) / ratio).round() as usize;
            let need = head + ((n + extra) as f64 / scale).ceil() as usize + 6200;
            let input = c.mix(left, (need as f64 * ratio).round() as usize);
            let mut out = vec![[0.; 2]; need];
            let mut fx = signalsmith_stretch::Stretch::preset_default(2, 44100);
            fx.set_transpose_factor_semitones(c.pitch as f32, None);
            fx.exact(
                bytemuck::cast_slice::<_, f32>(&input),
                bytemuck::cast_slice_mut::<_, f32>(&mut out),
            );
            audio = (0..n + extra)
                .map(|i| lerp(&out, head as f64 + i as f64 / scale))
                .collect::<Vec<_>>();
            for (i, (v, old)) in audio.iter_mut().zip(&self.carry).enumerate() {
                let f = i as f32 / self.carry.len() as f32;
                for j in 0..2 {
                    v[j] = v[j] * f + old[j] * (1. - f)
                }
            }
            self.carry = audio.split_off(n);
        } else {
            let left = x0 as usize;
            let source = c.mix(left, (n as f64 * step).ceil() as usize + 2);
            audio = (0..n)
                .map(|i| lerp(&source, x0.fract() + i as f64 * step))
                .collect();
        }
        self.pending.clear();
        self.ix = 0;
        let t0 = self.phase as f64 / SECOND as f64;
        let ticks = c
            .click
            .as_ref()
            .map(|(g, level)| click(g, *level, t0, n, ratio, self.rate));
        for (i, &val) in audio.iter().enumerate() {
            self.rem += c.speed * 44100;
            self.phase += self.rem / self.rate;
            self.rem %= self.rate;
            let done = self.phase >= c.hi && !c.repeat;
            if self.phase >= c.hi {
                self.phase = if done {
                    c.hi
                } else {
                    c.lo + (self.phase - c.hi) % (c.hi - c.lo)
                }
            }
            self.pending.push(Frame {
                audio: val,
                tick: ticks.as_ref().map_or(0., |v| v[i]),
                after: self.phase,
                version: c.version,
                done,
            });
        }
        true
    }
}
fn lerp(x: &[Stereo], t: f64) -> Stereo {
    let i = t as usize;
    let u = t.fract() as f32;
    [
        x[i][0] * (1. - u) + x[i + 1][0] * u,
        x[i][1] * (1. - u) + x[i + 1][1] * u,
    ]
}
fn click(g: &Grid, level: f32, origin: f64, n: usize, speed: f64, rate: u64) -> Vec<f32> {
    let mut y = vec![0.; n];
    let start = (g.time_to_beat(origin - 0.046 * speed).floor() as i64).max(0);
    let end = g
        .time_to_beat(origin + n as f64 * speed / rate as f64)
        .ceil() as i64;
    for beat in start..=end {
        let k = ((g.beat_to_time(beat as f64) - origin) * rate as f64 / speed + 0.50000001).floor()
            as i64;
        let (hz, amp) = if beat % g.meter == 0 {
            (1980., 0.72)
        } else {
            (1160., 0.44)
        };
        for i in k.max(0)..(k + (rate as f64 * 0.045).round() as i64).min(n as i64) {
            let t = (i - k) as f64 / rate as f64;
            y[i as usize] +=
                level * (amp * (std::f64::consts::TAU * hz * t).cos() * (-125. * t).exp()) as f32;
        }
    }
    y
}
enum Cmd {
    Set(Config, Option<u64>),
    Pause,
    Audition(Vec<Stereo>),
    Stop,
}
fn run(
    rx: mpsc::Receiver<Cmd>,
    ready: mpsc::SyncSender<Result<u32, String>>,
    clock: Arc<Clock>,
    mute: bool,
) {
    let open = || -> Result<_, String> {
        let endpoint = cpal::default_host()
            .default_output_device()
            .ok_or("WASAPI output unavailable")?;
        let spec = endpoint
            .default_output_config()
            .map_err(|e| e.to_string())?;
        let channels = spec.channels() as usize;
        let rate = spec.sample_rate().0;
        let (tx, queue) = rtrb::RingBuffer::new((rate / 20) as usize);
        let (preview_tx, preview) = rtrb::RingBuffer::new(rate as usize / 25);
        let mut device = Device {
            queue,
            preview,
            clock: clock.clone(),
            mute,
            live: None,
        };
        let failed = clock.clone();
        let stream = endpoint
            .build_output_stream(
                &spec.config(),
                move |out: &mut [f32], _| device.render(out, channels),
                move |_| failed.error.store(true, Release),
                None,
            )
            .map_err(|e| e.to_string())?;
        Ok((stream, rate, tx, preview_tx))
    };
    let (stream, rate, mut tx, mut preview) = match open() {
        Ok(s) => s,
        Err(e) => {
            let _ = ready.send(Err(e));
            return;
        }
    };
    let _ = ready.send(Ok(rate));
    let mut active: Option<Render> = None;
    let mut started = false;
    let mut last = 0u64;
    let mut audition = Vec::<Stereo>::new();
    let mut played = 0usize;
    let mut idle = std::time::Instant::now();
    loop {
        let timeout = if active.is_some() || !audition.is_empty() {
            Duration::from_millis(1)
        } else {
            Duration::from_millis(250)
        };
        match rx.recv_timeout(timeout) {
            Ok(Cmd::Set(c, phase)) => {
                let x = phase.unwrap_or(last);
                let x = if x >= c.hi && !c.repeat && phase.is_none() {
                    active = None;
                    continue;
                } else if x >= c.hi || x < c.lo {
                    c.lo
                } else {
                    x
                };
                active = Some(Render {
                    cfg: c,
                    phase: x,
                    rem: 0,
                    rate: rate as u64,
                    carry: vec![],
                    pending: vec![],
                    ix: 0,
                });
                last = x;
            }
            Ok(Cmd::Pause) => {
                active = None;
                continue;
            }
            Ok(Cmd::Stop) | Err(mpsc::RecvTimeoutError::Disconnected) => return,
            Ok(Cmd::Audition(buf)) => {
                audition = buf;
                played = 0;
            }
            Err(mpsc::RecvTimeoutError::Timeout) => {}
        }
        if !audition.is_empty() {
            let count = (audition.len() - 1) * rate as usize / SR;
            while played < count && preview.slots() > 0 {
                if preview
                    .push(lerp(&audition, played as f64 * SR as f64 / rate as f64))
                    .is_err()
                {
                    break;
                }
                played += 1;
            }
            if played == count {
                audition = Vec::new();
            }
        }
        if let Some(r) = active.as_mut() {
            while tx.slots() > 0 {
                if r.ix >= r.pending.len() && !r.block() {
                    active = None;
                    break;
                }
                let f = r.pending[r.ix];
                if tx.push(f).is_err() {
                    break;
                }
                last = f.after;
                r.ix += 1;
            }
        }
        if active.is_some() || preview.slots() < rate as usize / 25 || clock.playing.load(Acquire) {
            idle = std::time::Instant::now();
        } else if idle.elapsed() > Duration::from_millis(450) {
            if started && stream.pause().is_ok() {
                started = false
            }
            continue;
        }
        if !started {
            if stream.play().is_err() {
                clock.error.store(true, Release);
                return;
            }
            started = true
        }
    }
}
#[pyclass]
pub struct Output {
    clock: Arc<Clock>,
    tx: mpsc::Sender<Cmd>,
    handle: Option<thread::JoinHandle<()>>,
    #[pyo3(get)]
    rate: u32,
}
impl Drop for Output {
    fn drop(&mut self) {
        let _ = self.tx.send(Cmd::Stop);
        if let Some(h) = self.handle.take() {
            let _ = h.join();
        }
    }
}
#[pymethods]
impl Output {
    #[new]
    fn new(py: Python<'_>, mute: bool) -> PyResult<Self> {
        let (tx, rx) = mpsc::channel();
        let (ready, init) = mpsc::sync_channel(1);
        let clock = Arc::new(Clock::default());
        let cb = clock.clone();
        let handle = thread::spawn(move || run(rx, ready, cb, mute));
        let rate = py
            .allow_threads(move || init.recv())
            .map_err(|e| PyRuntimeError::new_err(e.to_string()))?
            .map_err(PyRuntimeError::new_err)?;
        Ok(Self {
            clock,
            tx,
            handle: Some(handle),
            rate,
        })
    }
    fn volume(&self, v: f32) {
        self.clock.volume.store(v.to_bits(), Release)
    }
    fn state(&self) -> (u64, bool, bool) {
        (
            self.clock.phase.load(Acquire),
            self.clock.playing.load(Acquire),
            self.clock.error.load(Acquire),
        )
    }
    fn stats(&self) -> (u64, u64, f32, u64) {
        (
            self.clock.callbacks.load(Acquire),
            self.clock.starved.load(Acquire),
            f32::from_bits(self.clock.peak.load(Acquire)),
            self.clock.frames.load(Acquire),
        )
    }
    fn pause(&self) {
        self.clock.version.fetch_add(1, AcqRel);
        self.clock.playing.store(false, Release);
        let _ = self.tx.send(Cmd::Pause);
    }
    fn audition(&self, py: Python<'_>, notes: Vec<i32>, synth: bool) -> PyResult<()> {
        use rayon::prelude::*;
        if notes.is_empty() || notes.len() > 16 {
            return Ok(());
        }
        let buf = py.allow_threads(|| {
            crate::pool().install(|| {
                let gain = 0.52 / (notes.len() as f64).powf(0.65);
                let freq = notes
                    .iter()
                    .filter(|n| (0..=127).contains(*n))
                    .map(|n| std::f64::consts::TAU * 440. * 2f64.powf((*n - 69) as f64 / 12.))
                    .collect::<Vec<_>>();
                (0..SR * 18 / 10)
                    .into_par_iter()
                    .map(|i| {
                        let t = i as f64 / SR as f64;
                        let mut sample = 0.;
                        for &f in &freq {
                            let w = t * f;
                            sample += if synth {
                                (1..=6)
                                    .map(|j| (w * j as f64).sin() / j as f64)
                                    .sum::<f64>()
                                    * (t * 25.).min(1.)
                                    * (-1.55 * t).exp()
                            } else {
                                (w.sin()
                                    + 0.4 * (w * 2.002).sin() * (-3. * t).exp()
                                    + 0.19 * (w * 3.01).sin() * (-6. * t).exp())
                                    * (t * 150.).min(1.)
                                    * (-2.65 * t).exp()
                            };
                        }
                        [(sample * gain * ((1.8 - t) * 6.).clamp(0., 1.)) as f32; 2]
                    })
                    .collect::<Vec<_>>()
            })
        });
        self.tx
            .send(Cmd::Audition(buf))
            .map_err(|_| PyRuntimeError::new_err("WASAPI stream closed"))
    }
    #[allow(clippy::too_many_arguments)]
    #[pyo3(signature=(paths,notes,lo,hi,repeat,speed,pitch,click,level,phase))]
    fn configure(
        &self,
        paths: Vec<(PathBuf, f32)>,
        mut notes: Vec<Note>,
        lo: u64,
        hi: u64,
        repeat: bool,
        speed: u64,
        pitch: i32,
        click: Option<&Grid>,
        level: f32,
        phase: Option<u64>,
    ) -> PyResult<()> {
        if hi <= lo || hi > SECOND * 3601 || !(500000..=1750000).contains(&speed) {
            return Err(PyRuntimeError::new_err("transport range"));
        }
        let tracks = paths
            .into_iter()
            .map(|(p, g)| Source::open(p, g))
            .collect::<PyResult<_>>()?;
        notes.sort_by_key(|n| n.0);
        let version = if let Some(x) = phase {
            let v = self.clock.version.fetch_add(1, AcqRel) + 1;
            self.clock.phase.store(x, Release);
            v
        } else {
            self.clock.version.load(Acquire)
        };
        self.clock.playing.store(true, Release);
        let c = Config {
            tracks,
            notes,
            click: click.map(|g| (g.clone(), level)),
            lo,
            hi,
            repeat,
            speed,
            pitch,
            version,
        };
        self.tx
            .send(Cmd::Set(c, phase))
            .map_err(|_| PyRuntimeError::new_err("WASAPI stream closed"))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn loop_clock_with_rate_conversion() {
        let lo = 4410 * UNIT;
        let hi = lo + 5567 * UNIT;
        let mut r = Render {
            cfg: Config {
                tracks: vec![],
                notes: vec![(0, 44100, 0.05, 0.2)],
                click: None,
                lo,
                hi,
                repeat: true,
                speed: 1_275_000,
                pitch: 3,
                version: 2,
            },
            phase: lo,
            rem: 0,
            rate: 48000,
            carry: vec![],
            pending: vec![],
            ix: 0,
        };
        let mut index = 0u64;
        let mut peak = 0f32;
        for _ in 0..10 {
            assert!(r.block());
            for f in &r.pending {
                index += 1;
                assert_eq!(
                    f.after,
                    lo + (index * 1_275_000 * 44100 / 48000) % (hi - lo)
                );
                assert!(!f.done);
                peak = peak.max(f.audio[0].abs());
            }
        }
        assert!(peak > 0.01);
    }
    #[test]
    fn callback_clock() {
        let (mut tx, queue) = rtrb::RingBuffer::new(64);
        let (_, preview) = rtrb::RingBuffer::new(16);
        let clock = Arc::new(Clock::default());
        clock.volume.store(1f32.to_bits(), Release);
        for i in 0..32 {
            assert!(tx
                .push(Frame {
                    audio: [0.1, -0.1],
                    tick: if i == 5 { 0.5 } else { 0. },
                    after: (i + 1) * UNIT,
                    ..Default::default()
                })
                .is_ok())
        }
        let mut d = Device {
            queue,
            preview,
            clock,
            mute: false,
            live: None,
        };
        let mut y = [0.; 64];
        d.render(&mut y, 2);
        assert_eq!(d.clock.phase.load(Acquire), 32 * UNIT);
        assert_eq!(y[10], 0.6);
        assert_eq!(y[11], 0.4)
    }
    #[test]
    fn pulse_exact() {
        let g = Grid::new(vec![(0., 0.125, 60. / 127.985)], 4).unwrap();
        for sr in [44100, 48000] {
            let t = click(&g, 1., 0., sr as usize, 1., sr);
            let a = (0.125 * sr as f64).round() as usize;
            assert_eq!(t[a], 0.72);
            assert_eq!(t[a - 1], 0.)
        }
    }
}
