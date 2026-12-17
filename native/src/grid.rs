use crate::SR;
use numpy::PyReadonlyArray2;
use pyo3::{exceptions::PyValueError, prelude::*};
use rayon::prelude::*;

#[derive(Clone)]
#[pyclass]
pub struct Grid {
    pub points: Vec<(f64, f64, f64)>,
    pub meter: i64,
}
type Event = (f64, f64, Vec<i32>);
#[pymethods]
impl Grid {
    #[new]
    pub fn new(points: Vec<(f64, f64, f64)>, meter: i64) -> PyResult<Self> {
        if meter < 1
            || points.is_empty()
            || points
                .iter()
                .any(|(b, t, s)| !(b.is_finite() && t.is_finite() && s.is_finite() && *s > 0.))
        {
            return Err(PyValueError::new_err("grid"));
        }
        Ok(Self { points, meter })
    }
    pub fn time_to_beat(&self, t: f64) -> f64 {
        let (b, start, dt) =
            self.points[self.points.partition_point(|p| p.1 <= t).saturating_sub(1)];
        b + (t - start) / dt
    }
    pub fn beat_to_time(&self, b: f64) -> f64 {
        let (first, t, dt) =
            self.points[self.points.partition_point(|p| p.0 <= b).saturating_sub(1)];
        t + (b - first) * dt
    }
    pub fn snap(&self, t: f64, unit: f64) -> f64 {
        self.beat_to_time((self.time_to_beat(t) / unit + 0.5).floor() * unit)
    }
    fn polish(
        &self,
        notes: Vec<Event>,
        step: f64,
        duration: f64,
        minimum: f64,
        key: i32,
        minor: bool,
        mode: &str,
    ) -> Vec<(usize, f64, f64, Vec<i32>)> {
        let allowed = if minor {
            [0, 2, 3, 5, 7, 8, 10]
        } else {
            [0, 2, 4, 5, 7, 9, 11]
        };
        let ok = |n: i32| (0..=127).contains(&n) && allowed.contains(&(n - key).rem_euclid(12));
        let mut result = Vec::new();
        for (i, (start, end, ns)) in notes.into_iter().enumerate() {
            if (end - start) * 1000. + 1e-6 < minimum {
                continue;
            }
            let (mut a, mut b) = (start, end);
            if step > 0. {
                a = self.snap(start, step).max(0.);
                if a >= duration {
                    a = self.beat_to_time(self.time_to_beat(a) - step).max(0.)
                }
                b = (a + end - start).min(duration)
            }
            let mut v = vec![];
            for n in ns {
                let value = if mode == "off" || ok(n) {
                    Some(n)
                } else if mode == "filter" {
                    None
                } else {
                    [n - 1, n + 1].into_iter().find(|n| ok(*n))
                };
                if let Some(p) = value {
                    if !v.contains(&p) {
                        v.push(p)
                    }
                }
            }
            if !v.is_empty() {
                result.push((i, a, b, v))
            }
        }
        result
    }
}
#[pyfunction]
pub fn transient(pcm: PyReadonlyArray2<'_, f32>, at: f64, radius: f64) -> PyResult<f64> {
    let x = pcm.as_slice()?;
    let c = (at * SR as f64).round() as usize;
    let r = (radius * SR as f64).round().min(44100.) as usize;
    if c >= x.len() / 2 {
        return Ok(at);
    }
    let a = c.saturating_sub(r);
    let b = (c + r + 1).min(x.len() / 2);
    let level = |i: usize| x[2 * i].abs().max(x[2 * i + 1].abs());
    let max = (a..b).map(level).fold(0., f32::max);
    if max < 1e-5 {
        return Ok(at);
    }
    let mut peaks: Vec<usize> = (a..b)
        .filter(|&i| {
            level(i) >= max * 0.25
                && (i == a || level(i - 1) < level(i))
                && (i + 1 == b || level(i) >= level(i + 1))
        })
        .collect();
    peaks.sort_unstable_by(|&i, &j| level(j).total_cmp(&level(i)));
    let mut found: Vec<usize> = Vec::new();
    for i in peaks {
        if found.iter().any(|j| i.abs_diff(*j) < 396) {
            continue;
        }
        let low = |mut left: usize, right: usize| {
            let mut v = level(i);
            while left < right {
                v = v.min(level(left));
                left += 1;
            }
            v
        };
        if (i > a + 396 && low(i - 396, i) > level(i) - 0.25 * max)
            || (i + 396 < b && low(i, i + 396) > level(i) - 0.25 * max)
        {
            continue;
        }
        found.push(i)
    }
    Ok(found
        .into_iter()
        .min_by_key(|&j| j.abs_diff(c))
        .map_or(at, |j| j as f64 / SR as f64))
}
fn median(x: &mut [f64]) -> f64 {
    x.sort_unstable_by(f64::total_cmp);
    (x[x.len() / 2] + x[(x.len() - 1) / 2]) * 0.5
}
#[pyfunction]
pub fn attacks(py: Python<'_>, pcm: PyReadonlyArray2<'_, f32>) -> PyResult<(Vec<f64>, Vec<f64>)> {
    let x = pcm.as_slice()?;
    Ok(py.allow_threads(|| crate::pool().install(|| detect(x))))
}
fn detect(x: &[f32]) -> (Vec<f64>, Vec<f64>) {
    let length = x.len() / 2;
    let mut power = [0f64; 2];
    for i in (0..length).step_by(23) {
        for j in 0..2 {
            power[j] += (x[2 * i + j] as f64).powi(2)
        }
    }
    let ch = usize::from(power[1] > power[0]);
    let s = |i: usize| x[i * 2 + ch] as f64;
    let diff = |i: usize| {
        (s(i) - if i > 0 { 2. * s(i - 1) } else { 0. } + if i > 1 { s(i - 2) } else { 0. }).abs()
    };
    let energy: Vec<_> = (0..length / 64)
        .into_par_iter()
        .map(|k| (k * 64..k * 64 + 64).map(diff).sum::<f64>() / 64.)
        .collect();
    let rise: Vec<_> = energy
        .iter()
        .enumerate()
        .map(|(i, &v)| {
            if i == 0 {
                v
            } else {
                (v - energy[i - 1]).max(0.)
            }
        })
        .collect();
    let mut sorted = rise.clone();
    let max = sorted.iter().copied().fold(0., f64::max);
    if max < 1e-5 {
        return (vec![], vec![]);
    }
    let j = (sorted.len() - 1) * 93 / 100;
    let threshold = (max * 0.045).max(*sorted.select_nth_unstable_by(j, f64::total_cmp).1);
    let mut peaks: Vec<_> = (0..rise.len())
        .filter(|&i| {
            rise[i] >= threshold
                && (i == 0 || rise[i] > rise[i - 1])
                && (i + 1 == rise.len() || rise[i] >= rise[i + 1])
        })
        .collect();
    peaks.sort_by(|&i, &j| rise[j].total_cmp(&rise[i]));
    let mut used = vec![false; rise.len()];
    peaks.retain(|&i| {
        if used[i] {
            return false;
        }
        used[i.saturating_sub(58)..(i + 59).min(rise.len())].fill(true);
        true
    });
    peaks.sort_unstable();
    let mut ts = Vec::new();
    let mut weights = Vec::new();
    for k in peaks {
        let a = k * 64;
        let lo = a.saturating_sub(64);
        let mut y: Vec<_> = (lo..a + 64).map(diff).collect();
        if lo != 0 {
            y[..2].fill(0.)
        }
        let noise = if a == 0 {
            0.
        } else {
            median(&mut y[..32].to_vec())
        };
        let h = (6. * noise).max(y.iter().copied().fold(0., f64::max) * 0.025);
        let mut i = lo + y.iter().position(|&v| v >= h).unwrap_or(0);
        if i > 256 {
            let z = i - 256;
            let end = (i + 128).min(length);
            let peak = (z..end).map(|j| s(j).abs()).fold(0., f64::max);
            if peak > 0. && (z..z + 128).all(|j| s(j).abs() < peak * 0.005) {
                i = (z..end).find(|&j| s(j).abs() >= peak * 0.25).unwrap_or(i);
            }
        }
        ts.push(i as f64 / SR as f64);
        weights.push(rise[k]);
    }
    (ts, weights)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn round_trip() {
        let g = Grid::new(
            vec![
                (0., 0.123, 60. / 127.985),
                (128., 0.123 + 128. * 60. / 127.985, 60. / 141.23),
            ],
            4,
        )
        .unwrap();
        for i in 0..60001 {
            let t = i as f64 / 100.;
            assert!((g.beat_to_time(g.time_to_beat(t)) - t).abs() < 1e-10)
        }
    }
    #[test]
    fn onset() {
        let mut data = vec![0f32; SR * 2];
        data[16584] = 1.;
        assert_eq!(detect(&data).0, vec![8292. / SR as f64])
    }
}
