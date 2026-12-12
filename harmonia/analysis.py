from collections import Counter
import logging
import numpy as np
from . import FPS,SR
from . import audio,dsp,inference,recognition as rec
from .theory import voice,move

MODES=("Fast","Balanced","High Accuracy")

def bar_length(d):
    num,den=map(int,d["meter"].split("/"))
    return 60/d["bpm"]*num*4/den

def progression(chords):
    seq=[]
    for c in chords:
        name=c["name"]
        if name!="N" and (not seq or name!=seq[-1]):
            seq.append(name)
    best,quality=seq[:4],0
    for size in (4,3,2,6,8):
        windows=Counter(tuple(seq[i:i+size]) for i in range(len(seq)-size+1))
        if windows:
            phrase,count=windows.most_common(1)[0]
            score=(count-1)*size*(1.3 if size==4 else 1)
            if score>quality:
                quality,best=score,list(phrase)
    return best,round(min(1.,quality/max(1,len(seq))),3)

def sections(d,x,b,energy,flux):
    """Estimate form using 4-bar repetition, relative dynamics and local key."""
    length=bar_length(d)*4
    edges=[0.]+list(np.arange(d["offset"]+length,d["duration"]-.5,length))+[d["duration"]]
    if len(edges)>2 and edges[-1]-edges[-2]<.38*length:
        edges.pop(-2)
    profiles=[]
    blocks=[]
    for a,z in zip(edges,edges[1:]):
        i,j=round(a*FPS),max(round(a*FPS)+1,round(z*FPS))
        part=x[i:j]
        k=rec.key_of(part,b[i:j])
        profile=np.array([y.mean(0) for y in np.array_split(part,min(8,len(part)))])
        profiles.append(np.resize(profile,(8,12)).ravel())
        blocks.append(dict(start=float(round(a,3)),end=float(round(z,3)),**k,
                     power=float(energy[i:j].mean()),attacks=float(flux[5*i:5*j].mean())))
    mat=np.array(profiles)
    mat/=np.maximum(np.linalg.norm(mat,axis=1,keepdims=True),1e-8)
    repeated=np.zeros(len(blocks))
    for j in range(len(blocks)):
        matches=mat@mat[j]
        matches[max(0,j-1):j+2]=0
        repeated[j]=matches.max()
    power=np.array([s["power"] for s in blocks])
    power/=max(power.max(),.0001)
    attacks=np.array([s["attacks"] for s in blocks])
    attacks/=max(attacks.max(),.0001)
    result=[]
    for i,item in enumerate(blocks):
        p,r=power[i],repeated[i]
        if len(blocks)==1:
            role="Đoạn chính"
        elif i==0 and (p<.82 or r<.72):
            role="Intro"
        elif i==len(blocks)-1 and (p<.8 or r<.72):
            role="Outro"
        elif i>0 and p>power[i-1]*1.55 and attacks[i]>.78:
            role="Drop"
        elif p>.78 and r>.77:
            role="Chorus"
        elif i>len(blocks)*.52 and r<.65 and i<len(blocks)-1:
            role="Bridge"
        else:
            role="Verse"
        item.update(label=role,confidence=round(float(.25+.42*r) if len(blocks)>1 else .15,3))
        if item["keyConfidence"]<.4:
            item.update(key=d["key"],scale=d["scale"])
        if result and all(item[f]==result[-1][f] for f in ("label","key","scale")):
            result[-1]["end"]=item["end"]
        else:
            result.append(item)
    return result

def analyze(pcm,mode,report,device="Auto"):
    if mode not in MODES:
        raise ValueError("Chế độ phân tích không hợp lệ.")
    duration=len(pcm)/SR
    spec,energy,flux,sub=dsp.spectral(pcm,report)
    rhythm=dsp.pulse(flux,sub,duration)
    net,engine=None,"DSP · CPU"
    if mode!="Fast":
        def progress(p,stage,wait=True):
            return report(40+round(p*.34),stage,wait)
        try:
            net,engine=inference.frames(pcm,progress,mode=="High Accuracy",device)
        except Exception:
            logging.exception("Inference failed")
            engine="DSP · AI lỗi, đã chuyển sang CPU"
    report(75,"Ước lượng giọng và nhịp")
    x,b,silent,sal=rec.features(spec,net,energy)
    key=rec.key_of(x,b)
    chords=rec.decode(x,b,silent,rhythm,key,duration,report)
    # Harmonic rhythm helps place bar one when offbeat hi-hats dominate.
    period=60/rhythm["bpm"]
    count=int(rhythm["meter"][0])
    phase=rhythm["offset"]%period
    if min(phase,period-phase)<.02:
        phase=0.
    starts=np.array([c["start"] for c in chords if c["name"]!="N"])
    # Require both persistent bass accents and regularly recurring harmonic
    # changes before departing from simple triple or quadruple meter.
    if len(starts)>=6:
        from scipy.ndimage import maximum_filter1d
        pulse_times=np.arange(phase,duration-.02,period)
        low=np.interp(pulse_times*100,np.arange(len(sub)),maximum_filter1d(sub,11))
        intervals=np.diff(starts)/period
        for candidate in (5,6,7):
            agreement=np.mean(abs(intervals-candidate)<.32)
            if agreement<.64 or len(low)<candidate*5:
                continue
            acc=np.array([low[i::candidate].mean() for i in range(candidate)])
            if acc.max()>np.median(acc)*1.3 and acc.max()>.001:
                count=candidate
                den=4 if count==5 else 8
                rhythm["meter"]=str(count)+"/"+str(den)
                rhythm["meterConfidence"]=round(float(agreement*.72),3)
                rhythm["bpm"]=round(rhythm["bpm"]*4/den,2)
                break
    offsets=np.arange(count)*period+phase
    if len(starts)>=3:
        distance=abs((starts[:,None]-offsets+period*count/2)%(period*count)-period*count/2)
        hits=(distance<min(.15,period*.35)).sum(axis=0)
        if hits.max()>=len(starts)*.48:
            rhythm["offset"]=round(float(offsets[hits.argmax()]),3)
    report(91,"Cấu trúc và đường giai điệu")
    d=dict(mode=mode,duration=duration,engine=engine,chords=chords,**rhythm,**key)
    d["sections"]=sections(d,x,b,energy,flux)
    d["progression"],d["progressionConfidence"]=progression(chords)
    sal[silent]=0
    d["bass"]=rec.line(sal,True,duration) if mode!="Fast" else []
    d["melody"]=rec.line(sal,False,duration) if mode!="Fast" else []
    report(96,"Tạo dạng sóng")
    d["peaks"]=audio.peaks(pcm)
    return d

def edit_chords(d,action):
    cs=d["chords"]
    op=action["op"]
    if op=="meta":
        bpm=float(action["bpm"])
        meter=action["meter"]
        key=action["key"]
        scale=action["scale"]
        offset=float(action["offset"])
        if not (25<=bpm<=300 and meter in ("2/4","3/4","4/4","5/4","6/8","7/8","12/8")
            and key in rec.PITCH and scale in ("Major","Minor") and 0<=offset<d["duration"]):
            raise ValueError("Kiểm tra lại giọng, tempo, nhịp và mốc đầu ô.")
        d.update(bpm=bpm,meter=meter,key=key,scale=scale,offset=offset,beats=[],edited=True)
        for k in ("keyConfidence","meterConfidence","beatConfidence"):
            d[k]=None
    elif op=="quantize":
        step=bar_length(d) if action["unit"]=="bar" else 60/d["bpm"]*4/int(d["meter"].split("/")[1])
        grid=np.arange(d["offset"]%step,d["duration"],step)
        if action["unit"]=="beat" and d["beats"]:
            grid=np.array(d["beats"])
        if len(grid):
            for left,right in zip(cs,cs[1:]):
                t=round(float(grid[np.argmin(abs(grid-right["start"]))]),4)
                if left["start"]+.049<t<right["end"]-.049:
                    left["end"]=right["start"]=t
    elif op=="section":
        s=d["sections"][int(action["i"])]
        if action["label"] not in ("Intro","Verse","Chorus","Bridge","Drop","Outro","Đoạn chính"):
            raise ValueError("Tên đoạn không hợp lệ.")
        if action["key"] not in rec.PITCH or action["scale"] not in ("Major","Minor"):
            raise ValueError("Giọng không hợp lệ.")
        s.update(label=action["label"],key=action["key"],scale=action["scale"],confidence=None,keyConfidence=None)
    else:
        i=int(action["i"])
        c=cs[i]
        if op=="split":
            t=round(float(action["time"]),3)
            if not c["start"]+.049<t<c["end"]-.049:
                raise ValueError("Đặt con trỏ bên trong hợp âm, cách hai đầu ít nhất 50 ms.")
            cs.insert(i+1,{**c,"start":t})
            c["end"]=t
        elif op=="merge" and i+1<len(cs):
            c["end"]=cs.pop(i+1)["end"]
            c["confidence"]=None
        elif op=="chord":
            label=move(action["name"].strip(),0)
            notes=sorted(set(map(int,action["notes"]))) if action.get("notes") else voice(label)
            if label=="N":
                notes=[]
            if any(n<12 or n>115 for n in notes) or len(notes)>14:
                raise ValueError("Dùng tối đa 14 nốt MIDI từ 12 đến 115.")
            t=round(float(action.get("start",c["start"])),3)
            if i and (t<cs[i-1]["start"]+.049 or t>=c["end"]-.049):
                raise ValueError("Mốc chuyển phải nằm giữa hai hợp âm.")
            if i:
                cs[i-1]["end"]=c["start"]=t
            c.update(name=label,notes=notes,confidence=None)
        else:
            raise ValueError("Thao tác không hợp lệ.")
    d["progression"],d["progressionConfidence"]=progression(cs)
