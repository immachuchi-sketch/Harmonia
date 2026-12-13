"""Stereo spectral analysis for the timeline, overview and separated tracks."""
import numpy as np
from scipy.fft import rfft
from scipy.signal import butter, sosfilt, find_peaks
from . import SR
from .interface import waveform

N = 1024
HANN = np.hanning(N).astype('f4')
HZ = np.fft.rfftfreq(N, 1 / SR).astype('f4')
FILTERS = tuple(butter(4, freq, kind, fs=SR, output="sos").astype("f4")
                for freq, kind in [(180, "lowpass"), ((180, 3200), "bandpass"), (3200, "highpass")])


def _centroids(pcm, a, b, count):
    # Cover every 512 samples, or center a window at each column when zoomed.
    # Combining channel magnitudes keeps antiphase stereo content visible.
    frames = max(count, (b - a + N // 2 - 1) // (N // 2))
    mass = np.zeros(count)
    moment = np.zeros(count)
    for i in range(0, frames, 384):
        ix = np.arange(i, min(i + 384, frames)) + .5
        centers = a + (ix * ((b - a) / frames)).astype(np.int64)
        columns = np.minimum(count - 1, (ix * (count / frames)).astype(np.int64))
        start, stop = int(centers[0]) - N // 2, int(centers[-1]) + N // 2
        block = pcm[max(0, start):stop]
        if start < 0 or stop > len(pcm):
            block = np.pad(block, ((max(0, -start), max(0, stop - len(pcm))), (0, 0)))
        windows = np.lib.stride_tricks.sliding_window_view(block, N, axis=0)
        spectrum = np.abs(rfft(windows[centers - centers[0]] * HANN, axis=-1))
        power = (spectrum[:, 0] ** 2 + spectrum[:, 1] ** 2) ** .68
        power[:, 0] = 0
        np.add.at(mass, columns, power.sum(axis=1))
        np.add.at(moment, columns, (power * HZ).sum(axis=1))
    return np.rint(moment / np.maximum(mass, 1e-9)).astype(np.int32)


def _bands(pcm, a, b, count):
    """Continuous filters with pre-roll, bounded buffers and no decimation."""
    peaks = np.zeros((count, 3), 'f4')
    edges = np.linspace(a, b, count + 1, dtype=np.int64)
    # Warm up filters at the left edge, including when the timeline pans.
    pre = pcm[max(0, a - 4096):a]
    batch = max(1, min(512, 262144 * count // (b - a)))
    for band, sos in enumerate(FILTERS):
        z = np.zeros((len(sos), 2, 2), 'f4')
        if len(pre):
            _, z = sosfilt(sos, pre, axis=0, zi=z)
        for i in range(0, count, batch):
            j = min(count, i + batch)
            chunk, z = sosfilt(sos, pcm[edges[i]:edges[j]], axis=0, zi=z)
            peaks[i:j, band] = np.maximum.reduceat(np.abs(chunk).reshape(-1), (edges[i:j] - edges[i]) * 2)
    return peaks


def columns(pcm, start, end, bins, style):
    result = waveform(pcm, start, end, bins)
    if not result or style == "off":
        return result
    a = max(0, min(len(pcm), round(start * SR)))
    b = max(a, min(len(pcm), round(end * SR)))
    if style == "multiband":
        extra = np.rint(_bands(pcm, a, b, len(result)) * 30000).astype(np.int32)
    else:
        extra = _centroids(pcm, a, b, len(result))[:, None]
    return np.column_stack((result, extra)).tolist()


def percussion(pcm, report):
    """Band onset estimate of kick, snare and closed hat on the drums bus."""
    step = SR // 100
    events = []
    for a in range(0, len(pcm), SR * 20):
        report(90 + int(8 * a / len(pcm)), "Nhận dạng nhịp trống")
        lo, hi = max(0, a - step * 10), min(len(pcm), a + SR * 20 + step * 10)
        rms = _bands(pcm, lo, hi, max(1, round((hi - lo) / step)))
        for k, pitch in enumerate([36, 38, 42]):
            signal = rms[:, k]
            maximum = float(signal.max())
            if maximum < .002:
                continue
            attack = np.maximum(0, np.diff(signal, prepend=0))
            hits, _ = find_peaks(np.r_[0, attack, 0], distance=6 if k == 2 else 8,
                                 prominence=max(.001, maximum * .095))
            for i in hits - 1:
                tick = int(lo + i * step)
                if not a <= tick < a + SR * 20 or signal[i] < rms[i].max() * .23:
                    continue
                events.append(dict(start=round(tick / SR, 5), end=min(len(pcm) / SR, tick / SR + .075),
                                   note=pitch, velocity=min(127, round(34 + 90 * signal[i] / maximum))))
    return sorted(events, key=lambda e: e["start"])
