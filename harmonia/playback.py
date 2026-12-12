"""Non-blocking transport with overlap crossfades for independent pitch/speed."""
import threading
import time
import logging
import numpy as np
import sounddevice as sd
from python_stretch import Signalsmith
from . import SR

def stretch(audio,speed,pitch):
    if speed==1 and not pitch:
        return audio
    effect=Signalsmith.Stretch(4)
    effect.preset(2,SR,True)
    effect.setTransposeSemitones(pitch)
    effect.timeFactor=speed
    return effect.process(np.ascontiguousarray(audio.T,dtype=np.float32)).T.copy()

class Player:
    def __init__(self):
        self.lock=threading.RLock()
        self.running=True
        self.volume=.74
        self.error=""
        self.preview=np.empty((0,2),"f")
        self.load(None)
        self.worker=threading.Thread(target=self._play,daemon=True)
        self.worker.start()

    def load(self,pcm):
        with self.lock:
            self.playing=False
            self.pcm=pcm
            self.monitor=None
            self.preview=np.empty((0,2),"f")
            self.pos=0.
            self.speed=1.
            self.pitch=0
            self.loop=None
            self.stems=[]
            self.gains=[1]*4
            self.rev=getattr(self,"rev",0)+1

    def listen_to(self,monitor):
        with self.lock:
            self.monitor=monitor
            self.rev+=1

    def control(self,p):
        with self.lock:
            if "volume" in p:
                self.volume=max(0,min(1,float(p["volume"])))
            if self.pcm is not None:
                end=len(self.pcm)/SR
                if "seek" in p:
                    self.pos=max(0,min(end,float(p["seek"])))
                if "speed" in p:
                    self.speed=max(.5,min(1.75,float(p["speed"])))
                if "pitch" in p:
                    self.pitch=max(-12,min(12,int(p["pitch"])))
                if "gains" in p and len(p["gains"])==4:
                    self.gains=list(map(bool,p["gains"]))
                if "loop" in p:
                    ab=p["loop"]
                    if ab and not (0<=ab[0]<ab[1]-.08 and ab[1]<=end):
                        raise ValueError("Vùng lặp cần dài hơn 80 ms.")
                    self.loop=ab
                if "playing" in p:
                    self.playing=bool(p["playing"])
                    if self.playing and self.pos>=end:
                        self.pos=0
                if self.loop and not self.loop[0]<=self.pos<self.loop[1]:
                    self.pos=self.loop[0]
                if set(p)-{"volume"}:
                    self.rev+=1
            return self.state()

    def listen(self,notes,instrument):
        if not notes or len(notes)>16:
            return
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
            return dict(pos=self.pos,playing=self.playing,speed=self.speed,error=err)

    def _render(self):
        with self.lock:
            rev=self.rev
            pos=round(self.pos*SR)
            pcm=self.pcm
            speed,pitch=self.speed,self.pitch
            stems,gains=self.stems,self.gains
            monitor=self.monitor
            if not self.playing or pcm is None:
                return rev,None
            stop=round(self.loop[1]*SR) if self.loop else len(pcm)
        raw=speed==1 and pitch==0
        pad=0 if raw else SR//7
        left=max(0,pos-pad)
        right=min(len(pcm),stop+pad,pos+round(speed*SR*.7)+pad)
        if monitor is not None:
            x=monitor.render(left,right)
        elif stems and not all(gains):
            x=np.zeros((right-left,2),"f")
            for stem,g in zip(stems,gains):
                if g:
                    x+=stem[left:right]
        else:
            x=pcm[left:right]
        buf=stretch(x,speed,pitch)
        start=round((pos-left)/speed)
        return rev,buf[start:start+max(1,min(round(.7*SR),round((stop-pos)/speed)))]

    def _play(self):
        stream=None
        index=rev=-1
        block=768
        audio=None
        tail=None
        try:
            while self.running:
                if not self.playing and not len(self.preview):
                    if stream:
                        stream.close()
                        stream=None
                    time.sleep(.02)
                    continue
                try:
                    if stream is None:
                        stream=sd.OutputStream(samplerate=SR,channels=2,dtype="float32",latency="low")
                        stream.start()
                    if self.playing and (rev!=self.rev or audio is None or index>=len(audio)):
                        prev=rev
                        rev,audio=self._render()
                        index=0
                        if rev==prev and tail is not None and audio is not None:
                            size=min(len(tail),len(audio))
                            if size:
                                fade=np.linspace(0,1,size,dtype="f")[:,None]
                                audio[:size]=tail[:size]*(1-fade)+audio[:size]*fade
                        tail=None
                        if audio is not None and len(audio)==round(.7*SR) and (self.speed!=1 or self.pitch):
                            tail=audio[-1102:].copy()
                            audio=audio[:-1102]
                    with self.lock:
                        if self.playing and (rev!=self.rev or audio is None):
                            continue
                        n=min(block,len(audio)-index) if self.playing else block
                        buf=np.zeros((max(1,n),2),"f")
                        if self.playing:
                            if n:
                                buf[:n]=audio[index:index+n]
                            index+=n
                            self.pos+=n*self.speed/SR
                            end=self.loop[1] if self.loop else len(self.pcm)/SR
                            if self.pos>=end-1.1/SR or not n:
                                if self.loop:
                                    self.pos=self.loop[0]
                                else:
                                    self.pos=end
                                    self.playing=False
                                self.rev+=1
                        n=min(len(self.preview),len(buf))
                        if n:
                            buf[:n]+=self.preview[:n]
                            self.preview=self.preview[n:]
                    stream.write(np.clip(buf*self.volume,-1,1))
                except Exception as e:
                    logging.exception("Playback")
                    self.error=str(e)
                    self.playing=False
                    self.preview=np.empty((0,2))
                    if stream:
                        stream.close()
                        stream=None
                    time.sleep(.2)
        finally:
            if stream:
                stream.close()

    def close(self):
        self.running=False
        self.worker.join(timeout=2)
        self.load(None)
