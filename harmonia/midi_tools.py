"""Non-destructive transformations shared by playback, the roll and SMF export."""
import math
import numpy as np
from .theory import PITCH
from . import SR
from .beatgrid import Grid,sample_frame

GRID={"off":0,"16":.25,"8":.5,"4":1,"8T":1/3}
DEFAULT={"grid":"off","minimum":0,"scale":"off"}

def options(obj):
    grid=obj.get("grid","off")
    scale=obj.get("scale","off")
    if grid not in GRID or scale not in ("off","snap","filter"):
        raise ValueError("MIDI")
    return dict(grid=grid,scale=scale,minimum=min(150,max(0,int(obj.get("minimum",0)))))

def tempo(d,op,at=0):
    if op=="beat":
        return {"offset":max(0,min(float(at),d["duration"]-.001))}
    bpm=round(d["bpm"]*{"half":.5,"double":2}[op],3)
    if not 25<=bpm<=300:
        raise ValueError("25 – 300 BPM")
    return {"bpm":bpm}

def polish(events,d,opt,drums=False):
    if not opt or opt==DEFAULT:
        return events
    grid=Grid(d)
    step=GRID[opt["grid"]]*grid.den/4
    key=PITCH.index(d["key"]) if d["key"] in PITCH else 0
    allowed={0,2,3,5,7,8,10} if d["scale"]=="Minor" else {0,2,4,5,7,9,11}
    mode="off" if drums or d["key"] not in PITCH else opt["scale"]
    if grid.native:
        rows=[(e["start"],e["end"],e["notes"] if "notes" in e else [e["note"]]) for e in events]
        result=[]
        for i,a,b,notes in grid.native.polish(rows,step,d["duration"],opt["minimum"],key,d["scale"]=="Minor",mode):
            item=dict(events[i],start=a,end=b)
            if "notes" in item:
                item["notes"]=notes
            else:
                item["note"]=notes[0]
            result.append(item)
        return result
    def pitch(n):
        if mode=="off" or (n-key)%12 in allowed:
            return n
        if mode=="filter":
            return None
        return next(i for i in (n-1,n+1) if 0<=i<=127 and (i-key)%12 in allowed)
    out=[]
    for e in events:
        a,b=e["start"],e["end"]
        if (b-a)*1000+1e-6<opt["minimum"]:
            continue
        z=e.copy()
        if step:
            a=max(0,grid.snap(a,step))
            if a>=d["duration"]:
                a=max(0,grid.beat_to_time(grid.time_to_beat(a)-step))
            z["start"]=a
            z["end"]=min(d["duration"],a+b-e["start"])
        if "notes" in z:
            z["notes"]=list(dict.fromkeys(i for n in e["notes"] if (i:=pitch(n)) is not None))
            if not z["notes"]:
                continue
        else:
            z["note"]=pitch(e["note"])
            if z["note"] is None:
                continue
        out.append(z)
    return out

def prepare(data,parts,opt):
    if not opt or opt==DEFAULT:
        return data,parts
    d=data.copy()
    for k in ("chords","bass","melody"):
        d[k]=polish(data.get(k,[]),data,opt)
    return d,{k:{**p,"notes":polish(p["notes"],data,opt,k=="drums")} for k,p in parts.items()}

def _tick(hz,level):
    t=np.arange(round(SR*.045))/SR
    return (level*np.cos(hz*2*np.pi*t)*np.exp(-125*t)).astype("f4")

_TICKS=(_tick(1160,.44),_tick(1980,.72))

def pulse(timing,start,count,speed):
    """Mix after time stretching. Include tails across arbitrary buffer cuts."""
    if len(timing)==2:
        grid,gain=timing
    else:
        bpm,meter,offset,gain=timing
        grid=Grid(dict(bpm=bpm,meter=meter,offset=offset))
    y=np.zeros(count,dtype="f4")
    first=math.floor(grid.time_to_beat(start-.046*speed))
    last=math.ceil(grid.time_to_beat(start+count*speed/SR))
    for i in range(max(0,first),last+1):
        left=sample_frame((grid.beat_to_time(i)-start)/speed)
        tick=_TICKS[int(i%grid.n==0)]
        a,b=max(0,left),min(count,left+len(tick))
        if a<b:
            y[a:b]+=gain*tick[a-left:b-left]
    return y[:,None]
