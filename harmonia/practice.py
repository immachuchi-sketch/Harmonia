"""Original practice recordings, rendered from a score. No analysis is preloaded."""
import wave
import numpy as np
from . import SR

def render(path,score,bpm=120,beats=4,timbre=0,drums=True):
    rng=np.random.default_rng(192)
    beat=60/bpm
    length=round(SR*beat*beats)
    t=np.arange(length)/SR
    with wave.open(str(path),"wb") as w:
        w.setparams((2,2,SR,0,"NONE",""))
        for i,notes in enumerate(score):
            buf=np.zeros((length,2))
            for j,note in enumerate(notes):
                delay=j*.018 if timbre else 0
                u=t-delay
                freq=440*2**((note-69)/12)
                a=2*np.pi*freq*u
                tone=sum(gain*np.sin(a*h+rng.random()) for h,gain in enumerate(
                    ([0,1,.29,.14,.04,.024] if timbre else [0,1,.15,.08,.02]),0) if h)
                env=np.clip(u*80,0,1)*np.exp(-u*(1.22 if timbre else .24))*np.clip((t[-1]-t)*19,0,1)
                pan=.5+.18*np.sin(j*2)
                buf+=np.outer(tone*env,[pan,1-pan])*(.36 if j==0 else .29)
            if drums:
                for k in range(beats):
                    u=t-k*beat
                    f=np.maximum(0,u)
                    kick=np.sin(2*np.pi*(50*f-2*np.exp(-f*49)))
                    y=.24*kick*np.exp(-23*f)*(.5 if k else 1)
                    y+=rng.normal(size=len(t))*np.exp(-52*f)*(.05 if k%2 else .017)
                    buf+=np.where(u>=0,y,0)[:,None]
            w.writeframes((np.clip(buf,-1,1)*30000).astype("<i2").tobytes())

def practice(path):
    score=[[36,55,60,64,71],[33,52,57,60,67],[29,53,57,60,64],[31,55,59,62,65],
           [36,52,55,60],[33,52,57,60],[29,53,57,60],[31,55,59,62],
           [38,53,57,60,62],[31,55,59,62,65],[36,52,55,59,60],[36,52,55,60]]
    render(path,score,96,timbre=1)
