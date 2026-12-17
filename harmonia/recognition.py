"""Frame evidence + key and bass priors + transition-penalized sequence decoding."""
import numpy as np
from . import FPS
from .theory import PITCH,FORMS,voice,symbol
from .dsp import normalize

KEYS=np.array([[6.35,2.23,3.48,2.33,4.38,4.09,2.52,5.19,2.39,3.66,2.29,2.88],
               [6.33,2.68,3.52,5.38,2.60,3.53,2.54,4.75,3.98,2.69,3.34,3.17]])
PATTERNS=np.stack([np.roll(k,i) for k in KEYS for i in range(12)])
PATTERNS-=PATTERNS.mean(axis=1,keepdims=True)
PATTERNS/=np.linalg.norm(PATTERNS,axis=1,keepdims=True)
VOCAB=[(r,q) for q in FORMS for r in range(12)]
MASK=np.array([[int((p-r)%12 in {i%12 for i in FORMS[q]}) for p in range(12)] for r,q in VOCAB],dtype="f")
ROOTS=np.array([r for r,q in VOCAB])
SIZE=MASK.sum(1)
TEMPLATE=MASK/np.sqrt(SIZE[:,None])
FOLD=np.eye(12,dtype="f")[np.arange(21,109)%12]

def key_of(chroma,bass):
    x=chroma.mean(axis=0)+.32*bass.mean(axis=0)
    if x.max()<.02:
        return dict(key="?",scale="?",keyConfidence=0.)
    x=x-x.mean()
    scores=PATTERNS@x/(np.linalg.norm(x)+1e-7)
    idx=int(np.argmax(scores))
    conf=max(0,min(.98,scores[idx]*.56+(scores[idx]-np.partition(scores,-2)[-2])*1.7))
    return dict(key=PITCH[idx%12],scale=("Major" if idx<12 else "Minor"),keyConfidence=round(float(conf),3))

def features(dsp,net,energy):
    from scipy import ndimage as ndi
    sal=dsp
    if net is not None:
        ai=normalize(np.maximum(net-.095,0)**.85)
        sal=.52*dsp+.48*ai
    # Project the polyphonic salience and low-register line independently.
    octaves=np.pad(sal,((0,0),(9,11))).reshape(len(sal),9,12)
    chroma=normalize(octaves.max(1)+.16*(sal@FOLD))
    bass=sal[:,:36]*np.exp(-np.arange(36)*.050)
    bass=normalize(np.maximum(bass-bass.max(axis=1,keepdims=True)*.24,0)@FOLD[:36])
    threshold=max(1e-5,np.percentile(energy,95)*.012)
    silent=energy<threshold
    chroma[silent]=0
    bass[silent]=0
    return ndi.gaussian_filter1d(chroma,.95,axis=0),ndi.gaussian_filter1d(bass,1.25,axis=0),silent,sal

def decode(chroma,bass,silent,rhythm,key,duration,report):
    n=len(chroma)
    prior=np.zeros(len(MASK))
    if key["key"]!="?":
        steps=[0,2,4,5,7,9,11] if key["scale"]=="Major" else [0,2,3,5,7,8,10]
        allowed=np.roll(np.isin(np.arange(12),steps),PITCH.index(key["key"]))
        prior=-.009*(MASK@(~allowed).astype("f"))
    fixed=prior-.032*(SIZE-3)
    fixed-=np.array([.016 if q.startswith("sus") else 0 for r,q in VOCAB])
    # Uniform change penalty makes exact Viterbi O(frames * vocabulary).
    # Store only the winning predecessor and whether a transition occurred.
    changes=np.empty((n,len(MASK)+1),bool)
    leaders=np.zeros(n,dtype=int)
    delta=np.zeros(len(MASK)+1)
    margin=np.zeros(n)
    fit=np.zeros(n)
    beats=np.array(rhythm["beats"])
    penalty=np.full(n,1.20)
    for t in beats:
        i=round(t*FPS)
        penalty[max(0,i-1):i+2]=1.05
    for start in range(0,n,500):
        report(76+int(start/n*14),"Giải mã chuỗi hợp âm")
        part=slice(start,min(start+500,n))
        x=chroma[part]
        b=bass[part]
        sim=(x@TEMPLATE.T)/np.maximum(.001,np.linalg.norm(x,axis=1,keepdims=True))
        score=sim+fixed+.058*b[:,ROOTS]+.035*(b@MASK.T)/np.maximum(1,b.sum(1,keepdims=True))
        # Discourage extensions when required tones are absent.
        score-=.058*(np.maximum(.36-x,0)@MASK.T)
        top=np.partition(score,-2,axis=1)[:,-2:]
        margin[part]=top[:,1]-top[:,0]
        fit[part]=sim.max(1)
        emission=np.column_stack([score,np.where(silent[part],1.5,.56)])
        for j,row in enumerate(emission):
            i=start+j
            lead=int(delta.argmax())
            leaders[i]=lead
            alt=delta[lead]-penalty[i]
            changes[i]=delta<alt
            delta=np.maximum(delta,alt)+row
    states=np.empty(n,dtype=int)
    s=int(delta.argmax())
    for i in range(n-1,-1,-1):
        states[i]=s
        if changes[i,s]:
            s=leaders[i]
    boundaries=np.r_[0,np.flatnonzero(np.diff(states))+1,n]
    output=[]
    for a,z in zip(boundaries,boundaries[1:]):
        if states[a]==len(MASK):
            label="N"
            conf=float(silent[a:z].mean())
        else:
            r,q=VOCAB[states[a]]
            low=bass[a:z].mean(0)
            b=int(low.argmax())
            if low[b]<.56 or low[b]<low[r]+.28 or (b-r)%12 not in {i%12 for i in FORMS[q]}:
                b=r
            label=symbol(r,q,b)
            conf=float(np.clip((fit[a:z].mean()-.52)*1.42+margin[a:z].mean()*3.2,0,.99))
        output.append(dict(start=float(a/FPS),end=min(float(z/FPS),duration),name=label,
                           confidence=round(conf,3),notes=voice(label)))
    return output

def line(sal,low,duration):
    from scipy import ndimage as ndi
    pitches=np.arange(21,109)
    weights=np.where((pitches>=27)&(pitches<=56),np.exp((47-pitches)*.053),0) if low else np.where(
        (pitches>=55)&(pitches<=91),np.exp((pitches-64)*.037),0)
    x=ndi.gaussian_filter1d(sal,1.05,axis=0)
    active=x*weights
    idx=active.argmax(1)
    strength=x[np.arange(len(x)),idx]
    notes=ndi.median_filter(np.where(strength>(.23 if low else .28),idx+21,0),3)
    edges=np.r_[0,np.flatnonzero(np.diff(notes))+1,len(notes)]
    return [dict(start=float(a/FPS),end=min(float(z/FPS),duration),note=int(notes[a]),
                 confidence=round(min(1.,float(strength[a:z].mean())),3))
            for a,z in zip(edges,edges[1:]) if z-a>=3 and notes[a]]
