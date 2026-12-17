"""Content-addressed, local project cache. Only completed outputs are published."""
import hashlib
import json
import logging
import os
import shutil
import uuid
from pathlib import Path
import numpy as np
from collections import OrderedDict
import threading,zlib
from . import HOME,SR,core

def read(path):
    try:
        raw=path.read_bytes()
        return json.loads(zlib.decompress(raw[4:]) if raw.startswith(b"HC03") else raw)
    except (ValueError,OSError,zlib.error):
        return None

def save(path,data):
    temp=path.with_suffix("."+uuid.uuid4().hex)
    try:
        raw=json.dumps(data,separators=(",",":"),ensure_ascii=False).encode("utf8")
        temp.write_bytes(raw if path.name=="session.json" else b"HC03"+zlib.compress(raw,2))
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)

def token(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True).encode()).hexdigest()

_trim_lock=threading.Lock()

def trim(home,limit,active=None):
    """LRU by project. Never remove library edits, calibration, saved stems or models."""
    with _trim_lock:
        base=Path(home)/"projects-v1"
        total=0
        candidates=[]
        if not base.is_dir():
            return
        for folder in base.iterdir():
            if len(folder.name)!=64 or not folder.is_dir() or folder.is_symlink() or folder.is_junction():
                continue
            try:
                stamp=folder.stat().st_mtime_ns
                for file in folder.iterdir():
                    if file.name!="mix.raw" and not (file.name.startswith("wave-") and file.suffix in (".json",".hw3")):
                        continue
                    if file.is_symlink() or not file.is_file():
                        continue
                    size=file.stat().st_size
                    total+=size
                    if folder!=active:
                        candidates.append((stamp,file,size))
            except OSError:
                continue
        for stamp,file,size in sorted(candidates):
            if total<=limit:
                break
            try:
                file.unlink()
                total-=size
            except OSError:
                continue
        return total

class Project:
    def __init__(self,key,home=HOME):
        if len(key)!=64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("SHA-256")
        self.path=Path(home)/"projects-v1"/key
        self.path.mkdir(parents=True,exist_ok=True)
        os.utime(self.path,None)
        self.manifest=self.path/"session.json"
        self.index={}
        self.layers=OrderedDict()
        self.layer_lock=threading.Lock()
        self.size=0
        self.enabled=set()

    def store_audio(self,x):
        src=Path(x.filename)
        name=uuid.uuid4().hex
        dest=self.path/(name+".raw")
        try:
            dest.hardlink_to(src)
        except OSError:
            shutil.copyfile(src,dest)
        return name

    def save_mix(self,x):
        path=self.path/"mix.raw"
        temp=self.path/("mix-"+uuid.uuid4().hex+".part")
        try:
            temp.hardlink_to(x.filename)
            os.replace(temp,path)
        except OSError:
            logging.warning("PCM cache unavailable")
        finally:
            temp.unlink(missing_ok=True)

    def mix(self,duration=None):
        path=self.path/"mix.raw"
        try:
            size=path.stat().st_size
            if not size or size%8 or (duration is not None and abs(size//8-round(duration*SR))>1):
                return None
            return np.memmap(path,mode="r",dtype="f4").reshape(-1,2)
        except (OSError,ValueError):
            return None

    def publish(self,tracks,name,skipped,fmt,studio=False):
        self.index=dict(name=name,skipped=list(skipped),fmt=fmt,studio=studio,clean={},enabled=[],
                        raw={k:self.store_audio(v) for k,v in tracks.items()})
        save(self.manifest,self.index)
        self.collect()

    def collect(self):
        live=set(self.index["raw"].values())|set(self.index["clean"].values())
        for file in self.path.glob("*.raw"):
            if file.stem!="mix" and file.stem not in live:
                try:
                    file.unlink()
                    file.with_suffix(".json").unlink(missing_ok=True)
                except OSError:
                    pass

    def restore(self,length):
        index=read(self.manifest)
        if not index:
            return
        try:
            if not isinstance(index,dict) or not all(isinstance(index.get(k),dict) for k in ("raw","clean")):
                return
            if not all(isinstance(index.get(k),str) for k in ("name","fmt")) or not isinstance(index.get("skipped"),list):
                return
            def audio(name):
                if not isinstance(name,str) or len(name)!=32 or not name.isalnum():
                    raise ValueError("cache")
                path=self.path/(name+".raw")
                if path.stat().st_size!=length*8:
                    raise ValueError("length")
                return np.memmap(path,mode="r",dtype="f4",shape=(length,2))
            raw={k:audio(v) for k,v in index["raw"].items()}
            clean={int(i):audio(v) for i,v in index["clean"].items()}
            if not raw or not all(i in range(len(raw)) for i in clean):
                return
            self.index=index
            return raw,clean,sorted(set(index.get("enabled",[])).intersection(clean))
        except (KeyError,ValueError,OSError,TypeError):
            return

    def update(self,clean,enabled):
        if not self.index:
            return
        self.index["clean"].update({str(k):self.store_audio(x) for k,x in clean.items()})
        self.index["enabled"]=sorted(enabled)
        save(self.manifest,self.index)
        if clean:
            self.collect()

    def source(self,i,edited):
        if i<0:
            return "mix"
        if not self.index:
            return None
        return self.index["clean"].get(str(i)) if edited else list(self.index["raw"].values())[i]

    def notes(self,i,edited,data=None):
        key=self.source(i,edited)
        if key and key!="mix":
            path=self.path/(key+".json")
            if data is not None:
                save(path,data)
            return read(path)

    def columns(self,key,pcm,start,end,bins,style):
        if not core or not key or pcm.dtype!=np.float32 or not pcm.flags.c_contiguous:
            from . import spectrum
            return self.wave(key,[start,end,bins,style],lambda:spectrum.columns(pcm,start,end,bins,style))
        a,b=max(0,round(start*SR)),min(len(pcm),round(end*SR))
        if a>=b:
            return []
        with self.layer_lock:
            item=self.layers.pop(key,None)
            if item is None:
                wave=core.Wave(len(pcm),self.path/("wave-"+key))
                cost=len(pcm)*.55
                self.size+=cost
                item=(wave,cost)
            self.layers[key]=item
            while self.size>64*2**20 and len(self.layers)>1:
                self.size-=self.layers.popitem(last=False)[1][1]
        return item[0].columns(pcm,a,b,max(32,int(bins)),style)

    def wave(self,key,params,build):
        if not key:
            return build()
        target=self.path/("wave-"+token([key,*params])+".json")
        result=read(target)
        if result is not None:
            return result
        values=build()
        try:
            save(target,values)
            files=list(self.path.glob("wave-*.json"))
            if len(files)>128:
                for old in sorted(files,key=lambda x:x.stat().st_mtime)[:16]:
                    old.unlink(missing_ok=True)
        except OSError:
            pass
        return values
