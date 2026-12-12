"""Hardware-free microphone tests, including the production WAV decoder."""
from types import SimpleNamespace
import wave

import numpy as np
import pytest

from harmonia import audio, microphone as mic, SR


@pytest.fixture
def inputs(monkeypatch):
    devices = [
        dict(index=0, name="Mic A", hostapi=0, max_input_channels=1, default_samplerate=48000.),
        dict(index=1, name="Out", hostapi=0, max_input_channels=0, default_samplerate=44100.),
        dict(index=2, name="Mic B", hostapi=1, max_input_channels=2, default_samplerate=44100.),
    ]
    mock = SimpleNamespace(streams=[], denied=False, stereo=False)

    class Stream:
        def __init__(self, **kwargs):
            self.settings = kwargs
            self.active = self.closed = False
            mock.streams.append(self)

        def start(self):
            if mock.denied:
                raise mic.sd.PortAudioError("Access denied")
            self.active = True

        def close(self):
            self.closed = True
            self.active = False

        def feed(self, samples, status=False):
            assert self.active
            block = np.array(samples, dtype="f").reshape(-1, self.settings["channels"])
            try:
                self.settings["callback"](block, len(block), None, status)
            except (mic.sd.CallbackStop, mic.sd.CallbackAbort):
                self.active = False

    def query(device=None, kind=None):
        if kind is None:
            return devices
        assert kind == "input"
        return devices[0 if device is None else device]

    def check(**kwargs):
        if mock.stereo and kwargs["channels"] == 1:
            raise mic.sd.PortAudioError("Stereo only")

    monkeypatch.setattr(mic.sd, "InputStream", Stream)
    monkeypatch.setattr(mic.sd, "query_devices", query)
    monkeypatch.setattr(mic.sd, "check_input_settings", check)
    monkeypatch.setattr(mic.sd, "query_hostapis", lambda: [{"name": "MME"}, {"name": "WASAPI"}])
    return mock


def test_roundtrip(inputs, tmp_path):
    rec = mic.Recorder(tmp_path)
    assert [d["id"] for d in mic.devices()] == [0, 2]
    assert not rec.state()["active"] and not inputs.streams
    assert rec.start()["active"]
    stream = inputs.streams[-1]
    assert stream.settings["device"] == 0 and stream.settings["dtype"] == "float32"
    tone = .43 * np.sin(2 * np.pi * 440 * np.arange(48000) / 48000)
    for block in np.array_split(tone, 50):
        stream.feed(block)
    assert 0 < rec.state()["level"] < 1
    assert rec.state()["seconds"] == pytest.approx(1.)
    assert not list(tmp_path.iterdir())
    path = rec.stop()
    assert stream.closed
    with wave.open(str(path)) as wav:
        assert wav.getparams()[:4] == (1, 2, 48000, 48000)
    pcm = audio.decode(path, tmp_path/"mix.raw", lambda *_: None)
    assert abs(len(pcm) - SR) < 10
    assert np.array_equal(pcm[:, 0], pcm[:, 1])
    assert np.argmax(abs(np.fft.rfft(pcm[:, 0]))) == 440
    rec.start(0)
    inputs.streams[-1].feed(tone)
    second = rec.stop()
    assert second != path and second.read_bytes() == path.read_bytes()
    rec.close()
    assert path.exists() and second.exists()


def test_stereo_input_and_clipping(inputs, tmp_path):
    rec = mic.Recorder(tmp_path)
    inputs.stereo = True
    rec.start(2)
    stream = inputs.streams[-1]
    assert stream.settings["channels"] == 2 and stream.settings["device"] == 2
    stream.feed(np.tile([[0., .5], [2., 2.], [-2., -2.]], (10000, 1)))
    with wave.open(str(rec.stop())) as wav:
        assert wav.getparams()[:4] == (1, 2, 44100, 30000)
        assert np.frombuffer(wav.readframes(3), "<i2").tolist() == [8192, 32767, -32767]


def test_limit_and_cancel(monkeypatch, inputs, tmp_path):
    assert mic.MAX_SECONDS == 300
    monkeypatch.setattr(mic, "MAX_SECONDS", 1)
    rec = mic.Recorder(tmp_path)
    rec.start()
    stream = inputs.streams[-1]
    stream.feed(np.zeros(47999))
    stream.feed(np.ones(100))
    assert not stream.active
    assert rec.state() == dict(active=False, seconds=1., level=0., limit=True, error="")
    assert stream.closed
    with pytest.raises(ValueError, match="Mic đang thu"):
        rec.start()
    with wave.open(str(rec.stop())) as wav:
        assert wav.getnframes() == 48000
    rec.start()
    inputs.streams[-1].feed(np.zeros(1500))
    rec.cancel()
    assert inputs.streams[-1].closed and len(list(tmp_path.iterdir())) == 1


def test_errors_and_retry(inputs, tmp_path):
    rec = mic.Recorder(tmp_path)
    for bad in (-1, "0", True, 1):
        with pytest.raises(ValueError, match="Không mở được"):
            rec.start(bad)
    assert not inputs.streams
    inputs.denied = True
    with pytest.raises(ValueError, match="Không mở được"):
        rec.start()
    assert inputs.streams[-1].closed and not rec.state()["active"]
    inputs.denied = False
    rec.start()
    with pytest.raises(ValueError, match="Mic đang thu"):
        rec.start()
    with pytest.raises(ValueError, match="nửa giây"):
        rec.stop()
    assert inputs.streams[-1].closed
    rec.start()
    inputs.streams[-1].feed([.5], status=True)
    assert rec.state()["error"] == mic.DROPOUT
    with pytest.raises(ValueError, match="Mất dữ liệu"):
        rec.stop()
    rec.start()
    inputs.streams[-1].active = False
    assert rec.state()["error"] == mic.DISCONNECTED
    rec.start()
    rec.close()
    rec.close()
    assert inputs.streams[-1].closed and not list(tmp_path.iterdir())
    with pytest.raises(ValueError):
        rec.start()


def test_no_partial_wav_on_failure(monkeypatch, inputs, tmp_path):
    rec = mic.Recorder(tmp_path)
    rec.start()
    inputs.streams[-1].feed(np.zeros(24000))

    def full(*args):
        raise OSError("Full disk")

    monkeypatch.setattr(wave, "open", full)
    with pytest.raises(ValueError, match="Không lưu được"):
        rec.stop()
    assert not list(tmp_path.iterdir())
    assert not rec.state()["active"]
