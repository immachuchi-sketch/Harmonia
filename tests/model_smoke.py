"""Local integration check for installed UVR model weights and runtime."""
import tempfile
from pathlib import Path
import sys
import numpy as np
from harmonia import separation,SR

def check(folder,keys):
    folder.mkdir(parents=True,exist_ok=False)
    t=np.arange(SR*4)/SR
    x=np.memmap(folder/"input.raw","<f4","w+",shape=(len(t),2))
    x[:]=(.1*np.sin(220*np.pi*t)+.06*np.sin(880*np.pi*t)*np.exp(-4*(t%.5)))[:,None]
    x.flush()
    for key in keys:
        engine=separation.Engine(folder,"CUDA",lambda *args:None)
        stems=engine._run(key,[x],"CUDA",0,100)[0]
        print(key,engine.used,list(stems),flush=True)
        assert stems and engine.used==["CUDA"]
        assert all(a.shape==x.shape and np.isfinite(a).all() for a in stems.values())
        assert any(np.abs(a).max()>1e-6 for a in stems.values())

if __name__=="__main__":
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
        check(Path(temp)/"jobs",sys.argv[1:] or ["bs","xl","drumsep","scnet"])
