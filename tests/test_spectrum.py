"""Validate the data behind each waveform mode, including stereo edge cases."""
import numpy as np
import pytest

from harmonia import interface, spectrum, SR


@pytest.mark.parametrize("hz,band", [(100, 0), (1000, 1), (8000, 2)])
def test_antiphase_centroid_and_crossover(hz, band):
    signal = (.75 * np.sin(np.arange(SR) * (2 * np.pi * hz / SR))).astype('f4')
    audio = np.column_stack((signal, -signal))
    neutral = spectrum.columns(audio, 0, 1, 420, "off")
    assert neutral == interface.waveform(audio, 0, 1, 420)
    colors = np.array(spectrum.columns(audio, 0, 1, 420, "color"))
    assert np.array_equal(colors[:, :3], neutral)
    assert abs(np.median(colors[10:-10, 3]) - hz) < 5
    layers = np.array(spectrum.columns(audio, 0, 1, 420, "multiband"))
    assert np.array_equal(layers[:, :3], neutral)
    assert np.argmax(layers[40:, 3:].mean(axis=0)) == band
    zoom = np.array(spectrum.columns(audio, .5, 1, 210, "multiband"))
    np.testing.assert_allclose(zoom, layers[210:], atol=3)


@pytest.mark.parametrize("mode,n", [("off", 3), ("color", 4), ("multiband", 6)])
def test_zoom_silence_and_settings(tmp_path, monkeypatch, mode, n):
    audio = np.zeros((13, 2), dtype="f4")
    assert spectrum.columns(audio, 0, 2, 4800, mode) == [[0] * n] * len(audio)
    assert spectrum.columns(audio, 1, 1, 4800, mode) == []
    audio[-1, 1] = .5
    assert spectrum.columns(audio, 12 / SR, 1, 4800, mode)[0][0] == 15000
    monkeypatch.setattr(interface, "HOME", tmp_path)
    interface.preferences({"waveform": mode})
    assert interface.preferences()["waveform"] == mode
    assert interface.preferences({"waveform": "invalid"})["waveform"] == mode


def test_drum_events_bounded():
    audio = np.zeros((SR, 2), dtype="f4")
    assert not spectrum.percussion(audio, lambda *a: None)
    audio[SR // 2:SR // 2 + 4000] = np.sin(np.arange(4000) * 100 * 2 * np.pi / SR)[:, None]
    events = spectrum.percussion(audio, lambda *a: None)
    assert any(e["note"] == 36 and .48 < e["start"] < .53 for e in events)
    assert all(0 <= e["start"] < e["end"] <= 1 and 1 <= e["velocity"] <= 127 for e in events)
