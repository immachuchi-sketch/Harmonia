"""Non-blocking transport with overlap crossfades for independent pitch/speed."""
from collections import deque
from .midi_tools import pulse
from .beatgrid import sample_frame
import os
import threading
import time
import logging
import numpy as np
sd=None  # An injected adapter is used by offline renders.
from . import SR,core

def stretch(audio,speed,pitch):
    if speed==1 and not pitch:
        return audio
    from python_stretch import Signalsmith
    effect=Signalsmith.Stretch(4)
    effect.preset(2,SR,True)
    effect.setTransposeSemitones(pitch)
    effect.timeFactor=speed
    return effect.process(np.ascontiguousarray(audio.T,dtype=np.float32)).T.copy()

# Fixed point source frames. A speed change never rounds away the sub-frame.
UNIT=1_000_000
SECOND=SR*UNIT

class Player:
    @property
    def pos(self):
        return self.phase/SECOND

    @pos.setter
    def pos(self,t):
        self.phase=sample_frame(t)*UNIT

    def clock(self):
        """Only report frames actually submitted to the device. Where available
        PortAudio's DAC timestamps locate the audible frame within those blocks.
        """
        with self.lock:
            self._pull()
            if self.playing and self.history and self.device is not None:
                try:
                    now=self.device.time
                except (AttributeError,RuntimeError):
                    return self.pos
                for stamp,origin,rate,size in reversed(self.history):
                    if now>=stamp:
                        return (origin+min(size,int((now-stamp)*SR))*rate)/SECOND
                return self.history[0][1]/SECOND
            return self.pos

    def __init__(self):
        self.lock=threading.RLock()
        self.running=True
        self.volume=.74
        self.error=""
        self.preview=np.empty((0,2),"f")
        self.worker=None
        self.output=None
        self.load(None)

    def _pull(self):
        if getattr(self,"output",None) and self.playing:
            self.phase,self.playing,failed=self.output.state()
            if failed:
                self._fallback()

    def _fallback(self):
        self.output=None
        self.native=False
        if self.worker is None and self.running:
            self.worker=threading.Thread(target=self._play,daemon=True)
            self.worker.start()

    def _device(self):
        if self.output is None:
            self.output=core.Output(os.getenv("HARMONIA_MUTED_CHECK")=="1")
        self.output.volume(self.volume)
        return self.output

    def sync_native(self,restart=False):
        if not getattr(self,"native",False):
            return
        if not self.playing:
            if self.output:
                self.output.pause()
            return
        try:
            lo,hi,speed=self._bounds()
            notes,paths=[],[]
            if self.monitor is not None:
                notes=self.monitor.events
            elif self.stems and (self.remixed or any(g!=1 for g in self.gains)):
                paths=[(v.filename,g) for v,g in zip(self.stems,self.gains) if g]
            else:
                paths=[(self.pcm.filename,1.)]
            grid,level=self.click if self.click else (None,0.)
            restart=restart or self.output is None
            self._device().configure(paths,notes,lo,hi,bool(self.loop),speed,self.pitch,
                                     grid.native if grid else None,level,self.phase if restart else None)
        except Exception:
            logging.exception("Native audio unavailable, switching to PortAudio")
            self._fallback()

    def load(self,pcm):
        with self.lock:
            self.output=None
            self.native=bool(core and sd is None and hasattr(self,"worker") and self.worker is None)
            self.playing=False
            self.history=deque(maxlen=160)
            self.device=None
            self.queue=deque()
            self.click=None
            self.pcm=pcm
            self.monitor=None
            self.preview=np.empty((0,2),"f")
            self.pos=0.
            self.speed=1.
            self.pitch=0
            self.loop=None
            self.stems=[]
            self.gains=[1]*4
            self.remixed=False
            self.rev=getattr(self,"rev",0)+1
            if hasattr(self,"worker") and self.running and (not self.native or
                    (pcm is not None and not isinstance(pcm,np.memmap))):
                self._fallback()

    def listen_to(self,monitor):
        with self.lock:
            self._pull()
            self.monitor=monitor
            self.rev+=1
            self.sync_native()

    def control(self,p):
        with self.lock:
            self._pull()
            if "volume" in p:
                self.volume=max(0,min(1,float(p["volume"])))
            if self.pcm is not None:
                end=len(self.pcm)/SR
                if set(p)&{"seek","loop","playing"}:
                    self.history.clear()
                if "seek" in p:
                    self.pos=max(0,min(end,float(p["seek"])))
                if "speed" in p:
                    self.speed=round(max(.5,min(1.75,float(p["speed"]))),6)
                if "pitch" in p:
                    self.pitch=max(-12,min(12,int(p["pitch"])))
                if "gains" in p and len(p["gains"])==len(self.stems):
                    self.gains=[min(1.5,max(0.,float(v))) for v in p["gains"]]
                if "loop" in p:
                    ab=p["loop"]
                    if ab and not (0<=ab[0]<ab[1]-.08 and ab[1]<=end):
                        raise ValueError("Vùng lặp cần dài hơn 80 ms.")
                    self.loop=ab
                if "playing" in p:
                    self.playing=bool(p["playing"])
                    if self.playing and self.pos>=end:
                        self.pos=0
                if self.pos>=end and not self.loop and "seek" in p:
                    self.playing=False
                if self.loop and not sample_frame(self.loop[0])<=self.phase/UNIT<sample_frame(self.loop[1]):
                    self.pos=self.loop[0]
                if set(p)-{"volume"}:
                    self.rev+=1
                    self.sync_native(bool(set(p)&{"playing","seek","loop"}))
                elif self.output:
                    self.output.volume(self.volume)
            return self.state()

    def listen(self,notes,instrument):
        if not notes or len(notes)>16:
            return
        with self.lock:
            if self.native:
                try:
                    self._device().audition(notes,instrument=="Synth")
                    return
                except Exception:
                    logging.exception("Native preview")
                    self._fallback()
        t=np.arange(int(SR*1.8))/SR
        sound=np.zeros_like(t)
        for note in notes:
            if not 0<=note<=127:
                continue
            f=440*2**((note-69)/12)
            w=2*np.pi*f*t
            if instrument=="Synth":
                y=sum(np.sin(w*i)/i for i in range(1,7))
                y*=np.minimum(t*25,1)*np.exp(-1.55*t)
            else:
                y=np.sin(w)+.4*np.sin(w*2.002)*np.exp(-t*3)+.19*np.sin(w*3.01)*np.exp(-t*6)
                y*=np.minimum(t*150,1)*np.exp(-2.65*t)
            sound+=y
        sound*=.52/len(notes)**.65*np.clip((1.8-t)*6,0,1)
        with self.lock:
            self.preview=np.column_stack([sound,sound]).astype("f")

    def state(self):
        with self.lock:
            err,self.error=self.error,""
            return dict(pos=self.clock(),playing=self.playing,speed=self.speed,error=err)

    def _render(self,phase=None):
        with self.lock:
            rev=self.rev
            phase=self.phase if phase is None else phase
            pos=phase//UNIT
            pcm=self.pcm
            speed,pitch=self.speed,self.pitch
            stems,gains,remixed=self.stems,self.gains,self.remixed
            monitor=self.monitor
            if not self.playing or pcm is None or pos>=len(pcm):
                return rev,None
            stop=sample_frame(self.loop[1]) if self.loop else len(pcm)
        raw=speed==1 and pitch==0
        pad=0 if raw else SR//7
        left=max(0,pos-pad)
        right=min(len(pcm),stop+pad,pos+round(speed*SR*.7)+pad)
        if monitor is not None:
            x=monitor.render(left,right)
        elif stems and (remixed or any(g!=1 for g in gains)):
            x=np.zeros((right-left,2),"f")
            for stem,g in zip(stems,gains):
                if g:
                    x+=stem[left:right]*g
        else:
            x=pcm[left:right]
        buf=stretch(x,speed,pitch)
        start=round((phase/UNIT-left)/speed)
        rate=round(speed*UNIT)
        size=min(round(.7*SR),-((phase-stop*UNIT)//rate))
        block=buf[start:start+size]
        if len(block)<size:
            block=np.pad(block,((0,size-len(block)),(0,0)))
        return rev,block

    def _bounds(self):
        a,b=self.loop if self.loop else (0,len(self.pcm)/SR)
        return sample_frame(a)*UNIT,sample_frame(b)*UNIT,round(self.speed*UNIT)

    def _produce(self):
        # Expensive DSP is kept off the audio thread. A revision invalidates
        # lookahead only, never advances the committed playback cursor.
        with self.lock:
            if self.queue and self.queue[0][0]!=self.rev:
                self.queue.clear()
            if not self.playing or len(self.queue)>=3:
                return False
            lo,hi,rate=self._bounds()
            phase=self.queue[-1][3] if self.queue else self.phase
            tail=self.queue[-1][4] if self.queue else None
            if phase>=hi:
                return False
            expected=self.rev
            transform=self.speed!=1 or self.pitch
            loop=self.loop
        rev,block=self._render(phase)
        if expected!=rev or block is None or not len(block):
            return False
        if tail is not None:
            n=min(len(tail),len(block))
            fade=np.linspace(0,1,n,dtype="f")[:,None]
            block[:n]=tail[:n]*(1-fade)+block[:n]*fade
        tail=None
        if transform and len(block)==round(.7*SR) and phase+len(block)*rate<hi:
            tail=block[-1102:].copy()
            block=block[:-1102]
        end=phase+len(block)*rate
        if end>=hi:
            end=lo+(end-hi) if loop else hi
        with self.lock:
            if self.playing and self.rev==rev and phase==(self.queue[-1][3] if self.queue else self.phase):
                self.queue.append([rev,block,0,end,tail])
        return True

    def _output(self,out,frames,info,status):
        """PortAudio callback. Sole transport writer, including loop wraps."""
        out.fill(0)
        done=0
        with self.lock:
            while done<frames and self.playing and self.queue:
                rev,audio,index,end,_=self.queue[0]
                if rev!=self.rev:
                    break
                n=min(len(audio)-index,frames-done)
                buf=out[done:done+n]
                buf[:]=audio[index:index+n]
                rate=round(self.speed*UNIT)
                if self.click:
                    buf+=pulse(self.click,self.pos,n,rate/UNIT)
                if info and info.outputBufferDacTime>0:
                    self.history.append((info.outputBufferDacTime+done/SR,self.phase,rate,n))
                done+=n
                if index+n==len(audio):
                    self.phase=end
                    self.queue.popleft()
                    if not self.loop and end>=len(self.pcm)*UNIT:
                        self.playing=False
                        self.rev+=1
                else:
                    self.phase+=n*rate
                    self.queue[0][2]+=n
            n=min(frames,len(self.preview))
            if n:
                out[:n]+=self.preview[:n]
                self.preview=self.preview[n:]
            out*=self.volume
        np.clip(out,-1,1,out=out)

    def _play(self):
        device=sd
        if device is None:
            import sounddevice as device
        stream=None
        try:
            while self.running:
                if not self.playing and not len(self.preview):
                    if stream:
                        self.device=None
                        if hasattr(stream,"stop"):
                            stream.stop()
                        stream.close()
                        stream=None
                    time.sleep(.01)
                    continue
                try:
                    worked=self._produce()
                    if stream is None:
                        stream=device.OutputStream(samplerate=SR,channels=2,dtype="float32",
                                               latency="low",callback=self._output)
                        self.device=stream
                        stream.start()
                    if not hasattr(type(stream),"time"):  # Blocking output adapter
                        buf=np.empty((256,2),"f4")
                        self._output(buf,len(buf),None,None)
                        stream.write(buf)
                    elif not worked:
                        time.sleep(.002)
                except Exception as e:
                    logging.exception("Playback")
                    self.error=str(e)
                    self.playing=False
                    self.preview=np.empty((0,2))
                    self.device=None
                    if stream:
                        stream.close()
                        stream=None
                    time.sleep(.2)
        finally:
            if stream:
                stream.close()

    def close(self):
        self.running=False
        if self.worker:
            self.worker.join(timeout=2)
        self.load(None)
