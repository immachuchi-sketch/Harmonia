"""Explicit local microphone takes. No input stream exists until start()."""
import math
from pathlib import Path
import tempfile
import threading
import wave

import numpy as np
from . import core

class _PortAudio:
    def __getattr__(self,key):
        import sounddevice
        return getattr(sounddevice,key)

sd=_PortAudio()


MAX_SECONDS = 300
OPEN_ERROR = "Không mở được mic. Kiểm tra thiết bị và quyền truy cập mic."
DISCONNECTED = "Mic bị ngắt. Hãy thu lại."
DROPOUT = "Mất dữ liệu âm thanh. Hãy thu lại."
SAVE_ERROR = "Không lưu được bản thu. Kiểm tra dung lượng trống."


def devices():
    """List input endpoints, distinguishing Windows drivers for the same mic."""
    try:
        inputs = [d for d in sd.query_devices() if d["max_input_channels"] > 0]
        hosts = sd.query_hostapis()
    except (sd.PortAudioError, OSError, ValueError):
        return []
    result = []
    for d in inputs:
        name = d["name"]
        if 0 <= d.get("hostapi", -1) < len(hosts):
            name += " · " + hosts[d["hostapi"]]["name"]
        result.append({"id": int(d["index"]), "name": name})
    return result


class _Take:
    """Single producer. The callback never waits for the UI or writes to disk."""
    def __init__(self, rate):
        self.rate = rate
        self.samples = np.empty(rate * MAX_SECONDS, dtype=np.float32)
        self.count = 0
        self.error = ""

    @property
    def full(self):
        return self.count >= self.samples.size

    def capture(self, data, frames, _time, status):
        if status:
            self.error = DROPOUT
            raise sd.CallbackAbort
        try:
            end = min(self.samples.size, self.count + frames)
            target = self.samples[self.count:end]
            target[:] = data[:target.size, 0]
            if data.shape[1] == 2:
                target += data[:target.size, 1]
                target *= .5
            self.count = end  # Publish only fully copied samples.
        except Exception:
            self.error = DISCONNECTED
            raise sd.CallbackAbort
        if self.full:
            raise sd.CallbackStop

    def level(self, count):
        """RMS across the most recent 100 ms, mapped from -54 dBFS to 0."""
        x = self.samples[max(0, count - self.rate // 10):count]
        if not x.size:
            return 0.
        power = float(np.mean(x * x))
        db = 10 * math.log10(max(1e-12, power))
        return max(0., min(1., 1 + db / 54))

    def write(self, folder):
        path = None
        try:
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder, prefix="Mic-", suffix=".wav",
                                             delete=False) as handle:
                path = Path(handle.name)
                with wave.open(handle, "wb") as wav:
                    wav.setparams((1, 2, self.rate, self.count, "NONE", "not compressed"))
                    for i in range(0, self.count, self.rate):
                        x = self.samples[i:min(i + self.rate, self.count)]
                        block = np.nan_to_num(x).clip(-1., 1.)
                        wav.writeframesraw(np.rint(block * 32767).astype("<i2").tobytes())
            return path
        except (OSError, wave.Error) as exc:
            if path is not None:
                path.unlink(missing_ok=True)
            raise ValueError(SAVE_ERROR) from exc


class Recorder:
    """Serialize bridge calls. A successful stop transfers the WAV to the caller."""
    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self._lock = threading.RLock()
        self._stream = None
        self._take = None
        self._closed = False
        self._native = None

    def start(self, device=None):
        with self._lock:
            if self._closed or (device is not None and (type(device) is not int or device < 0)):
                raise ValueError(OPEN_ERROR)
            current = self.state()
            if current["active"] or current["limit"]:
                raise ValueError("Mic đang thu.")
            if self._native is not None:
                self.cancel()
            self._take = None
            try:
                info = sd.query_devices(device, kind="input")
                if core and sd.InputStream.__module__=="sounddevice" and (
                        device is None or "WASAPI" in sd.query_hostapis()[info["hostapi"]]["name"]):
                    self.folder.mkdir(parents=True,exist_ok=True)
                    with tempfile.NamedTemporaryFile(dir=self.folder,prefix="Mic-",suffix=".wav",delete=False) as file:
                        self._path=Path(file.name)
                    try:
                        self._native=core.Capture(self._path,"" if device is None else info["name"])
                        return self.state()
                    except (OSError,RuntimeError):
                        self._path.unlink(missing_ok=True)
                rate = round(info["default_samplerate"])
                if not 8000 <= rate <= 384000 or info["max_input_channels"] < 1:
                    raise ValueError(OPEN_ERROR)
                settings = dict(device=int(info["index"]), samplerate=rate,
                                channels=1, dtype="float32")
                if info["max_input_channels"] >= 2:
                    try:
                        sd.check_input_settings(**settings)
                    except sd.PortAudioError:
                        # Some shared-mode Windows endpoints require a stereo pair.
                        settings["channels"] = 2
                self._take = _Take(rate)
                self._stream = sd.InputStream(**settings, callback=self._take.capture)
                self._stream.start()
            except Exception as exc:
                self.cancel()
                raise ValueError(OPEN_ERROR) from exc
            return self.state()

    def _release(self):
        if self._stream is not None:
            stream, self._stream = self._stream, None
            stream.close()  # PortAudio ends active input before returning.

    def state(self):
        with self._lock:
            if self._native is not None:
                mic=self._native
                full=mic.samples>=mic.rate*MAX_SECONDS
                return dict(active=not mic.is_set(),seconds=mic.samples/mic.rate,level=mic.level,limit=full,
                            error=DISCONNECTED if mic.failed or (mic.is_set() and not full) else "")
            take = self._take
            if take is None:
                return dict(active=False, seconds=0., level=0., limit=False, error="")
            if self._stream is not None:
                try:
                    running = self._stream.active
                except (sd.PortAudioError, OSError):
                    running = False
                if not running or take.error or take.full:
                    self._release()
                    if not take.full and not take.error:
                        take.error = DISCONNECTED
            count = take.count
            active = self._stream is not None
            return dict(active=active, seconds=count / take.rate,
                        level=take.level(count) if active else 0.,
                        limit=take.full, error=take.error)

    def stop(self) -> Path:
        with self._lock:
            if self._native is not None:
                mic,self._native=self._native,None
                try:
                    mic.finish()
                    if mic.samples*2<mic.rate:
                        raise ValueError("Hãy thu ít nhất nửa giây.")
                    return self._path
                except Exception:
                    self._path.unlink(missing_ok=True)
                    raise
            if self._take is None:
                raise ValueError("Chưa có bản thu.")
            self.state()
            self._release()
            take, self._take = self._take, None
            if take.error:
                raise ValueError(take.error)
            if take.count * 2 < take.rate:
                raise ValueError("Hãy thu ít nhất nửa giây.")
            return take.write(self.folder)

    def cancel(self):
        with self._lock:
            if self._native is not None:
                mic,self._native=self._native,None
                try:
                    mic.finish()
                except RuntimeError:
                    pass
                self._path.unlink(missing_ok=True)
            self._release()
            self._take = None

    def close(self):
        with self._lock:
            self._closed = True
            self.cancel()
