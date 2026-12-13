"""Desktop UI resources, local interface preferences and waveform detail."""
from pathlib import Path
import json
import os
import tempfile
import numpy as np
from . import SR,ROOT,HOME

def page():
    ui=ROOT/"ui"
    def read(name):
        return (ui/name).read_text(encoding="utf8")
    scripts=["app.js","visual.js","arrange.js","panels.js","midi.js","optics.js","controls.js","actions.js"]
    styles=["app.css","optics.css","controls.css","studio.css"]
    return read("index.html").replace("/*STYLE*/","\n".join(read(f) for f in styles)).replace(
        "/*APP*/","\n".join(read(f) for f in scripts))

def preferences(update=None):
    path=HOME/"interface.json"
    try:
        data=json.loads(path.read_text(encoding="utf8"))
        if not isinstance(data,dict):
            data={}
    except (ValueError,OSError):
        data={}
    values={"language":"vi","glass":"clear","last":"","rail":True,"first":True}
    for source in (data,update):
        if not isinstance(source,dict):
            continue
        for k,value in source.items():
            if ((k=="language" and value in ("vi","en"))
                or (k=="waveform" and value in ("off","color","multiband"))
                or (k=="glass" and value in ("clear","smoked"))
                or (k in ("first","rail") and isinstance(value,bool))
                or (k=="last" and isinstance(value,str) and len(value)<=64)):
                values[k]=value
    if isinstance(update,dict):
        with tempfile.NamedTemporaryFile(mode="w",dir=HOME,encoding="utf8",delete=False) as f:
            json.dump(values,f)
        os.replace(f.name,path)
    return values

def waveform(pcm,start,stop,bins):
    """Bound working memory even when fitting a long file to the window."""
    if pcm is None:
        return []
    a=max(0,min(len(pcm),round(float(start)*SR)))
    b=max(a,min(len(pcm),round(float(stop)*SR)))
    if b<=a:
        return []
    count=min(max(32,int(bins)),4800,b-a)
    edges=np.linspace(a,b,count+1,dtype=np.int64)
    batch=max(1,min(256,int(750000*count/(b-a))))
    out=np.empty((count,3),np.float32)
    for i in range(0,count,batch):
        j=min(count,i+batch)
        data=pcm[edges[i]:edges[j]].reshape(-1)
        offsets=(edges[i:j]-edges[i])*2
        out[i:j,0]=np.maximum.reduceat(data,offsets)
        out[i:j,1]=np.minimum.reduceat(data,offsets)
        out[i:j,2]=np.sqrt(np.add.reduceat(data*data,offsets)/(np.diff(edges[i:j+1])*2))
    return np.rint(np.clip(out,-1,1)*30000).astype(np.int16).tolist()
