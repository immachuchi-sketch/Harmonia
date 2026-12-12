"""Reproducible chord-symbol accuracy and one-to-one boundary matching on rendered WAV."""
from pathlib import Path
import tempfile,sys,time
from harmonia.practice import render
from harmonia.audio import decode
from harmonia.analysis import analyze,MODES

# Independent explicit MIDI pitch lists, no reuse of the recognizer's templates.
TRIADS=[
    ("C",[36,52,55,60]),("G",[31,50,55,59]),("Am",[33,52,57,60]),("F",[29,53,57,60]),
    ("Dm",[38,53,57,62]),("Em",[40,55,59,64]),("A",[33,52,57,61]),("Bb",[34,53,58,62])]
COLOR=[
    ("Cmaj7",[36,52,55,59]),("Dm7",[38,53,57,60]),("G7",[31,50,53,59]),("C/E",[40,55,60,64]),
    ("Fsus2",[29,53,55,60]),("Gsus4",[31,50,55,60]),("Bdim",[35,50,53,59]),("Caug",[36,52,56,60]),
    ("Fadd9",[29,53,57,60,67]),("Am9",[33,52,55,60,71]),("G/B",[35,55,59,62]),("C",[36,52,55,60])]
HELD=[("Eb",[39,55,58,63]),("Cm",[36,51,55,60]),("Ab",[32,51,56,60]),("Bb7",[34,53,56,62]),
      ("Fm7",[41,56,60,63]),("Bb",[34,53,58,62]),("Gm",[31,50,55,58]),("Abmaj7",[32,51,55,60])]
def metrics(d,score,step):
    cs=d["chords"]
    hits=sum(max(0,min((i+1)*step,c["end"])-max(i*step,c["start"])) for i,(label,_) in enumerate(score)
             for c in cs if c["name"]==label)
    pred=[c["start"] for c in cs[1:]]
    total=len(pred)
    errors=[]
    for i in range(1,len(score)):
        if pred:
            t=min(pred,key=lambda v:abs(v-i*step))
            if abs(t-i*step)<=.25:
                errors.append(abs(t-i*step))
                pred.remove(t)
    return f"{100*hits/(len(score)*step):.2f}% | {len(errors)}/{len(score)-1} | {total} | "+(
        f"{1000*sum(errors)/len(errors):.1f} ms" if errors else "—")

def benchmark(folder):
    for name,score,bpm,beats,color in [("Triads",TRIADS,120,4,0),("Color",COLOR,96,4,1),("Quick",HELD,138,2,1)]:
        path=folder/(name+".wav")
        render(path,[x[1] for x in score],bpm,beats,color)
        pcm=decode(path,folder/(name+".pcm"),lambda *a:None)
        for mode in MODES:
            t=time.perf_counter()
            d=analyze(pcm,mode,lambda *a:None)
            print(name,mode,d["engine"],round(time.perf_counter()-t,2),d["bpm"],d["meter"],d["key"],d["scale"],
                  "|",metrics(d,score,60/bpm*beats),"|", " ".join(c["name"] for c in d["chords"]),flush=True)
        del pcm
if __name__=="__main__":
    if len(sys.argv)>1:
        benchmark(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            benchmark(Path(tmp))
