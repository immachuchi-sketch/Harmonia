"""Project clock. Beat zero is bar 1. One pulse is a denominator note."""
from bisect import bisect_right
from math import floor, isfinite
import numpy as np
from . import SR,core

METERS=("2/4","3/4","4/4","5/4","6/8","7/8","12/8")
FIELDS=("bpm","meter","offset","tempo_markers","calibrated","align_bar1","grid_source")

def sample_frame(seconds):
    """Use the same half-up tie break for seeks, MIDI audition, WAV and clicks."""
    return floor(seconds*SR+.50000001)

def tempo(value):
    value=float(value)
    if not 25<=value<=300:
        raise ValueError("25 – 300 BPM")
    return value

def solve(b,seconds,den=4):
    if seconds<=0 or b<=0:
        raise ValueError("Chọn một ô nhịp sau phách 1.")
    return tempo(240*b/(den*seconds))

class Grid:
    def __init__(self,d):
        meter=d.get("meter","4/4")
        if meter not in METERS:
            raise ValueError("Nhịp không hợp lệ.")
        self.n,self.den=map(int,meter.split("/"))
        self.offset=float(d.get("offset",0))
        if not isfinite(self.offset) or not -60<=self.offset<float(d.get("duration",float("inf"))):
            raise ValueError("Mốc phách 1 nằm ngoài bài.")
        self.parts=[]
        for m in [{"beat":0,"bpm":d["bpm"]},*d.get("tempo_markers",[])]:
            beat,bpm=int(m["beat"]),tempo(m["bpm"])
            at=self.offset
            if self.parts:
                prev=self.parts[-1]
                if beat<=prev["beat"] or beat!=m["beat"]:
                    raise ValueError("Mốc tempo phải nằm trên phách riêng.")
                at=prev["time"]+(beat-prev["beat"])*prev["step"]
            self.parts.append(dict(beat=beat,time=at,bpm=bpm,step=240/(bpm*self.den)))
        self.times=[p["time"] for p in self.parts]
        self.beats=[p["beat"] for p in self.parts]
        self.native=core.Grid([(p["beat"],p["time"],p["step"]) for p in self.parts],self.n) if core else None
        if self.native:
            self.time_to_beat=self.native.time_to_beat
            self.beat_to_time=self.native.beat_to_time

    def time_to_beat(self,t):
        p=self.parts[max(0,bisect_right(self.times,t)-1)]
        return p["beat"]+(t-p["time"])/p["step"]

    def beat_to_time(self,b):
        p=self.parts[max(0,bisect_right(self.beats,b)-1)]
        return p["time"]+(b-p["beat"])*p["step"]

    def snap(self,t,unit=1):
        if self.native:
            return self.native.snap(t,unit)
        return self.beat_to_time(unit*floor(self.time_to_beat(t)/unit+.5))

def settings(d):
    return {k:d[k] for k in FIELDS if k in d}

def propose(d,a):
    """Non-mutating, also used during a drag. Anchor slopes retain full precision."""
    g=Grid(d)
    op=a["action"]
    m=[dict(beat=p["beat"],bpm=p["bpm"]) for p in g.parts]
    values=dict(meter=d["meter"],offset=g.offset,align_bar1=d.get("align_bar1",True),
                calibrated=True,grid_source="manual")
    if op=="align":
        values.update(align_bar1=bool(a["value"]),calibrated=d.get("calibrated",False),
                      grid_source=d.get("grid_source","mix"))
    elif op in ("beat","nudge"):
        values["offset"]=float(a["position"]) if op=="beat" else g.offset+float(a["ms"])/1000
    elif op=="meter":
        values["meter"]=a["meter"]
    elif op in ("half","double"):
        for marker in m:
            marker["bpm"]=tempo(marker["bpm"]*(2 if op=="double" else .5))
    elif op=="bpm":
        i=g.beats.index(int(a.get("beat",0)))
        m[i]["bpm"]=tempo(round(float(a["bpm"]),3))
    elif op=="add":
        b=round(g.time_to_beat(float(a["position"])))
        if b<=0 or b in g.beats or g.beat_to_time(b)>=d["duration"]:
            raise ValueError("Chọn một phách trống sau phách 1.")
        i=bisect_right(g.beats,b)
        m.insert(i,dict(beat=b,bpm=m[i-1]["bpm"]))
    elif op=="remove":
        i=g.beats.index(int(a["beat"]))
        if i==0:
            raise ValueError("Phách 1")
        m.pop(i)
    elif op=="stretch":
        b=int(a["beat"])
        t=float(a["position"])
        i=bisect_right(g.beats,b-1)-1
        if i<0 or t>d["duration"]:
            raise ValueError("Chọn một ô nhịp sau phách 1.")
        m[i]["bpm"]=solve(b-g.beats[i],t-g.times[i],g.den)
        # Moving a marker pins the following marker in time as well.
        if b in g.beats and i+2<len(m):
            m[i+1]["bpm"]=solve(g.beats[i+2]-b,g.times[i+2]-t,g.den)
    else:
        raise ValueError("Grid")
    values.update(bpm=m[0]["bpm"],tempo_markers=m[1:])
    Grid({**d,**values})
    return values

def percussion(tracks):
    return next((tracks[k] for k in ("kick","drums","snare","percussion") if k in tracks),None)

def transient(pcm,at,radius=.055):
    """Local attack peak, retaining the unsnapped point in silence."""
    if at<0 or at*SR>=len(pcm):
        return at
    if core and pcm.dtype==np.float32 and pcm.flags.c_contiguous:
        return core.transient(pcm,at,radius)
    center=sample_frame(at)
    left=max(0,center-round(radius*SR))
    x=np.max(np.abs(pcm[left:center+round(radius*SR)+1]),axis=1)
    if not len(x) or x.max()<1e-5:
        return at
    from scipy.signal import find_peaks
    peaks=find_peaks(np.pad(x,(1,1)),distance=int(.009*SR),prominence=x.max()*.25)[0]-1
    return (left+int(peaks[np.argmin(abs(peaks+left-center))]))/SR if len(peaks) else at

def refine(d,pcm,source="mix"):
    """Fit a pulse train to actual decoded attacks, including leading silence.
    Estimate the period from local pairs before unwrapping long tracks.
    """
    if core and pcm.dtype==np.float32 and pcm.flags.c_contiguous:
        ts,weights=map(np.asarray,core.attacks(pcm))
        if not len(ts):
            return
    else:
        from scipy.signal import find_peaks
        hop=64
        # Use the more energetic channel even for hard-panned percussion.
        channel=int(np.argmax(np.sum(pcm[::23]**2,axis=0)))
        blocks=[]
        for i in range(0,len(pcm)-hop+1,hop*8192):
            x=pcm[i:i+hop*8192]
            # Attack energy rejects sustained bass and phase peaks inside a note.
            y=np.diff(pcm[max(0,i-2):i+len(x),channel],n=2,prepend=[0.,0.] if i==0 else [])
            blocks.append(np.mean(np.abs(y[:len(y)//hop*hop].reshape(-1,hop)),axis=1))
        if not blocks:
            return
        env=np.concatenate(blocks)
        rise=np.maximum(0,env-np.r_[0.,env[:-1]])
        if rise.max()<1e-5:
            return
        peaks=find_peaks(np.r_[0.,rise,0.],height=max(rise.max()*.045,np.percentile(rise,93)),
                         distance=round(.085*SR/hop))[0]-1
        if not len(peaks):
            return
        def onset(i):
            a=int(i)*hop
            lo=max(0,a-hop)
            y=np.diff(pcm[lo:a+hop,channel],n=2,prepend=[0.,0.])
            y=np.abs(y)
            if lo:
                y[:2]=0
            noise=np.median(y[:hop//2]) if a else 0
            sample=lo+int(np.argmax(y>=max(noise*6,y.max()*.025)))
            # Lossy codecs can introduce a small pre-echo before a clean attack.
            # Use the first steep rise out of silence, not that pre-echo.
            if sample>hop*4:
                window=np.abs(pcm[sample-hop*4:sample+hop*2,channel])
                level=window.max()
                if level and np.max(window[:hop*2])<level*.005:
                    sample=sample-hop*4+int(np.argmax(window>=level*.25))
            return sample
        ts=np.array([onset(i) for i in peaks])/SR
        weights=rise[peaks]
    g=Grid(d)
    step=g.parts[0]["step"]
    # A silence boundary can precede the first strong accent by many bars.
    origin=g.offset+round((ts[0]-g.offset)/(g.n*step))*g.n*step
    if origin<ts[0]-.1:
        origin+=g.n*step
    if ts[0]>.05 and weights[0]>=np.percentile(weights,75)*.8:
        origin=float(ts[0])
    if len(ts)>=5:
        gaps=[]
        for k in range(1,min(24,len(ts))):
            dt=ts[k:]-ts[:-k]
            beats=np.maximum(1,np.rint(dt/step))
            ok=(beats>=2)&(abs(dt/beats-step)<step*.016)
            gaps.extend((dt[ok]/beats[ok]).tolist())
        if gaps:
            step=float(np.median(gaps))
        # Repeated sample intervals (loops, sequenced percussion) give a
        # stronger measurement than fitting the tails of noisy hits.
        lag=round(step*SR)
        edges=np.rint(ts*SR).astype(int)
        for cnt in (g.n,1):
            j=np.searchsorted(edges,edges+cnt*lag-round(lag*.04))
            gap=(edges[j[j<len(edges)]]-edges[j<len(edges)])
            gap=gap[abs(gap-cnt*lag)<lag*.04]
            if len(gap)>=4:
                stride=int(np.median(gap))
                if (abs(gap-stride)<=1).mean()>=.65:
                    exact=gap[abs(gap-stride)<=1]
                    step=(stride if np.mean(exact==stride)>.8 else float(np.mean(exact)))/(SR*cnt)
                    if abs(ts[0]-origin)<step*.2 or origin<.1 and ts[0]>.1:
                        origin=float(ts[0])
                    if 25<=240/g.den/step<=300 and 0<=origin<d["duration"]:
                        d.update(bpm=round(240/g.den/step,3),offset=origin,grid_source=source,beats=[])
                        return
        # Weighted phase histogram, followed by trimmed least squares.
        bins=128
        hist=np.bincount((ts/step*bins).round().astype(int)%bins,weights=weights,minlength=bins)
        phase=np.argmax(sum(np.roll(hist,j) for j in range(-2,3)))*step/bins
        origin=phase+round((origin-phase)/step)*step
        for tol in (.15,.08,.045):
            idx=np.rint((ts-origin)/step)
            ok=abs(ts-origin-idx*step)<step*tol
            if ok.sum()<5 or np.ptp(idx[ok])<4:
                break
            newstep,intercept=np.polyfit(idx[ok],ts[ok],1,w=weights[ok])
            if abs(newstep/step-1)>.02:
                break
            step,origin=float(newstep),float(intercept)
        bpm=240/g.den/step
        if 25<=bpm<=300 and len(gaps)>=4:
            d["bpm"]=round(bpm,3)
    close=ts[np.argmin(abs(ts-origin))]
    if abs(close-origin)<.045:
        origin=float(close)
    if origin<0 or origin>=d["duration"]:
        origin=float(ts[0])
    d.update(offset=origin,grid_source=source,beats=[])
