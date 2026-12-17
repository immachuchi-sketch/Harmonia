"""Short-lived analysis processes. The parent keeps no inference session or SciPy workspace."""
import logging
import multiprocessing as mp
import os
from pathlib import Path
import traceback
import numpy as np
from . import SR, GPU, analysis, transcribe


def _run(out,gate,path,length,task,mode,device):
    try:
        def report(percent,text,wait=True):
            out.send(("progress",percent,text))
            if wait:
                gate.wait()
            return not gate.is_set()

        pcm=np.memmap(path,mode="r",dtype="<f4",shape=(length,2))
        result=(analysis.analyze if task=="analysis" else transcribe.extract)(pcm,mode,report,device)
        out.send(("result",result))
    except Exception as exc:
        out.send(("error",str(exc),traceback.format_exc()))
    finally:
        out.close()


def process(task,pcm,mode,report,device):
    direct=analysis.analyze if task=="analysis" else transcribe.extract
    # CUDA transcription already uses an isolated interpreter. Keep the in-memory
    # path for short, generated previews without a file-backed PCM buffer.
    gpu=(device=="CUDA" or device=="Auto" and len(pcm)>=180*SR) and GPU.is_file()
    if (not isinstance(pcm,np.memmap) or not pcm.filename or pcm.offset or
            not pcm.flags.c_contiguous or pcm.dtype!=np.float32 or pcm.shape!=(len(pcm),2)
            or pcm.nbytes!=Path(pcm.filename).stat().st_size or
            (task=="notes" and mode=="poly" and gpu and os.getenv("HARMONIA_CPU")!="1")):
        return direct(pcm,mode,report,device)
    ctx=mp.get_context("spawn")
    receiver,sender=ctx.Pipe(duplex=False)
    gate=ctx.Event()
    gate.set()
    child=ctx.Process(target=_run,args=(sender,gate,str(pcm.filename),len(pcm),task,mode,device))
    stage=(0,"Phân tích" if task=="analysis" else "MIDI")
    try:
        child.start()
        sender.close()
        while True:
            if receiver.poll(.08):
                try:
                    msg=receiver.recv()
                except EOFError as exc:
                    raise RuntimeError("Analysis process exited") from exc
                if msg[0]=="result":
                    child.join(2)
                    return msg[1]
                if msg[0]=="error":
                    logging.error("Analysis worker %s",msg[2])
                    raise ValueError(msg[1])
                stage=msg[1:]
            if report(*stage,False):
                gate.clear()
                report(*stage)
                gate.set()
    finally:
        if child.pid is not None and child.is_alive():
            import psutil
            try:
                for proc in psutil.Process(child.pid).children(recursive=True):
                    try:
                        proc.kill()
                    except psutil.NoSuchProcess:
                        pass
            except psutil.NoSuchProcess:
                pass
            child.terminate()
            child.join()
        sender.close()
        receiver.close()
        child.close()


def analyze(pcm,mode,report,device):
    return process("analysis",pcm,mode,report,device)


def notes(pcm,mode,report,device):
    return process("notes",pcm,mode,report,device)
