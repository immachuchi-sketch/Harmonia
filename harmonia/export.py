"""DAW and human-readable exports, all derived from a single edited timeline."""
from pathlib import Path
import csv,html,json
import xml.etree.ElementTree as ET
import mido
from . import theory
from .analysis import bar_length

PPQ=960
EXT={"MIDI":".mid","MusicXML":".musicxml","JSON":".json","CSV":".csv","TXT":".txt","Chord Sheet":".html"}
TRACKS={"chords":("Chords",0,0),"bass":("Bass",1,33),"melody":("Melody",2,73)}

def midi(path,d,tracks):
    mid=mido.MidiFile(type=1,ticks_per_beat=PPQ)
    tempo=mido.bpm2tempo(d["bpm"])
    num,den=map(int,d["meter"].split("/"))
    def ticks(t):
        return round(mido.second2tick(t,PPQ,tempo))
    meta=mid.add_track("Tempo")
    meta.append(mido.MetaMessage("set_tempo",tempo=tempo))
    meta.append(mido.MetaMessage("time_signature",numerator=num,denominator=den))
    last=0
    for s in d["sections"]:
        pos=ticks(s["start"])
        text=f'{s["label"]} | {s["key"]} {s["scale"]}'
        meta.append(mido.MetaMessage("marker",text=text.encode("ascii","replace").decode(),time=pos-last))
        last=pos
    for k in tracks:
        name,ch,program=TRACKS[k]
        track=mid.add_track(name)
        track.append(mido.Message("program_change",channel=ch,program=program))
        events=[]
        for c in d[k]:
            a=ticks(c["start"])
            z=max(a+1,ticks(c["end"]))
            for n in (c["notes"] if k=="chords" else [c["note"]]):
                events.extend([(a,1,n),(z,0,n)])
        last=0
        for pos,on,n in sorted(events):
            track.append(mido.Message("note_on" if on else "note_off",channel=ch,note=n,velocity=88 if on else 0,time=pos-last))
            last=pos
        track.append(mido.MetaMessage("end_of_track",time=max(0,ticks(d["duration"])-last)))
    mid.save(str(path))

def musicxml(path,d,tracks):
    doc=ET.Element("score-partwise",version="4.0")
    def tag(parent,what,content=None,**attrs):
        child=ET.SubElement(parent,what,**attrs)
        if content is not None:
            child.text=str(content)
        return child
    tag(doc,"movement-title",d["title"])
    parts=tag(doc,"part-list")
    for k in tracks:
        tag(tag(parts,"score-part",id="P"+k),"part-name",TRACKS[k][0])
    num,den=d["meter"].split("/")
    step=round(PPQ*int(num)*4/int(den))
    ticks=lambda t:round(t*d["bpm"]*PPQ/60)
    length=ticks(d["duration"])
    for k in tracks:
        part=tag(doc,"part",id="P"+k)
        idx=0
        seq=d[k]
        for m,start in enumerate(range(0,length,step)):
            bar=tag(part,"measure",number=str(m+1))
            if m==0:
                attrs=tag(bar,"attributes")
                tag(attrs,"divisions",PPQ)
                sig=tag(attrs,"time")
                tag(sig,"beats",num)
                tag(sig,"beat-type",den)
                clef=tag(attrs,"clef")
                tag(clef,"sign","F" if k=="bass" else "G")
                tag(clef,"line",4 if k=="bass" else 2)
                tag(bar,"sound",tempo=str(d["bpm"]))
            end=start+step
            t=start
            while t<end:
                while idx<len(seq) and ticks(seq[idx]["end"])<=t:
                    idx+=1
                c=seq[idx] if idx<len(seq) else None
                pitches=[]
                stop=end
                if c and ticks(c["start"])<=t:
                    stop=min(end,ticks(c["end"]))
                    pitches=c["notes"] if k=="chords" else [c["note"]]
                    if k=="chords" and pitches and t==ticks(c["start"]):
                        tag(tag(tag(bar,"direction"),"direction-type"),"words",c["name"])
                elif c:
                    stop=min(end,ticks(c["start"]))
                for j,p in enumerate(pitches or [None]):
                    note=tag(bar,"note")
                    if j:
                        tag(note,"chord")
                    if p is None:
                        tag(note,"rest")
                    else:
                        pitch=tag(note,"pitch")
                        name=theory.PITCH[p%12]
                        tag(pitch,"step",name[0])
                        if len(name)>1:
                            tag(pitch,"alter",1 if name[1]=="#" else -1)
                        tag(pitch,"octave",p//12-1)
                    tag(note,"duration",stop-t)
                    if p is not None:
                        ties=[]
                        if ticks(c["start"])<t:
                            ties.append("stop")
                        if ticks(c["end"])>stop:
                            ties.append("start")
                        for role in ties:
                            tag(note,"tie",type=role)
                        if ties:
                            notes=tag(note,"notations")
                            for role in ties:
                                tag(notes,"tied",type=role)
                t=stop
    ET.indent(doc)
    ET.ElementTree(doc).write(path,encoding="utf-8",xml_declaration=True)

def sheet(d):
    length=bar_length(d)
    bars=[]
    t=0
    j=0
    while t<d["duration"]-1e-6:
        end=d["offset"] if t==0 and d["offset"]>.02 else t+length
        while j+1<len(d["chords"]) and d["chords"][j]["end"]<=t+1e-5:
            j+=1
        i=j
        names=[]
        while i<len(d["chords"]) and d["chords"][i]["start"]<end-1e-5:
            c=d["chords"][i]
            if c["end"]-t>.06 or c["end"]>=d["duration"]:
                names.append(c["name"])
            i+=1
        section="".join(s["label"]+" · "+s["key"] for s in d["sections"] if t-.01<=s["start"]<end-.01)
        bars.append(f'<div><small>{len(bars)+1} &nbsp; {section}</small><b>{" &nbsp; ".join(names)}</b></div>')
        t=end
    return f"""<!doctype html><html lang="vi"><meta charset="utf-8"><title>{html.escape(d["title"])}</title>
    <style>body{{font:16px "Segoe UI",sans-serif;margin:6%}}main{{display:grid;grid-template-columns:repeat(4,1fr)}}
    div{{padding:12px;border-left:1px solid #888;border-top:1px solid #bbb;break-inside:avoid}}
    small{{display:block;color:#735196;height:24px}}b{{font-size:21px}}h1{{margin-bottom:6px}}</style>
    <h1>{html.escape(d["title"])}</h1><p>{d["key"]} {d["scale"]} · {d["meter"]} · {d["bpm"]:g} BPM</p>
    <main>{"".join(bars)}</main></html>"""

def write(path,d,kind,tracks):
    path=Path(path)
    tracks=[k for k in TRACKS if k in tracks and d[k]]
    if not tracks or (kind=="Chord Sheet" and "chords" not in tracks):
        raise ValueError("Chọn ít nhất một track có dữ liệu. Chord Sheet cần track hợp âm.")
    if kind=="MIDI":
        midi(path,d,tracks)
    elif kind=="MusicXML":
        musicxml(path,d,tracks)
    elif kind=="JSON":
        data={k:v for k,v in d.items() if k!="peaks" and (k not in TRACKS or k in tracks)}
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    elif kind=="Chord Sheet":
        path.write_text(sheet(d),encoding="utf8")
    elif kind in ("CSV","TXT"):
        with path.open("w",encoding="utf-8-sig",newline="") as f:
            w=csv.writer(f,delimiter="," if kind=="CSV" else "\t")
            if kind=="TXT":
                w.writerow([d["title"],d["key"],d["scale"],d["bpm"],d["meter"]])
            w.writerow(["track","start_s","end_s","name","midi","roman","function","confidence"])
            for k in tracks:
                for e in d[k]:
                    if k=="chords":
                        name=e["name"]
                        notes=" ".join(map(str,e["notes"]))
                        roman,role,_=theory.function(name,d["key"],d["scale"])
                    else:
                        notes=e["note"]
                        name=theory.PITCH[notes%12]+str(notes//12-1)
                        roman=role=""
                    w.writerow([k,round(e["start"],5),round(e["end"],5),name,notes,roman,role,e["confidence"]])
    else:
        raise ValueError("Định dạng chưa hỗ trợ.")
