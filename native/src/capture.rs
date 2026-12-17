//! WASAPI loopback. Disk writes and WAV finalization run outside the callback.
use cpal::traits::{DeviceTrait, HostTrait, StreamTrait};
use pyo3::{exceptions::PyRuntimeError, prelude::*};
use std::{
    path::PathBuf,
    sync::{
        atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering::*},
        mpsc, Arc,
    },
    thread,
    time::Duration,
};
#[derive(Default)]
struct Progress {
    power: AtomicU32,
    stop: AtomicBool,
    failed: AtomicBool,
    frames: AtomicU64,
}
struct Sink {
    queue: rtrb::Producer<f32>,
    flags: Arc<Progress>,
}
impl Sink {
    fn push(&mut self, x: &[f32]) {
        if self.flags.stop.load(Acquire) {
            return;
        }
        if x.len() > self.queue.slots() {
            self.flags.failed.store(true, Release);
            return;
        }
        for &v in x {
            let _ = self.queue.push(v);
        }
    }
}
type Ready = Result<(String, u32), String>;
fn record(
    path: PathBuf,
    input: Option<String>,
    flags: Arc<Progress>,
    ready: mpsc::SyncSender<Ready>,
) -> Result<(), String> {
    let host = cpal::default_host();
    let mic = input.is_some();
    let device = match input {
        None => host.default_output_device(),
        Some(name) if name.is_empty() => host.default_input_device(),
        Some(name) => host
            .input_devices()
            .map_err(|e| e.to_string())?
            .find(|d| d.name().is_ok_and(|n| n == name)),
    }
    .ok_or("WASAPI endpoint unavailable")?;
    let spec = if mic {
        device.default_input_config()
    } else {
        device.default_output_config()
    }
    .map_err(|e| e.to_string())?;
    let rate = spec.sample_rate().0;
    let channels = spec.channels();
    let (queue, mut reader) = rtrb::RingBuffer::new((rate as usize * channels as usize) / 2);
    let mut sink = Sink {
        queue,
        flags: flags.clone(),
    };
    let err = flags.clone();
    // CPAL enables AUDCLNT_STREAMFLAGS_LOOPBACK for input on a render endpoint.
    let stream = device
        .build_input_stream(
            &spec.config(),
            move |buf: &[f32], _| sink.push(buf),
            move |_| err.failed.store(true, Release),
            None,
        )
        .map_err(|e| e.to_string())?;
    let mut writer = hound::WavWriter::create(
        path,
        hound::WavSpec {
            channels,
            sample_rate: rate,
            bits_per_sample: 16,
            sample_format: hound::SampleFormat::Int,
        },
    )
    .map_err(|e| e.to_string())?;
    stream.play().map_err(|e| e.to_string())?;
    let _ = ready.send(Ok((
        device.name().unwrap_or_else(|_| "WASAPI".into()),
        rate,
    )));
    let mut count = 0u64;
    let mut power = 0f32;
    let decay = 1. / (rate as f32 * channels as f32 * 0.05);
    let max = (rate as u64 * if mic { 300 } else { 3600 })
        .min((u32::MAX as u64 - 128) / (2 * channels as u64))
        * channels as u64;
    let mut stream = Some(stream);
    loop {
        if flags.stop.load(Acquire) || flags.failed.load(Acquire) {
            drop(stream.take());
        }
        while count < max {
            let Ok(x) = reader.pop() else { break };
            if mic {
                power += decay * (x * x - power)
            }
            writer
                .write_sample((x * 32768.).round() as i16)
                .map_err(|e| e.to_string())?;
            count += 1;
        }
        flags.power.store(power.to_bits(), Release);
        flags.frames.store(count / channels as u64, Release);
        if stream.is_none() || count >= max {
            break;
        }
        thread::sleep(Duration::from_millis(4));
    }
    writer.finalize().map_err(|e| e.to_string())?;
    if flags.failed.load(Acquire) {
        Err("WASAPI loopback overrun or device error".into())
    } else {
        Ok(())
    }
}
#[pyclass]
pub struct Capture {
    #[pyo3(get)]
    name: String,
    #[pyo3(get)]
    rate: u32,
    flags: Arc<Progress>,
    handle: Option<thread::JoinHandle<Result<(), String>>>,
}
impl Drop for Capture {
    fn drop(&mut self) {
        self.flags.stop.store(true, Release);
        if let Some(h) = self.handle.take() {
            let _ = h.join();
        }
    }
}
#[pymethods]
impl Capture {
    #[new]
    #[pyo3(signature=(path,input=None))]
    fn new(py: Python<'_>, path: PathBuf, input: Option<String>) -> PyResult<Self> {
        let flags = Arc::new(Progress::default());
        let f = flags.clone();
        let (tx, rx) = mpsc::sync_channel(1);
        let handle = thread::spawn(move || {
            let r = record(path, input, f.clone(), tx.clone());
            if let Err(e) = &r {
                let _ = tx.try_send(Err(e.clone()));
            }
            f.stop.store(true, Release);
            r
        });
        let (name, rate) = py
            .allow_threads(move || rx.recv())
            .map_err(|_| PyRuntimeError::new_err("WASAPI disconnected"))?
            .map_err(PyRuntimeError::new_err)?;
        Ok(Self {
            name,
            rate,
            flags,
            handle: Some(handle),
        })
    }
    #[getter]
    fn samples(&self) -> u64 {
        self.flags.frames.load(Acquire)
    }
    #[getter]
    fn level(&self) -> f32 {
        (1. + 10.
            * f32::from_bits(self.flags.power.load(Acquire))
                .max(1e-12)
                .log10()
            / 54.)
            .clamp(0., 1.)
    }
    #[getter]
    fn failed(&self) -> bool {
        self.flags.failed.load(Acquire)
    }
    fn is_set(&self) -> bool {
        self.flags.stop.load(Acquire)
    }
    fn finish(&mut self, py: Python<'_>) -> PyResult<()> {
        self.flags.stop.store(true, Release);
        if let Some(h) = self.handle.take() {
            py.allow_threads(move || h.join())
                .map_err(|_| PyRuntimeError::new_err("WASAPI stopped"))?
                .map_err(PyRuntimeError::new_err)?;
        }
        Ok(())
    }
}
#[test]
fn packets_are_atomic() {
    let (queue, mut rx) = rtrb::RingBuffer::new(3);
    let mut s = Sink {
        queue,
        flags: Arc::default(),
    };
    s.push(&[0.25, -0.5]);
    s.push(&[1., 1.]);
    assert!(s.flags.failed.load(Acquire));
    assert_eq!(rx.pop(), Ok(0.25));
    assert_eq!(rx.pop(), Ok(-0.5));
    assert!(rx.pop().is_err());
}
