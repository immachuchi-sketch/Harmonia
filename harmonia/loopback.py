"""Explicit WASAPI recording from the default render endpoint, without microphone input."""
from pathlib import Path
import threading
import time
import wave
import uuid

class Recorder:
    def __init__(self):
        self.stop_event=threading.Event()
        self.thread=None
        self.error=None
        self.samples=0
        self.rate=1

    def start(self,folder):
        import pyaudiowpatch as pa
        if self.thread:
            raise ValueError("WASAPI")
        self.audio=pa.PyAudio()
        self.error=None
        try:
            endpoint=self.audio.get_default_wasapi_loopback()
            if not endpoint.get("isLoopbackDevice"):
                raise RuntimeError("WASAPI loopback unavailable")
            self.rate=int(endpoint["defaultSampleRate"])
            self.channels=int(endpoint["maxInputChannels"])
            self.stream=self.audio.open(format=pa.paInt16,channels=self.channels,rate=self.rate,input=True,
                        input_device_index=endpoint["index"],frames_per_buffer=1024)
        except Exception:
            self.audio.terminate()
            raise
        self.samples=0
        self.path=Path(folder)/(time.strftime("System %Y%m%d-%H%M%S-")+uuid.uuid4().hex[:5]+".wav")
        self.stop_event.clear()
        self.thread=threading.Thread(target=self._read,daemon=True)
        self.thread.start()
        return endpoint["name"]

    def _read(self):
        try:
            with wave.open(str(self.path),"wb") as out:
                out.setparams((self.channels,2,self.rate,0,"NONE",""))
                while not self.stop_event.is_set() and self.samples<self.rate*3600:
                    data=self.stream.read(1024,exception_on_overflow=True)
                    out.writeframesraw(data)
                    self.samples+=len(data)//(2*self.channels)
        except Exception as exc:
            self.error=exc
        finally:
            self.stream.close()
            self.audio.terminate()
            self.stop_event.set()

    def finish(self,keep=False):
        if not self.thread:
            return
        self.stop_event.set()
        self.thread.join(3)
        if self.thread.is_alive():
            raise RuntimeError("WASAPI timeout")
        self.thread=None
        if not keep or self.error or self.samples<self.rate*.5:
            self.path.unlink(missing_ok=True)
            if keep:
                raise ValueError(str(self.error or "Hãy thu ít nhất nửa giây."))
            return
        return self.path

class SystemRecorder(Recorder):
    """Prefer the native endpoint. Fall back on unsupported device formats."""
    def start(self,folder):
        from . import core
        if self.thread:
            raise ValueError("WASAPI")
        if core:
            self.path=Path(folder)/(time.strftime("System %Y%m%d-%H%M%S-")+uuid.uuid4().hex[:5]+".wav")
            try:
                self.thread=core.Capture(self.path)
            except (RuntimeError,OSError):
                self.path.unlink(missing_ok=True)
            else:
                self.rate=self.thread.rate
                self.stop_event=self.thread
                return self.thread.name
        self.stop_event=threading.Event()
        return super().start(folder)

    @property
    def samples(self):
        return self.thread.samples if self.thread and self.thread is self.stop_event else self._samples

    @samples.setter
    def samples(self,value):
        self._samples=value

    def finish(self,keep=False):
        if not self.thread or self.thread is not self.stop_event:
            return super().finish(keep)
        try:
            self.thread.finish()
            self._samples=self.thread.samples
            if keep and self.samples>=self.rate*.5:
                return self.path
            if keep:
                raise ValueError("Hãy thu ít nhất nửa giây.")
        except Exception:
            self.path.unlink(missing_ok=True)
            raise
        finally:
            self.thread=None
            self.stop_event=threading.Event()
        self.path.unlink(missing_ok=True)
