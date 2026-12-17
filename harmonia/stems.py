"""Local soft spectral masks for preview. Vocals are an approximate center/lead mix."""
import shutil
import subprocess,time,os
import numpy as np
from . import SR,ROOT,HOME
from pathlib import Path

RUNTIME=Path(os.environ.get("HARMONIA_DEMUCS",HOME/"demucs"))

def installed():
    return (RUNTIME/"Scripts"/"python.exe").is_file() and (RUNTIME/"hdemucs.pt").is_file()

def demucs(pcm,folder,report):
    if not installed():
        raise ValueError("Cần chạy install.ps1 -Demucs để cài Hybrid Demucs.")
    if shutil.disk_usage(folder).free < pcm.nbytes*4+128*2**20:
        raise OSError("Không đủ dung lượng tạm cho 4 stem.")
    cmd=[str(RUNTIME/"Scripts"/"python.exe"),"-I",str(ROOT/"harmonia"/"demix.py"),str(pcm.filename),str(folder)]
    env=os.environ.copy()
    env.pop("PYTHONPATH",None)
    env.pop("PYTHONHOME",None)
    with (folder/"demucs.log").open("w+",encoding="utf8",errors="replace") as log:
        p=subprocess.Popen(cmd,stdout=log,stderr=log,env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            while p.poll() is None:
                marker=folder/"progress"
                pct=int(marker.read_text() or 0) if marker.exists() else 0
                if report(pct,"Tách stem · Hybrid Demucs",False):
                    (folder/"pause").touch()
                    report(pct,"Tách stem · Hybrid Demucs")
                    (folder/"pause").unlink(missing_ok=True)
                time.sleep(.15)
            if p.returncode:
                log.seek(0)
                raise RuntimeError("Hybrid Demucs · "+log.read()[-420:])
        finally:
            if p.poll() is None:
                from .processes import stop_job
                stop_job(p)
    return [np.memmap(folder/(str(i)+".raw"),"f4","r",shape=pcm.shape) for i in range(4)]

NAMES=("Vocal","Bass","Drums","Instruments")

def separate(pcm,folder,melody,report):
    from scipy.signal import stft
    from scipy.signal import istft
    from scipy.ndimage import median_filter
    from scipy.ndimage import gaussian_filter1d
    if shutil.disk_usage(folder).free < pcm.nbytes*4+128*2**20:
        raise OSError("Không đủ dung lượng tạm cho 4 stem.")
    dest=[np.memmap(folder/(str(i)+".raw"),"f4","w+",shape=pcm.shape) for i in range(4)]
    step=4*SR
    params=dict(fs=SR,nperseg=2048,noverlap=1536)
    for a in range(0,len(pcm),step):
        report(int(a*100/len(pcm)),"Tách stem · DSP")
        start=max(0,a-SR//3)
        stop=min(len(pcm),a+step+SR//3)
        x=pcm[start:stop].T
        f,t,z=stft(x,**params)
        mid=np.abs(z.mean(axis=0))
        magnitude=np.abs(z).mean(axis=0)
        center=np.clip(mid/(magnitude+1e-6),0,1)**6
        h=median_filter(magnitude,size=(1,15))
        p=median_filter(magnitude,size=(13,1))
        drums=p*p/(h*h+p*p+1e-9)
        bass=(1-drums)/(1+(f[:,None]/168)**6)
        spare=(1-drums-bass).clip(0,1)
        lead=np.zeros_like(magnitude)
        for event in melody:
            if event["start"]>stop/SR:
                break
            if event["end"]<start/SR:
                continue
            hit=(t+start/SR>=event["start"]) & (t+start/SR<event["end"])
            hz=440*2**((event["note"]-69)/12)
            target=np.minimum(np.abs(f/hz-np.round(f/hz))*hz,200)
            lead[:,hit]=np.exp(-(target[:,None]/(28+.012*f[:,None]))**2)
        vocals=spare*center*(.21+.76*gaussian_filter1d(lead,2,axis=1))*((f>160)&(f<7000))[:,None]
        for mem,mask in zip(dest,(vocals,bass,drums,spare-vocals)):
            _,audio=istft(z*mask.astype("f"),**params)
            last=min(len(pcm),a+step)
            mem[a:last]=audio[:,a-start:last-start].T
    for m in dest:
        m.flush()
    return dest
