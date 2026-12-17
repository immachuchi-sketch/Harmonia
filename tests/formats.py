"""Generate real codec fixtures using PyAV."""
from pathlib import Path
import sys
from fractions import Fraction
import av
import numpy as np
from harmonia.audio import blocks

def run(dest):
    for ext,codec in zip(["m4a","ogg","mp3","flac","wav","mp4","mkv","webm"],["aac","libvorbis","libmp3lame","flac","pcm_s16le","aac","flac","libopus"]):
        fn=Path(dest)/("Âm thử."+ext)
        with av.open(str(fn),"w",format={"m4a":"mp4","mkv":"matroska"}.get(ext,ext)) as o:
            s=o.add_stream(codec,rate=48000)
            s.layout="stereo"
            for i in range(100):
                x=np.sin(2*np.pi*440*(np.arange(960)+i*960)/48000)*0.35
                f=av.AudioFrame.from_ndarray(np.array([x,x],dtype="f"),format="fltp",layout="stereo")
                f.sample_rate=48000
                f.pts=i*960
                f.time_base=Fraction(1,48000)
                for p in s.encode(f):
                    o.mux(p)
            for p in s.encode():
                o.mux(p)
        x=np.concatenate(list(blocks(fn)))
        peak=np.argmax(np.abs(np.fft.rfft(x[:,0])))*44100/len(x)
        if sys.stdout:
            print(ext,x.shape,peak)
        assert x.shape[1]==2 and abs(peak-440)<1 and abs(len(x)/44100-2)<.12

if __name__=="__main__":
    run(sys.argv[1])
