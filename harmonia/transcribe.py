"""Local MIDI transcription. Times refer to the original, unquantized recording."""
from bisect import bisect_left
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import numpy as np

# This file is also run under the optional isolated CUDA interpreter.
if __name__=="__main__":
    SR=44100
else:
    from . import SR, MODEL, GPU, ROOT

ASSEMBLE="Ghép nốt MIDI"
HUM="YIN · CPU"
CPU="Basic Pitch · CPU"
CUDA="Basic Pitch · CUDA"


def _mono(pcm):
    x=np.mean(pcm,axis=1,dtype=np.float32)
    if np.mean(x*x)<.001*np.mean(pcm[:,0]**2):
        x=pcm[:,0]
    return x


def _finish(notes,duration):
    if not notes:
        return []
    # Normalize across the take, retaining softer attacks in the same phrase.
    ref=max(1e-6,np.percentile([e[3] for e in notes],95))
    return [dict(start=round(float(a),5),end=min(duration,round(float(b),5)),note=int(n),
                 velocity=int(min(122,25+82*(max(0,level)/ref)**.42)))
            for a,b,n,level in sorted(notes) if b>a and a<duration]


def _yin(frames):
    """YIN difference via FFT cross-correlation of fixed-width windows."""
    from scipy.fft import rfft
    from scipy.fft import irfft
    width=256
    rate=SR//6
    lag=128
    x=frames-frames.mean(axis=1,keepdims=True)
    sums=np.pad(np.cumsum(x*x,axis=1),((0,0),(1,0)))
    corr=irfft(rfft(x,n=512)*rfft(x[:,:width],n=512).conj(),n=512)[:,:lag+1]
    diff=np.maximum(0,sums[:,width:]-sums[:,:lag+1]+sums[:,width,None]-2*corr)
    score=np.ones_like(diff)
    score[:,1:]=diff[:,1:]*np.arange(1,lag+1)/np.maximum(np.cumsum(diff[:,1:],axis=1),1e-12)
    # First strong minimum resists octave doubling on harmonically rich vowels.
    minima=(score[:,1:-1]<score[:,:-2])&(score[:,1:-1]<=score[:,2:])
    minima[:,:5]=False
    candidates=np.where(minima,score[:,1:-1],1.)
    strong=candidates<.14
    idx=1+np.where(strong.any(axis=1),strong.argmax(axis=1),candidates.argmin(axis=1))
    i=np.arange(len(x))
    a,b,c=(score[i,idx+j] for j in (-1,0,1))
    delta=np.clip(.5*(a-c)/np.maximum(a+c-2*b,1e-8),-.5,.5)
    midi=69+12*np.log2(rate/((idx+delta)*440))
    level=np.sqrt(np.mean(x[:,width//2:width]**2,axis=1))
    return np.where((b<.29)&minima.any(axis=1),midi,0),level


def _runs(mask):
    edges=np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return zip(edges[::2],edges[1::2])


def _hum(pcm,report):
    from scipy.ndimage import gaussian_filter1d
    from scipy.ndimage import median_filter
    from scipy.signal import resample_poly
    hop=294  # 150 measurements/second at 44.1 kHz
    fps=SR//hop
    count=(len(pcm)+hop-1)//hop
    pitch=np.zeros(count,"f")
    level=np.zeros(count,"f")
    for k in range(0,count,900):
        report(int(88*k/count),HUM)
        stop=min(count,k+900)
        # Include neighboring context for the resampling filter, even mid-take.
        a=k*hop-192*6
        b=(stop-1)*hop+192*6
        buf=_mono(pcm[max(0,a):b])
        block=resample_poly(np.pad(buf,(max(0,-a),max(0,b-len(pcm)))),1,6)
        frame=np.lib.stride_tricks.sliding_window_view(block,384)[::hop//6]
        pitch[k:stop],level[k:stop]=_yin(frame)
    report(89,ASSEMBLE)
    floor=max(.00035,float(np.percentile(level,99))*.022)
    voiced=(pitch>0)&(level>=floor)
    # Bridge only brief dropouts. True pauses articulate repeated notes.
    for a,b in _runs(~voiced):
        if a and b<count and b-a<=4 and abs(pitch[a-1]-pitch[b])<1.2:
            pitch[a:b]=np.linspace(pitch[a-1],pitch[b],b-a+2)[1:-1]
            voiced[a:b]=True
    notes=[]
    next_report=0
    for a,b in _runs(voiced):
        if a>=next_report:
            report(90+int(8*a/count),ASSEMBLE)
            next_report=a+3000
        if b-a<11:
            continue
        track=median_filter(pitch[a:b],size=9,mode="nearest")
        jumps=np.r_[0,np.flatnonzero(abs(np.diff(track))>1.2)+1,len(track)]
        for left,right in zip(jumps,jumps[1:]):
            track[left:right]=gaussian_filter1d(track[left:right],sigma=4.7)
        # A pitch must move beyond the midpoint by 14 cents before it changes.
        # This keeps vibrato inside one MIDI note while permitting half steps.
        current=round(float(track[0]))
        labels=np.empty(len(track),np.int16)
        for i,value in enumerate(track):
            if abs(float(value)-current)>.64:
                current=round(float(value))
            labels[i]=current
        edges=np.r_[0,np.flatnonzero(np.diff(labels))+1,len(track)]
        stable=[]
        for i,j in zip(edges,edges[1:]):
            if j-i<11:
                continue
            n=int(labels[i])
            if stable and n==stable[-1][2] and i-stable[-1][1]<=10:
                stable[-1][1]=j
            else:
                stable.append([i,j,n])
        for m,(i,j,n) in enumerate(stable):
            # Divide a brief portamento between the two closest steady tones.
            left=stable[m-1][1] if m else 0
            right=stable[m+1][0] if m+1<len(stable) else len(track)
            first=a+(left+i)//2 if i-left<=12 else a+i
            last=a+(j+right)//2 if right-j<=12 else a+j
            notes.append((first/fps,last/fps,n,float(np.mean(level[first:last]))))
    return notes


def _filter_harmonics(pcm,events,report):
    """Check weak simultaneous octaves against actual fundamental amplitudes."""
    from scipy.fft import rfft
    notes=[]
    attacks={}
    events.sort()
    for a,b,n,*_ in events:
        attacks.setdefault(n,[]).append(a)
    cache={}
    for k,(a,b,n,level,peak,attack) in enumerate(events):
        if k%256==0:
            report(93+int(5*k/len(events)),ASSEMBLE)
        # Group nearby attacks, with enough frequency resolution for the bass.
        key=round(a*40)
        if key not in cache:
            start=max(0,round(key*SR/40))
            x=_mono(pcm[start:start+4096])
            cache[key]=np.abs(rfft(x*np.hanning(len(x)),8192))*4/max(1,len(x))
            if len(cache)>4:
                del cache[min(cache)]
        spec=cache[key]
        def amplitude(note):
            ix=round(440*2**((note-69)/12)*8192/SR)
            w=max(1,round(ix*.018))
            return float(np.max(spec[ix-w:ix+w+1]))
        fundamental=amplitude(n)
        bleed=False
        for offset in (12,19,24):
            base=n-offset
            starts=attacks.get(base,[])
            j=bisect_left(starts,a-.07)
            if j<len(starts) and starts[j]-a<.07 and (
                peak<.65 and attack<.86 and fundamental<amplitude(base)*.435
            ):
                bleed=True
                break
        if not bleed:
            notes.append((a,b,n,.2*level+.8*fundamental))
    return notes


def _poly(pcm,model,report,cuda=False):
    """Decode onset and note activations at the model's native hop of 256."""
    from scipy.signal import resample_poly
    if cuda:
        bins=list((Path(sys.prefix)/"Lib"/"site-packages"/"nvidia").glob("*/bin"))
        handles=[os.add_dll_directory(str(path)) for path in bins]
        os.environ["PATH"]=os.pathsep.join(map(str,bins))+os.pathsep+os.environ["PATH"]
    import onnxruntime as ort
    providers=["CPUExecutionProvider"]
    if cuda:
        ort.preload_dlls(directory="")
        providers.insert(0,("CUDAExecutionProvider",{
            "gpu_mem_limit":1536*1024*1024,"cudnn_conv_algo_search":"HEURISTIC",
            "arena_extend_strategy":"kSameAsRequested"}))
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=min(4,os.cpu_count() or 1)
    opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(model),sess_options=opts,providers=providers)
    name=session.get_inputs()[0].name
    heads=["StatefulPartitionedCall:1","StatefulPartitionedCall:2"]
    width,hop=43844,256
    # Discard poorly conditioned edges of each window. All retained hops
    # land on one audio clock. Sustains carry across inference batches.
    trim,stride=30,112
    batch=8 if cuda else 3
    total=(len(pcm)+2*hop-1)//(2*hop)
    step=2*hop/SR
    active={}
    notes=[]

    def release(key):
        first,last,peak,attack,energy,onset_frame=active.pop(key)
        if last-first+1>=6 and (peak>=.51 or peak>=.38 and attack>=.48):
            start=onset_frame if attack>.48 else first
            notes.append((start*step,(last+1)*step,int(key)+21,energy*peak,peak,attack))

    for k in range(0,total,stride*batch):
        report(int(93*k/total),CUDA if cuda else CPU)
        size=batch if cuda else min(batch,(total-k+stride-1)//stride)
        a=(k-trim)*hop*2
        b=a+2*((size-1)*stride*hop+width)
        audio=np.pad(_mono(pcm[max(a,0):b]),(max(-a,0),max(b-len(pcm),0)))
        x=resample_poly(audio,1,2)
        samples=np.stack([x[i:i+width] for i in range(0,size*stride*hop,stride*hop)])
        note,onset=session.run(heads,{name:samples[:,:,None]})
        if cuda and "CUDAExecutionProvider" not in session.get_providers():
            raise RuntimeError("CUDA unavailable")
        note=note[:,trim:trim+stride].reshape(-1,88)
        onset=onset[:,trim:trim+stride].reshape(-1,88)
        energy=audio[trim*hop*2:(trim+size*stride)*hop*2].reshape(-1,hop*2)
        energy=np.sqrt(np.mean(energy**2,axis=1))
        for i in range(min(len(note),total-k)):
            idx=k+i
            frame=note[i]
            hit=onset[i]
            level=float(energy[i])
            for key in list(active):
                first,last=active[key][:2]
                retrigger=(idx-first>=7 and hit[key]>.57 and
                           (i==0 or onset[i-1,key]<=.57) and frame[key]>.29)
                if idx-last>4 or retrigger:
                    release(key)
            if level<.00018:
                continue
            for key in np.flatnonzero(frame>.24):
                p,h=float(frame[key]),float(hit[key])
                event=active.get(key)
                if event is None:
                    if p<.41 and h<.39:
                        continue
                    active[key]=[idx,idx,p,h,level,idx]
                else:
                    event[1]=idx
                    event[2]=max(event[2],p)
                    if idx-event[0]<6:
                        if h>event[3]:
                            event[3]=h
                            event[5]=idx
                        event[4]=max(event[4],level)
    for key in list(active):
        release(key)
    return _filter_harmonics(pcm,notes,report)


def _gpu(pcm,report):
    with tempfile.TemporaryDirectory(dir=Path(pcm.filename).parent) as temp:
        folder=Path(temp)
        cmd=[str(GPU),"-I",str(ROOT/"harmonia"/"transcribe.py"),str(MODEL),str(pcm.filename),temp]
        with (folder/"log").open("w+",encoding="utf8",errors="replace") as log:
            proc=subprocess.Popen(cmd,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                started=time.monotonic()
                while proc.poll() is None:
                    flag=folder/"progress"
                    p=int(flag.read_text() or 0) if flag.exists() else 0
                    if report(p,CUDA,False):
                        (folder/"pause").touch()
                        try:
                            report(p,CUDA)
                        finally:
                            (folder/"pause").unlink(missing_ok=True)
                    if not flag.exists() and time.monotonic()-started>150:
                        raise RuntimeError("CUDA startup timeout")
                    time.sleep(.1)
                if proc.returncode:
                    log.seek(0)
                    raise RuntimeError(log.read()[-700:])
                return json.loads((folder/"events.json").read_text(encoding="utf8"))
            finally:
                if proc.poll() is None:
                    from .processes import stop_job
                    stop_job(proc)


def extract(pcm,mode,report,device="Auto"):
    """Return independent note events in seconds and the actual backend used."""
    if mode not in ("poly","hum"):
        raise ValueError("Chế độ chuyển MIDI không hợp lệ.")
    if not len(pcm):
        return [],HUM if mode=="hum" else CPU
    if mode=="hum":
        notes,engine=_hum(pcm,report),HUM
    else:
        wants_cuda=device=="CUDA" or (device=="Auto" and len(pcm)>=180*SR)
        notes=None
        if (wants_cuda and GPU.is_file() and os.getenv("HARMONIA_CPU")!="1"
                and isinstance(pcm,np.memmap) and pcm.filename and not pcm.offset
                and pcm.dtype==np.float32 and pcm.flags.c_contiguous
                and pcm.nbytes==Path(pcm.filename).stat().st_size):
            try:
                notes,engine=_gpu(pcm,report),CUDA
            except (OSError,ValueError,RuntimeError,subprocess.SubprocessError):
                logging.exception("MIDI conversion falling back to CPU")
        if notes is None:
            report(0,CPU)
            notes,engine=_poly(pcm,MODEL,report),CPU
    report(99,ASSEMBLE)
    return _finish(notes,len(pcm)/SR),engine


if __name__=="__main__":
    model,filename,dest=sys.argv[1:]
    folder=Path(dest)
    def _report(p,stage):
        while (folder/"pause").exists():
            time.sleep(.1)
        (folder/"progress").write_text(str(p))
    raw=np.memmap(filename,mode="r",dtype="<f4").reshape(-1,2)
    result=_poly(raw,model,_report,True)
    (folder/"events.json").write_text(json.dumps(result),encoding="utf8")
