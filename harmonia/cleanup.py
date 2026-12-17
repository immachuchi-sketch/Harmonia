"""Length-preserving cleanup. Neural passes use the same local worker as splitting."""
import numpy as np
from .separation import raw
from . import SR

PASSES = ("dry","denoise","bleed","highpass","gate","peak")


def true_peak(x, progress=lambda f: None):
    from scipy import signal
    peak = 0.
    for i in range(0, len(x), SR*3):
        progress(i/len(x))
        a, b = max(0,i-64), min(len(x), i+SR*3)
        segment = signal.resample_poly(x[a:b+64],4,1,axis=0,window=("kaiser",8.6))
        peak = max(peak,float(np.max(np.abs(segment[4*(i-a):4*(b-a)]))))
    return peak


def polish(pcm, key, passes, folder, progress):
    from scipy import signal
    from scipy.ndimage import maximum_filter1d
    from scipy.ndimage import uniform_filter1d
    result = raw(folder,"clean-"+key,pcm.shape)
    highpass = "highpass" in passes and key not in ("bass","drums","percussion","kick","snare","toms","hh","ride","crash")
    filt = signal.butter(2,30,fs=SR,btype="highpass",output="sos")
    zi = np.zeros((len(filt),2,2))
    for i in range(0,len(pcm),SR*5):
        progress(.35*i/len(pcm))
        chunk = pcm[i:i+SR*5]
        if highpass:
            chunk,zi = signal.sosfilt(filt,chunk,axis=0,zi=zi)
        result[i:i+len(chunk)] = chunk
    if "gate" in passes:
        # Estimate the floor on a 20 ms grid. Hold through short dips and
        # interpolate the gain per sample. Never remove time from the recording.
        hop = SR//50
        levels = []
        for i in range(0,len(result),hop*500):
            progress(.35+.15*i/len(result))
            x=result[i:i+hop*500]
            edges=np.arange(0,len(x),hop)
            levels.extend(np.sqrt(np.add.reduceat((x*x).mean(axis=1),edges)/np.minimum(hop,len(x)-edges)))
        floor = np.clip(np.percentile(levels,12)*1.7,.00012,.003)
        gain = np.clip((maximum_filter1d(levels,5)-floor*.45)/(floor*1.6),0,1)
        gain = uniform_filter1d(gain*gain*(3-2*gain),3)
        for i in range(0,len(result),SR*5):
            x=result[i:i+SR*5]
            x *= np.interp((np.arange(len(x))+i)/hop-.5,np.arange(len(gain)),gain)[:,None]
    if "peak" in passes:
        maximum = true_peak(result, lambda f:progress(.5+.44*f))
        if maximum>1e-6:
            for i in range(0,len(result),SR*5):
                result[i:i+SR*5] *= 10**(-1/20)/maximum
    result.flush()
    progress(1.)
    return result


def restored(outputs, step):
    from scipy import signal
    # Select the desired signal by semantic label, never by dictionary order.
    for name in ("noreverb","noecho","noechoandreverb","nonoise","dry","clean","vocals",
                 "nobleed","instrumental","noreverbecho","noechoverb","noreverbandecho"):
        if name in outputs:
            return outputs[name]
    keys=[k for k in outputs if k.startswith("no") and k!="noise"]
    if len(keys)==1:
        return outputs[keys[0]]
    raise RuntimeError(f"{step} · {list(outputs)}")


def clean(tracks, options, engine):
    passes = set(options).intersection(PASSES)
    if not passes or not tracks:
        raise ValueError("Chọn ít nhất một bước làm sạch.")
    steps = [s for s in PASSES[:3] if s in passes]
    for i,step in enumerate(steps):
        dest=engine.run(step,list(tracks.values()),i*75//len(steps),(i+1)*75//len(steps))
        tracks={key:restored(pair,step) for key,pair in zip(tracks,dest)}
    start = 75 if steps else 0
    result={}
    for i,(key,x) in enumerate(tracks.items()):
        def update(f):
            engine.report(start+round((98-start)*(i+f)/len(tracks)), "Làm sạch · "+key)
        result[key]=polish(x,key,passes,engine.folder,update)
    return result
