"""Generate real codec fixtures using PyAV (test environment only)."""
from pathlib import Path
import sys
import av
import numpy as np
from harmonia.audio import blocks

def run(dest):
    for ext,codec in zip(["m4a","ogg","mp3","flac","wav"],["aac","libvorbis","libmp3lame","flac","pcm_s16le"]):
        fn=Path(dest)/("Âm thử."+ext)
        with av.open(str(fn),"w",format="mp4" if ext=="m4a" else ext) as o:
            s=o.add_stream(codec,rate=48000)
            s.layout="stereo"
            for i in range(100):
                x=np.sin(2*np.pi*440*(np.arange(960)+i*960)/48000)*0.35
                f=av.AudioFrame.from_ndarray(np.array([x,x],dtype="f"),format="fltp",layout="stereo")
                f.sample_rate=48000
                for p in s.encode(f):
                    o.mux(p)
            for p in s.encode():
                o.mux(p)
        x=np.concatenate(list(blocks(fn)))
        peak=np.argmax(np.abs(np.fft.rfft(x[:,0])))*44100/len(x)
        print(ext,x.shape,peak)
        assert x.shape[1]==2 and abs(peak-440)<1 and abs(len(x)/44100-2)<.12

if __name__=="__main__":
    run(sys.argv[1])
