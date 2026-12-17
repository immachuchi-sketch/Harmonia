use crate::SR;
use numpy::PyReadonlyArray2;
use pyo3::{exceptions::PyValueError, prelude::*};
use rayon::prelude::*;
use realfft::RealFftPlanner;
use std::{fs, path::PathBuf, sync::OnceLock};
type Bin = [f32; 3];
type Levels = Vec<Vec<Bin>>;
const N: usize = 1024;

fn merge(k: u8, a: Bin, b: Bin) -> Bin {
    match k {
        0 => [a[0].max(b[0]), a[1].min(b[1]), a[2] + b[2]],
        1 => [a[0] + b[0], a[1] + b[1], 0.],
        _ => [a[0].max(b[0]), a[1].max(b[1]), a[2].max(b[2])],
    }
}
fn peaks(x: &[f32]) -> Bin {
    let (mut hi, mut lo, mut e) = (-1f32, 1f32, 0f32);
    for &v in x {
        hi = hi.max(v);
        lo = lo.min(v);
        e += v * v
    }
    [hi, lo, e]
}
fn centroid(x: &[f32]) -> Vec<Bin> {
    let plan = RealFftPlanner::<f32>::new().plan_fft_forward(N);
    let hann: Vec<_> = (0..N)
        .map(|i| 0.5 - 0.5 * (std::f32::consts::TAU * i as f32 / (N - 1) as f32).cos())
        .collect();
    (0..x.len().div_ceil(N))
        .into_par_iter()
        .map_init(
            || {
                (
                    plan.make_input_vec(),
                    plan.make_output_vec(),
                    plan.make_scratch_vec(),
                    [0f32; N / 2 + 1],
                )
            },
            |(input, out, temp, power), idx| {
                let center = (idx * N / 2 + N / 4).min(x.len() / 2 - 1);
                for ch in 0..2 {
                    for i in 0..N {
                        let j = (center + i).wrapping_sub(N / 2);
                        input[i] = if j < x.len() / 2 {
                            x[j * 2 + ch] * hann[i]
                        } else {
                            0.
                        };
                    }
                    plan.process_with_scratch(input, out, temp).unwrap();
                    for i in 1..out.len() {
                        if ch == 0 {
                            power[i] = out[i].norm_sqr()
                        } else {
                            power[i] += out[i].norm_sqr()
                        }
                    }
                }
                let (mut m, mut h) = (0., 0.);
                for (i, v) in power.iter().enumerate().skip(1) {
                    let w = v.powf(0.68);
                    m += w;
                    h += w * i as f32;
                }
                [m, h * SR as f32 / N as f32, 0.]
            },
        )
        .collect()
}
// Butterworth 180 Hz and 3200 Hz crossovers. Warm each independent block
// with the previous 4096 samples to keep the same phase during a pan.
const SOS: [[f32; 5]; 8] = [
    [
        2.6150362e-8,
        5.2300724e-8,
        2.6150362e-8,
        -1.9530723,
        0.9537147,
    ],
    [1., 2., 1., -1.9799132, 0.98056453],
    [
        0.0012929073,
        0.0025858146,
        0.0012929073,
        -1.343133,
        0.46697274,
    ],
    [1., 2., 1., -1.5648594, 0.73787594],
    [1., -2., 1., -1.9492863, 0.9500694],
    [1., -2., 1., -1.9814657, 0.9821354],
    [0.5477917, -1.0955834, 0.5477917, -1.2764722, 0.4216906],
    [1., -2., 1., -1.5367757, 0.7116077],
];
#[inline(always)]
fn sos(x: f32, f: usize, ch: usize, z: &mut [[[f32; 2]; 2]; 8]) -> f32 {
    let b = SOS[f];
    let s = &mut z[f][ch];
    let y = x * b[0] + s[0];
    s[0] = x * b[1] + s[1] - b[3] * y;
    s[1] = x * b[2] - b[4] * y;
    y
}
fn bands(x: &[f32]) -> Vec<Bin> {
    let mut bins = vec![[0f32; 3]; x.len().div_ceil(128)];
    bins.par_chunks_mut(1024).enumerate().for_each(|(id, b)| {
        let a = id * 65536;
        let mut z = [[[0.; 2]; 2]; 8];
        for i in a.saturating_sub(4096)..(a + b.len() * 64).min(x.len() / 2) {
            for ch in 0..2 {
                let v = x[2 * i + ch];
                let low = sos(sos(v, 0, ch, &mut z), 1, ch, &mut z);
                let mh = sos(sos(v, 2, ch, &mut z), 3, ch, &mut z);
                let mid = sos(sos(mh, 4, ch, &mut z), 5, ch, &mut z);
                let hi = sos(sos(v, 6, ch, &mut z), 7, ch, &mut z);
                if i >= a {
                    let r = &mut b[(i - a) / 64];
                    r[0] = r[0].max(low.abs());
                    r[1] = r[1].max(mid.abs());
                    r[2] = r[2].max(hi.abs());
                }
            }
        }
    });
    bins
}
fn levels(base: Vec<Bin>, mode: u8) -> Levels {
    let mut v = vec![base];
    while v.len() < 4 && v.last().unwrap().len() > 1 {
        let next = v
            .last()
            .unwrap()
            .chunks(4)
            .map(|x| x.iter().copied().reduce(|a, b| merge(mode, a, b)).unwrap())
            .collect();
        v.push(next)
    }
    v
}
fn range(v: &Levels, mode: u8, mut i: usize, end: usize) -> Bin {
    let mut total = None;
    while i < end {
        let mut k = 0;
        let mut step = 1;
        while k + 1 < v.len() && i % (step * 4) == 0 && i + step * 4 <= end {
            step *= 4;
            k += 1
        }
        let b = v[k][i / step];
        total = Some(total.map_or(b, |a| merge(mode, a, b)));
        i += step;
    }
    total.unwrap_or_default()
}
fn load(path: &PathBuf, n: usize) -> Option<Vec<Bin>> {
    let size = n.checked_mul(12)?;
    if fs::metadata(path).ok()?.len() as usize > size * 2 + 128 {
        return None;
    }
    let bytes = fs::read(path).ok()?;
    if bytes.len() < 8 || &bytes[..4] != b"HW03" {
        return None;
    }
    let mut v = vec![[0.; 3]; n];
    let raw = bytemuck::cast_slice_mut(&mut v);
    let written = lz4_flex::block::decompress_into(&bytes[8..], raw).ok()?;
    if written != size || crc32fast::hash(raw) != u32::from_le_bytes(bytes[4..8].try_into().ok()?) {
        return None;
    }
    Some(v)
}
fn persist(path: &PathBuf, bins: &[Bin]) {
    let raw = bytemuck::cast_slice(bins);
    let mut encoded = b"HW03".to_vec();
    encoded.extend(crc32fast::hash(raw).to_le_bytes());
    encoded.extend(lz4_flex::block::compress(raw));
    let tmp = path.with_extension(format!("{}.part", std::process::id()));
    if fs::write(&tmp, encoded).is_ok() {
        let _ = fs::rename(&tmp, path);
    }
    let _ = fs::remove_file(tmp);
}
#[pyclass]
pub struct Wave {
    prefix: Option<PathBuf>,
    length: usize,
    layers: [OnceLock<Levels>; 3],
}
impl Wave {
    fn get(&self, x: &[f32], mode: u8) -> &Levels {
        // Only the requesting thread may wait on OnceLock. A worker blocked
        // here can be holding the parallel job that would finish this layer.
        self.layers[mode as usize].get_or_init(|| {
            let path = self
                .prefix
                .as_ref()
                .map(|p| p.with_extension(format!("{mode}.hw3")));
            let n = self.length.div_ceil(if mode == 1 { 512 } else { 64 });
            if let Some(b) = path.as_ref().and_then(|p| load(p, n)) {
                return levels(b, mode);
            }
            let b = crate::pool().install(|| match mode {
                1 => centroid(x),
                2 => bands(x),
                _ => x.par_chunks(128).map(peaks).collect(),
            });
            if let Some(path) = path {
                persist(&path, &b)
            }
            levels(b, mode)
        })
    }
    fn render(&self, x: &[f32], a: usize, b: usize, n: usize, mode: u8) -> Vec<Vec<i32>> {
        let amp = self.get(x, 0);
        let extra = (mode != 0).then(|| self.get(x, mode));
        let col = |i: usize| {
            let l = a + i * (b - a) / n;
            let r = a + (i + 1) * (b - a) / n;
            let first = l.div_ceil(64);
            let last = r / 64;
            let y = if first >= last {
                peaks(&x[2 * l..2 * r])
            } else {
                let mut p = range(amp, 0, first, last);
                if l < first * 64 {
                    p = merge(0, p, peaks(&x[2 * l..2 * first * 64]))
                }
                if last * 64 < r {
                    p = merge(0, p, peaks(&x[2 * last * 64..2 * r]))
                }
                p
            };
            let mut row = Vec::with_capacity(6);
            for v in [y[0], y[1], (y[2] / (2 * (r - l)) as f32).sqrt()] {
                row.push((v.clamp(-1., 1.) * 30000.).round_ties_even() as i32)
            }
            if let Some(z) = extra {
                let w = if mode == 1 { 512 } else { 64 };
                let v = range(z, mode, l / w, r.div_ceil(w));
                if mode == 1 {
                    row.push((v[1] / v[0].max(1e-9)).round() as i32)
                } else {
                    for t in v {
                        row.push((t * 30000.).round() as i32)
                    }
                }
            }
            row
        };
        if b - a > 1_000_000 {
            crate::pool().install(|| (0..n).into_par_iter().map(col).collect())
        } else {
            (0..n).map(col).collect()
        }
    }
}
#[pymethods]
impl Wave {
    #[new]
    #[pyo3(signature=(length,prefix=None))]
    fn new(length: usize, prefix: Option<PathBuf>) -> Self {
        Self {
            prefix,
            length,
            layers: Default::default(),
        }
    }
    fn columns(
        &self,
        py: Python<'_>,
        pcm: PyReadonlyArray2<'_, f32>,
        a: usize,
        b: usize,
        bins: usize,
        style: &str,
    ) -> PyResult<Vec<Vec<i32>>> {
        let x = pcm.as_slice()?;
        if x.len() != self.length.saturating_mul(2) || b > self.length || a >= b {
            return Err(PyValueError::new_err("PCM bounds"));
        }
        let mode = match style {
            "off" => 0,
            "multiband" => 2,
            _ => 1,
        };
        Ok(py.allow_threads(|| self.render(x, a, b, bins.clamp(32, 4800).min(b - a), mode)))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn pyramid() {
        let mut pcm = vec![0.; 10_000 * 2];
        pcm[7171] = -0.75;
        pcm[7170] = 0.9;
        let p = Wave::new(10000, None);
        for mode in 0..3 {
            let r = p.render(&pcm, 0, 10000, 40, mode);
            assert_eq!(r[14][0], 27000);
            assert_eq!(r[14][1], -22500)
        }
    }
    #[test]
    fn overlapping_first_draws() {
        use std::{
            sync::{mpsc, Arc, Barrier},
            thread,
            time::Duration,
        };
        let n = 1_100_017;
        let pcm = Arc::new(vec![0.4f32; n * 2]);
        let wave = Arc::new(Wave::new(n, None));
        let clients = crate::pool().current_num_threads() + 4;
        let start = Arc::new(Barrier::new(clients));
        let (tx, rx) = mpsc::channel();
        for i in 0..clients {
            let (wave, pcm, start, tx) = (wave.clone(), pcm.clone(), start.clone(), tx.clone());
            thread::spawn(move || {
                start.wait();
                let mode = (i % 3) as u8;
                let result =
                    wave.render(&pcm, 0, if i % 2 == 0 { n } else { n / 2 }, 600 + i, mode);
                assert_eq!(result.len(), 600 + i);
                assert_eq!(result[0].len(), [3, 4, 6][mode as usize]);
                assert_eq!(result[0][0], 12000);
                tx.send(()).unwrap();
            });
        }
        drop(tx);
        for _ in 0..clients {
            rx.recv_timeout(Duration::from_secs(10))
                .expect("wave request stalled");
        }
    }

    #[test]
    fn antiphase() {
        let x = (0..44100)
            .flat_map(|j| {
                let y = (j as f32 * std::f32::consts::TAU * 1000. / 44100.).sin();
                [y, -y]
            })
            .collect::<Vec<f32>>();
        let c = centroid(&x);
        assert!((c[32][1] / c[32][0] - 1000.).abs() < 5.);
        assert!(bands(&x)[300][1] > 0.8);
    }
}
