//! Rectangular, orthonormal 4096-point transform used by the SCNet ONNX export.
use numpy::{ndarray::Array2, IntoPyArray, PyArray2, PyReadonlyArray2, PyUntypedArrayMethods};
use pyo3::{exceptions::PyValueError, prelude::*};
use rayon::prelude::*;
use realfft::RealFftPlanner;
const N: usize = 4096;
const H: usize = 1024;
const F: usize = N / 2 + 1;
const T: usize = 476;
const LEN: usize = H * (T - 1);

#[pyfunction]
pub fn scnet_in<'py>(
    py: Python<'py>,
    x: PyReadonlyArray2<'py, f32>,
) -> PyResult<Bound<'py, PyArray2<f32>>> {
    if x.shape() != [2, LEN] {
        return Err(PyValueError::new_err("Expected stereo SCNet block"));
    }
    let data = x.as_slice()?;
    let mut result = Array2::<f32>::zeros((4 * F, T));
    py.allow_threads(|| {
        crate::pool().install(|| {
            let plan = RealFftPlanner::<f32>::new().plan_fft_forward(N);
            result
                .as_slice_mut()
                .unwrap()
                .par_chunks_mut(2 * F * T)
                .zip(data.par_chunks(LEN))
                .for_each(|(out, channel)| {
                    let mut buf = plan.make_input_vec();
                    let mut freq = plan.make_output_vec();
                    let mut scratch = plan.make_scratch_vec();
                    for t in 0..T {
                        for (j, v) in buf.iter_mut().enumerate() {
                            let p = (t * H + j).abs_diff(N / 2);
                            *v = channel[if p >= LEN { 2 * LEN - 2 - p } else { p }];
                        }
                        plan.process_with_scratch(&mut buf, &mut freq, &mut scratch)
                            .unwrap();
                        for (i, c) in freq.iter().enumerate() {
                            out[i * T + t] = c.re / 64.;
                            out[(F + i) * T + t] = c.im / 64.;
                        }
                    }
                })
        })
    });
    Ok(result.into_pyarray(py))
}

#[pyfunction]
pub fn scnet_out<'py>(
    py: Python<'py>,
    x: PyReadonlyArray2<'py, f32>,
) -> PyResult<Bound<'py, PyArray2<f32>>> {
    if x.shape() != [16 * F, T] {
        return Err(PyValueError::new_err("Expected four stereo planes"));
    }
    let data = x.as_slice()?;
    let mut result = Array2::<f32>::zeros((8, LEN));
    py.allow_threads(|| {
        crate::pool().install(|| {
            let plan = RealFftPlanner::<f32>::new().plan_fft_inverse(N);
            result
                .as_slice_mut()
                .unwrap()
                .par_chunks_mut(LEN)
                .zip(data.par_chunks(2 * F * T))
                .for_each(|(out, channel)| {
                    let mut buf = plan.make_output_vec();
                    let mut freq = plan.make_input_vec();
                    let mut scratch = plan.make_scratch_vec();
                    for t in 0..T {
                        for (i, c) in freq.iter_mut().enumerate() {
                            c.re = channel[i * T + t];
                            c.im = channel[(F + i) * T + t];
                        }
                        freq[0].im = 0.;
                        freq[F - 1].im = 0.;
                        plan.process_with_scratch(&mut freq, &mut buf, &mut scratch)
                            .unwrap();
                        let start = (t * H).saturating_sub(N / 2);
                        let end = LEN.min(t * H + N / 2);
                        for j in start..end {
                            out[j] += buf[j + N / 2 - t * H]
                        }
                    }
                    for (i, v) in out.iter_mut().enumerate() {
                        *v /= if i < H || i >= LEN - H { 192. } else { 256. };
                    }
                })
        })
    });
    Ok(result.into_pyarray(py))
}
