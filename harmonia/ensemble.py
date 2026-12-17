"""Local UVR single-model, complementary pairs and multi-stage recipes."""
import numpy as np
from . import SR, catalog, cleanup
from .separation import combine, raw, has_signal, cascade

PAIRS={"vocals":"instrumental","drums":"other","bass":"other","guitar":"other",
       "piano":"other","lead":"backing"}
ALGORITHMS={"avg":("avg","avg"),"min":("min","max"),"max":("max","min")}

def blend(folder,name,signals,method,fft,div,progress):
    """Select complex bins by magnitude with their own phase, using overlapping context."""
    from scipy import signal
    if fft not in (2048,4096) or div not in (2,4) or method not in ("avg","min","max"):
        raise ValueError("FFT / hop")
    y=raw(folder,name,signals[0].shape)
    hop=fft//div
    block=hop*max(1,SR*2//hop)
    for i in range(0,len(y),block):
        progress(i/len(y))
        end=min(i+block,len(y))
        if method=="avg":
            y[i:end]=sum(x[i:end] for x in signals)/len(signals)
            continue
        a,b=max(0,i-fft),min(len(y),end+fft)
        chosen=None
        for x in signals:
            z=signal.stft(x[a:b].T,nperseg=fft,noverlap=fft-hop)[2]
            if chosen is None:
                chosen=z
            else:
                replace=(np.abs(z)<np.abs(chosen)) if method=="min" else (np.abs(z)>np.abs(chosen))
                np.copyto(chosen,z,where=replace)
        result=signal.istft(chosen,nperseg=fft,noverlap=fft-hop)[1].T
        y[i:end]=result[i-a:end-a]
    y.flush()
    return y

def separate(engine,key,source,start,end):
    parts=engine.single(key,source,start,end)
    if key=="kara":
        return {"lead":parts["vocals"],"backing":parts["instrumental"]}
    if key=="bleed":
        return {"clean":parts["instrumental"],"bleed":parts["bleed"]}
    return parts

def ensemble(engine,source,models,pair,options,lo=0,hi=98):
    other=PAIRS[pair]
    methods=ALGORITHMS[options.get("algorithm","avg")]
    fft=int(options.get("fft",4096))
    div=int(options.get("div",4))
    models=list(dict.fromkeys(models))
    if len(models)<2 or any(pair not in engine.library.specs[k][2] for k in models):
        raise ValueError("Cần ít nhất hai model tương thích.")
    values=[[],[]]
    at=lambda part:lo+round((hi-lo)*part)
    for j,key in enumerate(models):
        result=separate(engine,key,source,at(.88*j/len(models)),at(.88*(j+1)/len(models)))
        primary=result[pair]
        secondary=result.get(other) if pair in ("vocals","lead") else None
        if secondary is None:
            secondary=combine(engine.folder,"remaining-"+str(j),[(1,source),(-1,primary)])
        values[0].append(primary)
        values[1].append(secondary)
    return {key:blend(engine.folder,"blend-"+key,values[i],methods[i],fft,div,
                       lambda f:engine.report(at(.88+.06*(i+f)),"Ensemble · "+key))
            for i,key in enumerate((pair,other))}

def studio(engine,pcm,options):
    preset=options.get("preset","")
    if preset=="dry":
        result=cleanup.clean({"clean":pcm},["dry","denoise"],engine)
    elif preset in ("drums","kit"):
        bed=engine.single("kim2",pcm,0,24)["instrumental"]
        drums=ensemble(engine,bed,["xl","ft"],"drums",{**options,"algorithm":"avg"},24,79 if preset=="kit" else 98)
        result=engine.single("drumsep",drums["drums"],79,98) if preset=="kit" else {"drums":drums["drums"]}
    elif options["view"]=="single":
        result=separate(engine,options["model"],pcm,0,98)
    else:
        result=ensemble(engine,pcm,options["models"],options["pair"],options)
    selected=options.get("outputs") or list(result)
    tracks={k:result[k] for k in selected if k in result}
    if not tracks:
        raise ValueError("Không có kênh đầu ra phù hợp.")
    return tracks

def split(engine,pcm,opt):
    """Never feed the original mix to the instrument stage."""
    mode=opt["mode"]
    model=opt["engine"]
    vocal=model if model in ("bs","mel","mdx","onnx") else opt.get("vocal","bs")
    inst=opt.get("instrumental","kim2")
    instruments=model if model in ("xl","ft","scnet","ht") else "ht"
    first=engine.single(vocal,pcm,0,16)
    bed=engine.single(inst,pcm,16,32)["instrumental"] if inst!=vocal else first["instrumental"]
    lead=bool(opt.get("lead",mode=="extended"))
    kit=bool(opt.get("kit"))
    parent=engine.report
    class InstrumentStage:
        folder=engine.folder
        skipped=engine.skipped
        def report(self,p,*args):
            return parent(round(32+(.51 if kit else .66)*p),*args)
        def single(self,key,x,a,b):
            scale=.51 if kit else .66
            return engine.single(key,x,round(32+scale*a),round(32+scale*b))
    result=cascade(bed,mode,instruments,InstrumentStage(),prepared=first["vocals"],lead=lead,kit=kit)
    if kit and "drums" in result:
        drums=engine.single("drumsep",result["drums"],83,98)
        expanded={}
        for key,x in result.items():
            if key=="drums":
                expanded.update({k:drums[k] for k in catalog.KIT if k in drums})
            else:
                expanded[key]=x
        if any(k in expanded for k in catalog.KIT):
            result=expanded
    return result
