use pyo3::prelude::*;
use std::sync::OnceLock;
mod capture;
mod codec;
mod grid;
mod output;
mod stft;
mod wave;
use numpy::{IntoPyArray, PyArray2, PyReadonlyArray2, PyUntypedArrayMethods};
use rayon::prelude::*;
#[pyfunction]
fn magnitude<'py>(
    py: Python<'py>,
    x: PyReadonlyArray2<'py, f32>,
    n: usize,
    cols: usize,
) -> PyResult<Bound<'py, PyArray2<f32>>> {
    let width = x.shape()[1];
    let rows = x.shape()[0];
    if width == 0 || width > n || n > 65536 || cols == 0 || cols > n / 2 + 1 {
        return Err(pyo3::exceptions::PyValueError::new_err("FFT shape"));
    }
    let input = x.as_slice()?;
    let mut out = numpy::ndarray::Array2::zeros((rows, cols));
    py.allow_threads(|| {
        pool().install(|| {
            let fft = realfft::RealFftPlanner::<f32>::new().plan_fft_forward(n);
            out.as_slice_mut()
                .unwrap()
                .par_chunks_mut(cols)
                .zip(input.par_chunks(width))
                .for_each_init(
                    || {
                        (
                            fft.make_input_vec(),
                            fft.make_output_vec(),
                            fft.make_scratch_vec(),
                        )
                    },
                    |(buf, spec, scratch), (dst, src)| {
                        buf[..width].copy_from_slice(src);
                        buf[width..].fill(0.);
                        fft.process_with_scratch(buf, spec, scratch).unwrap();
                        for (v, c) in dst.iter_mut().zip(spec) {
                            *v = c.norm()
                        }
                    },
                );
        })
    });
    Ok(out.into_pyarray(py))
}
const SR: usize = 44100;
fn pool() -> &'static rayon::ThreadPool {
    static POOL: OnceLock<rayon::ThreadPool> = OnceLock::new();
    POOL.get_or_init(|| {
        rayon::ThreadPoolBuilder::new()
            .num_threads(
                std::thread::available_parallelism()
                    .map_or(2, |x| x.get().saturating_sub(2).clamp(1, 8)),
            )
            .build()
            .unwrap()
    })
}
#[pymodule]
fn harmonia_core(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<wave::Wave>()?;
    m.add_class::<grid::Grid>()?;
    m.add_function(wrap_pyfunction!(grid::transient, m)?)?;
    m.add_function(wrap_pyfunction!(grid::attacks, m)?)?;
    m.add_function(wrap_pyfunction!(codec::decode, m)?)?;
    m.add_function(wrap_pyfunction!(codec::write_wav, m)?)?;
    m.add_function(wrap_pyfunction!(magnitude, m)?)?;
    m.add_function(wrap_pyfunction!(stft::scnet_in, m)?)?;
    m.add_function(wrap_pyfunction!(stft::scnet_out, m)?)?;
    m.add_class::<capture::Capture>()?;
    m.add_class::<output::Output>()?;
    Ok(())
}
