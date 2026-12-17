"""Decode container audio on a worker and stream format conversions to a temporary output."""
from pathlib import Path
import uuid
import os
import numpy as np
from . import SR,core

VIDEO=(".mp4",".mkv",".webm")
FORMATS={"wav16":("WAV","PCM_16"),"wav24":("WAV","PCM_24"),"flac":("FLAC","PCM_24"),"float":("WAV","FLOAT")}

def extract(path):
    import av
    with av.open(str(path)) as movie:
        if not movie.streams.audio:
            raise ValueError("Video không có âm thanh.")
        converter=av.AudioResampler(format="fltp",layout="stereo",rate=SR)
        for frame in movie.decode(audio=0):
            for block in converter.resample(frame):
                yield block.to_ndarray().T
        for block in converter.resample(None):
            yield block.to_ndarray().T

def write(path,pcm,fmt="wav24",update=lambda f: None,grid=None):
    path=Path(path)
    temp=path.with_name("."+uuid.uuid4().hex+".part")
    kind,subtype=FORMATS[fmt]
    try:
        from .beatgrid import Grid,sample_frame
        cut=sample_frame(Grid(grid).offset) if grid and grid.get("align_bar1") else 0
        if core and kind=="WAV" and pcm.dtype==np.float32 and pcm.flags.c_contiguous:
            core.write_wav(temp,pcm,fmt,cut,update)
            os.replace(temp,path)
            return
        import soundfile as sf
        with sf.SoundFile(str(temp),"w",samplerate=SR,channels=2,format=kind,subtype=subtype) as out:
            for left in range(0,-cut,SR):
                out.write(np.zeros((min(SR,-cut-left),2),"f4"))
            for i in range(max(0,cut),len(pcm),SR*5):
                update(i/len(pcm))
                block=np.ascontiguousarray(pcm[i:i+SR*5],dtype="f4")
                if i==cut and i>0 and np.max(np.abs(pcm[max(0,i-16):i]))>1e-5:
                    block=block.copy()
                    size=min(len(block),round(.002*SR))
                    block[:size]*=np.linspace(0,1,size)[:,None]
                out.write(block)
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)
