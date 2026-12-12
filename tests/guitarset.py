"""First 30 GuitarSet comp performances in archive order. Verify the CRC of each local member."""
import json,sys,tempfile,zlib,struct,zipfile
from pathlib import Path
from collections import Counter
import numpy as np
from harmonia.audio import decode
from harmonia.analysis import analyze
from harmonia.theory import pc,split,FORMS

def members(archive):
    with archive.open("rb") as f:
        while True:
            raw=f.read(30)
            if len(raw)!=30 or raw[:4]!=b"PK\x03\x04":
                return
            _,_,flags,method,_,_,crc,size,orig,ln,extra=struct.unpack("<I5H3I2H",raw)
            if flags&8:
                raise RuntimeError("Use original GuitarSet archive")
            name=f.read(ln).decode()
            f.read(extra)
            data=f.read(size)
            if len(data)!=size:
                return
            if "_comp_mic.wav" not in name or "/" in name:
                continue
            data=zlib.decompress(data,-15) if method==8 else data
            if len(data)!=orig or zlib.crc32(data)!=crc:
                raise ValueError("Audio CRC error")
            yield name,data

def reference(label):
    if ":" not in label:
        return None,None
    r,q=label.split(":",1)
    minor=q.startswith(("min","dim","hdim"))
    return pc(r),minor

def bench(folder,offset=0):
    with zipfile.ZipFile(folder/"annotation.zip") as ann, tempfile.TemporaryDirectory() as tmp:
        total=root=quality=0.
        matched=boundaries=preds=0
        count=0
        err=[]
        for index,(name,data) in enumerate(members(folder/"audio_mono-mic.zip")):
            if index<offset:
                continue
            file=Path(tmp)/name
            file.write_bytes(data)
            j=json.loads(ann.read(name.replace("_mic.wav",".jams")))
            labels=next(a["data"] for a in j["annotations"] if a["namespace"]=="chord")
            pcm=decode(file,file.with_suffix(".raw"),lambda *a:None)
            d=analyze(pcm,"Balanced",lambda *a:None)
            dur=len(pcm)/44100
            predicted=d["chords"]
            good=used=0.
            prev=None
            times=[]
            for event in labels:
                r,minor=reference(event["value"])
                if r is None:
                    continue
                a=event["time"]
                b=min(dur,a+event["duration"])
                if b<=a:
                    continue
                if prev and prev!=(r,minor):
                    times.append(a)
                prev=(r,minor)
                total+=b-a
                used+=b-a
                for c in predicted:
                    overlap=min(c["end"],b)-max(c["start"],a)
                    if overlap<=0 or c["name"]=="N":
                        continue
                    pr,q,_=split(c["name"])
                    if pr==r:
                        root+=overlap
                        if (3 in FORMS[q])==minor:
                            good+=overlap
                            quality+=overlap
            changes=[]
            last=None
            for c in predicted:
                if c["name"]=="N":
                    continue
                pr,q,_=split(c["name"])
                current=pr,(3 in FORMS[q])
                if last and current!=last:
                    changes.append(c["start"])
                last=current
            boundaries+=len(times)
            preds+=len(changes)
            for t in times:
                if changes:
                    best=min(changes,key=lambda c:abs(t-c))
                    if abs(t-best)<=.25:
                        matched+=1
                        err.append(abs(t-best))
                        changes.remove(best)
            print(name,round(100*good/used,2),d["bpm"],d["engine"],flush=True)
            count+=1
            del pcm
            if count==30:
                break
        if count:
            print(count,"tracks",round(total,2),"s","root",round(100*root/total,2),"quality",round(100*quality/total,2),
                  "matched",matched,"of",boundaries,"predicted",preds,"ms",round(1000*np.mean(err),2) if err else "n/a")
if __name__=="__main__":
    bench(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 0)
