"""Polyphonic posteriorgram extraction. One row per 50 ms, MIDI 21..108."""
from pathlib import Path
import logging
import os
import subprocess
import tempfile
import time
import numpy as np
from . import MODEL,GPU,ROOT,SR,FPS

def mono22(pcm):
    from scipy.signal import resample_poly
    x=pcm.mean(axis=1)
    if np.mean(x*x)<.001*np.mean(pcm[:,0]**2):
        x=pcm[:,0]
    return resample_poly(x,1,2).astype("f")

def frames(pcm,report,high=False,device="Auto"):
    wants_gpu=device=="CUDA" or (device=="Auto" and len(pcm)>=SR*180)
    if wants_gpu and GPU.exists() and os.getenv("HARMONIA_CPU")!="1":
        try:
            result=gpu(pcm,report,high)
            return result,"Basic Pitch · CUDA"
        except (OSError,RuntimeError,ValueError,subprocess.SubprocessError):
            logging.exception("CUDA unavailable, falling back to CPU")
    from .network import predict
    import onnxruntime as ort
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=min(4,os.cpu_count() or 1)
    opts.inter_op_num_threads=1
    sess=ort.InferenceSession(str(MODEL),sess_options=opts,providers=["CPUExecutionProvider"])
    return predict(sess,pcm,high,report,mono22,3),"Basic Pitch · CPU"

def gpu(pcm,report,high):
    """Dedicated CUDA runtime. Exchange files in a private temporary directory."""
    with tempfile.TemporaryDirectory(dir=Path(pcm.filename).parent) as tmp:
        result=Path(tmp)/"p.npy"
        with (Path(tmp)/"log.txt").open("w+",encoding="utf8") as log:
            env=os.environ.copy()
            env.pop("PYTHONPATH",None)
            env.pop("PYTHONHOME",None)
            proc=subprocess.Popen([str(GPU),"-I",str(ROOT/"harmonia"/"network.py"),str(MODEL),
                                  str(pcm.filename),str(result),str(int(high))],stdout=log,stderr=log,env=env,
                                  creationflags=subprocess.CREATE_NO_WINDOW)
            try:
                start=time.monotonic()
                while proc.poll() is None:
                    flag=Path(tmp)/"progress"
                    p=(int(flag.read_text() or 0) if flag.is_file() else 0)
                    hold=report(p,"Basic Pitch · CUDA",False)
                    if hold:
                        Path(tmp,"pause").touch()
                        try:
                            report(p,"Basic Pitch · CUDA")
                        finally:
                            Path(tmp,"pause").unlink(missing_ok=True)
                    if not p and time.monotonic()-start>150:
                        raise RuntimeError("CUDA startup timeout")
                    time.sleep(.09)
                if proc.returncode:
                    log.seek(0)
                    raise RuntimeError(log.read()[-1800:])
                return np.load(result,allow_pickle=False)
            finally:
                if proc.poll() is None:
                    from .processes import stop_job
                    stop_job(proc)
