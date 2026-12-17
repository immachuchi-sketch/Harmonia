use crate::SR;
use numpy::PyReadonlyArray2;
use pyo3::{
    exceptions::{PyRuntimeError, PyValueError},
    prelude::*,
};
use std::{
    fs::File,
    io::{BufWriter, ErrorKind, Write},
    path::PathBuf,
};
use symphonia::core::{
    audio::SampleBuffer, errors::Error, formats::FormatOptions, io::MediaSourceStream, probe::Hint,
};

// Windowed sinc polyphase table. Retain the filter history across decoder packets.
struct Convert {
    table: Vec<[f32; 48]>,
    rate: usize,
    start: usize,
    dst: usize,
    data: Vec<[f32; 2]>,
}
impl Convert {
    fn new(rate: usize) -> Self {
        let cut = (SR as f64 / rate as f64).min(1.) * 0.97;
        let table = (0..1024)
            .map(|p| {
                let mut taps = [0f32; 48];
                for (i, v) in taps.iter_mut().enumerate() {
                    let t = i as f64 - 23. - p as f64 / 1024.;
                    let w = std::f64::consts::PI * t;
                    *v = ((if t == 0. { cut } else { (w * cut).sin() / w })
                        * (0.5 + 0.5 * (w / 24.).cos())) as f32
                }
                let k = taps.iter().sum::<f32>();
                for t in &mut taps {
                    *t /= k
                }
                taps
            })
            .collect();
        Self {
            table,
            rate,
            start: 0,
            dst: 0,
            data: vec![],
        }
    }
    fn push(&mut self, input: &[[f32; 2]], out: &mut Vec<[f32; 2]>, eof: bool) {
        self.data.extend_from_slice(input);
        let end = self.start + self.data.len();
        while self.dst * self.rate < end * SR {
            let j = self.dst * self.rate / SR;
            if !eof && j + 24 >= end {
                break;
            }
            let phase = (self.dst * self.rate % SR) * 1024 / SR;
            let mut y = [0f32; 2];
            for (i, &t) in self.table[phase].iter().enumerate() {
                let k = (j + i).saturating_sub(23).min(end - 1);
                let x = self.data[k - self.start];
                y[0] += t * x[0];
                y[1] += t * x[1];
            }
            out.push([y[0].clamp(-1., 1.), y[1].clamp(-1., 1.)]);
            self.dst += 1;
        }
        let drop = (self.dst * self.rate / SR)
            .saturating_sub(23 + self.start)
            .min(self.data.len());
        self.data.drain(..drop);
        self.start += drop;
    }
}
fn err(e: impl ToString) -> PyErr {
    PyRuntimeError::new_err(e.to_string())
}
#[pyfunction]
pub fn decode(
    py: Python<'_>,
    source: PathBuf,
    target: PathBuf,
    progress: Py<PyAny>,
) -> PyResult<usize> {
    py.allow_threads(move || {
        let mut hint = Hint::new();
        if let Some(ext) = source.extension() {
            hint.with_extension(ext.to_string_lossy().as_ref());
        }
        let media = MediaSourceStream::new(Box::new(File::open(source)?), Default::default());
        let mut fmt = symphonia::default::get_probe()
            .format(
                &hint,
                media,
                &FormatOptions {
                    enable_gapless: true,
                    ..Default::default()
                },
                &Default::default(),
            )
            .map_err(err)?
            .format;
        let track = fmt.default_track().ok_or_else(|| err("missing track"))?;
        let id = track.id;
        let mut dec = symphonia::default::get_codecs()
            .make(&track.codec_params, &Default::default())
            .map_err(err)?;
        let mut output = BufWriter::with_capacity(512 * 1024, File::create(target)?);
        let mut resample = None;
        let mut count = 0;
        let mut next = 0;
        let mut block = Vec::new();
        let mut out = Vec::new();
        let mut sr = 0;
        loop {
            let packet = match fmt.next_packet() {
                Ok(p) => p,
                Err(Error::IoError(e)) if e.kind() == ErrorKind::UnexpectedEof => break,
                Err(e) => return Err(err(e)),
            };
            if packet.track_id() != id {
                continue;
            }
            let data = dec.decode(&packet).map_err(err)?;
            let spec = *data.spec();
            let channels = spec.channels.count();
            if channels == 0 || channels > 2 || !(8000..=384000).contains(&spec.rate) {
                return Err(err("channel layout"));
            }
            if sr != 0 && sr != spec.rate {
                return Err(err("sample rate change"));
            }
            sr = spec.rate;
            let mut buf = SampleBuffer::<f32>::new(data.capacity() as u64, spec);
            buf.copy_interleaved_ref(data);
            block.clear();
            let clean = |v: f32| if v.is_finite() { v.clamp(-1., 1.) } else { 0. };
            block.extend(
                buf.samples()
                    .chunks_exact(channels)
                    .map(|x| [clean(x[0]), clean(x[channels - 1])]),
            );
            let write = if sr as usize == SR {
                &block
            } else {
                out.clear();
                resample
                    .get_or_insert_with(|| Convert::new(sr as usize))
                    .push(&block, &mut out, false);
                &out
            };
            output.write_all(bytemuck::cast_slice(write))?;
            count += write.len();
            if count >= next {
                Python::with_gil(|py| progress.call1(py, (count as f64 / SR as f64,)))?;
                next = count + SR;
            }
        }
        if let Some(mut conv) = resample {
            out.clear();
            conv.push(&[], &mut out, true);
            output.write_all(bytemuck::cast_slice(&out))?;
            count += out.len()
        }
        output.flush()?;
        if count == 0 {
            return Err(err("empty decode"));
        }
        Ok(count)
    })
}
#[pyfunction]
pub fn write_wav(
    py: Python<'_>,
    target: PathBuf,
    pcm: PyReadonlyArray2<'_, f32>,
    format: &str,
    cut: i64,
    progress: Py<PyAny>,
) -> PyResult<()> {
    let x = pcm.as_slice()?;
    if cut.unsigned_abs() > SR as u64 * 3600 {
        return Err(PyValueError::new_err("offset"));
    }
    let float = format == "float";
    let bits = if float {
        32
    } else if format == "wav24" {
        24
    } else {
        16
    };
    let spec = hound::WavSpec {
        channels: 2,
        sample_rate: SR as u32,
        bits_per_sample: bits,
        sample_format: if float {
            hound::SampleFormat::Float
        } else {
            hound::SampleFormat::Int
        },
    };
    py.allow_threads(move || {
        let mut w = hound::WavWriter::new(
            BufWriter::with_capacity(512 * 1024, File::create(target)?),
            spec,
        )
        .map_err(err)?;
        let first = cut.max(0) as usize;
        let fade = if first > 0
            && first * 2 < x.len()
            && x[first.saturating_sub(16) * 2..first * 2]
                .iter()
                .any(|v| v.abs() > 1e-5)
        {
            88.min(x.len() / 2 - first)
        } else {
            0
        };
        let scale = (1i32 << (bits - 1).min(24)) as f32;
        for i in cut..x.len() as i64 / 2 {
            if (i - cut) % (SR as i64 * 5) == 0 {
                Python::with_gil(|py| {
                    progress.call1(py, ((i - cut) as f64 / (x.len() as i64 / 2 - cut) as f64,))
                })?;
            }
            for ch in 0..2 {
                let mut v = if i < 0 { 0. } else { x[i as usize * 2 + ch] };
                if i - cut < fade as i64 {
                    v *= (i - cut) as f32 / (fade - 1).max(1) as f32
                }
                if float {
                    w.write_sample(v).map_err(err)?
                } else {
                    w.write_sample((v * scale).round().clamp(-scale, scale - 1.) as i32)
                        .map_err(err)?
                }
            }
        }
        w.finalize().map_err(err)
    })
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_packet_drift() {
        let x = vec![[0.3, -0.5]; 48000];
        let mut conv = Convert::new(48000);
        let mut out = vec![];
        for b in x.chunks(1152) {
            conv.push(b, &mut out, false)
        }
        conv.push(&[], &mut out, true);
        assert_eq!(out.len(), 44100);
        assert!(out.iter().all(|v| (v[0] - 0.3).abs() < 0.00001));
    }
}
