"""Spectral peak interpolation, bass salience, percussive flux, pulse tracking."""
import numpy as np
from . import SR,FPS,core
from .inference import mono22

def normalize(a):
    return a/np.maximum(a.max(axis=-1,keepdims=True),1e-8)

def magnitude(x,n,cols):
    from scipy.fft import rfft
    if core:
        return core.magnitude(np.ascontiguousarray(x,dtype="f4"),n,cols)
    return np.abs(rfft(x,n=n,axis=-1)[:,:cols])

def spectral(pcm,report):
    from scipy import ndimage as ndi
    n=int(np.ceil(len(pcm)/2205))
    salience=np.zeros((n,88),dtype="f")
    energy=np.zeros(n,dtype="f")
    onset=np.zeros(n*5,dtype="f")
    sub=np.zeros_like(onset)
    length=4608
    window=np.hanning(length).astype("f")
    for start in range(0,n,160):
        report(11+int(28*start/n),"Tách phổ hòa âm và bass")
        end=min(n,start+160)
        lo=int(start*1102.5)-length
        hi=int(end*1102.5)+length
        x=mono22(pcm[max(0,2*lo):hi*2])
        x=np.pad(x,(max(0,-lo),length))
        pts=length+((np.arange(end-start)+.5)*1102.5).astype(int)
        waves=np.lib.stride_tricks.sliding_window_view(x,length)[pts-length//2]
        energy[start:end]=np.mean(waves[:,1300:3300]**2,axis=1)**.5
        mag=magnitude(waves*window,8192,1024)
        # Parabolic peak positions on log magnitude. Ignore bins under local floor.
        mid=mag[:,1:-1]
        r,k=np.nonzero((mid>mag[:,:-2])&(mid>=mag[:,2:])&(mid>mag.max(axis=1)[:,None]*.013))
        k+=1
        l,c,h=[np.log(mag[r,k+i]+1e-9) for i in (-1,0,1)]
        delta=.5*(l-h)/np.minimum(l-2*c+h,-1e-8)
        midi=69+12*np.log2((k+delta)*22050/(8192*440))
        ix=np.round(midi).astype(int)
        w=mag[r,k]**.77*np.exp(-3.3*(midi-ix)**2)
        ok=(ix>=26)&(ix<100)
        np.add.at(salience,(start+r[ok],ix[ok]-21),w[ok])
        # Onsets at 100 Hz. A separate low band measures accents.
        t=length+(np.arange(-1,(end-start)*5)*220.5).astype(int)
        short=np.lib.stride_tricks.sliding_window_view(x,1024)[t-512]
        power=magnitude(short*np.hanning(1024).astype("f"),1024,360)
        flux=np.maximum(np.diff(np.log1p(4*power),axis=0),0)
        onset[5*start:5*end]=flux.sum(1)
        sub[5*start:5*end]=flux[:,:8].sum(1)
    salience=ndi.uniform_filter1d(salience,3,axis=0)
    # De-emphasize upper partials implied by lower fundamentals.
    for offset,amount in ((28,.13),(19,.31),(12,.42),(24,.18)):
        salience[:,offset:]-=np.maximum(0,salience[:,:-offset])*amount
    return normalize(np.maximum(0,salience)),energy,onset,sub

def pulse(flux,sub,duration):
    from scipy import ndimage as ndi
    from scipy import signal
    f=np.clip(flux-ndi.median_filter(flux,13)*.8,0,None)
    f=ndi.gaussian_filter1d(f,1.)
    f=np.minimum(f,np.percentile(f,99.8)+1e-5)
    if len(f)<170 or f.max()<.001:
        return dict(bpm=120.,meter="4/4",offset=0.,beatConfidence=0,meterConfidence=0,beats=[])
    corr=signal.correlate(f,f,mode="full",method="fft")[len(f)-1:]
    corr=corr/(float(corr[0])+1e-8)
    lag=np.linspace(30,100,1401)
    score=sum(w*np.interp(lag*j,np.arange(len(corr)),corr,right=0.) for j,w in [(1,1),(2,.57),(3,.39),(4,.32)])
    score*=np.exp(-.6*np.log(lag/52)**2)
    best=lag[np.argmax(score)]
    bpm=round(float(6000/best),3)
    period=6000/bpm
    sm=ndi.gaussian_filter1d(f,2.2)
    phases=np.arange(0,period,1.)
    grid=phases[:,None]+np.arange(int(len(f)/period)+1)*period
    phase=phases[np.argmax(np.interp(grid,np.arange(len(sm)),sm,right=0).sum(1))]
    if phase>period*.8:
        phase-=period
    if abs(phase)<3.5:
        phase=0.
    taps=np.arange(phase,len(f),period)
    total=normalize(f)+normalize(ndi.gaussian_filter1d(sub,1.))*.54
    accents=np.interp(taps,np.arange(len(f)),ndi.maximum_filter1d(total,9))
    def contrast(k):
        v=np.array([np.mean(accents[i::k]) if len(accents)>i else 0 for i in range(k)])
        return (v.max()-v.mean())/(v.mean()+.01),int(v.argmax())
    triple,ti=contrast(3)
    four,fi=contrast(4)
    meter,index=("3/4",ti) if len(taps)>=8 and triple>four+.11 else ("4/4",fi)
    off=(phase+index*period)/100
    if off<0:
        off+=int(meter[0])*period/100
    if off>int(meter[0])*period/100-.065:
        off=0
    beats=[]
    for t in taps:
        if t<0:
            continue
        left=max(0,int(t-period*.11))
        right=min(len(f),round(t+period*.11)+1)
        z=left+np.argmax(f[left:right])
        beats.append(round(float((z if f[z]>.15*f.max() else t)/100),3))
    return dict(bpm=float(bpm),meter=meter,offset=round(float(off),3),beats=beats,
        beatConfidence=round(float(min(.98,score.max()*.63)),3),
        meterConfidence=round(float(min(.93,.25+abs(triple-four)))*min(1,len(taps)/12),3))
