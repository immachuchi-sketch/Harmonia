"""Generate native drag payloads, UVR audio files and FL Studio project packs."""
from pathlib import Path
import re
import shutil
import uuid
from . import clip, theory, media_io, midi_tools, separation, spectrum, transcribe, catalog

KIT=set(catalog.KIT)|{"drums","percussion"}
def safe(title):
    name=re.sub(r'[<>:"/\\|?*\x00-\x1f]',"_",title).strip(" .")[:90] or "Track"
    return "_"+name if re.match(r"^(con|prn|aux|nul|com\d|lpt\d)(\.|$)",name,re.I) else name

def main_data(s):
    return s.separated[-1][0] if s.bus>=0 else s.data

def notes(s,i,clean,update):
    if s.bus==i and clean==(i in s.enabled):
        return s.parts
    pair=(s.separated if clean==(i in s.enabled) else s.alt).get(i)
    if pair:
        return pair[1]
    memo=s.cache.notes(i,clean) if s.cache else None
    if memo:
        return memo["parts"]
    key=s.stem_keys[i]
    x=s.cleaned[i] if clean else s.raw_tracks[i]
    if key in KIT:
        hits=spectrum.percussion(x,lambda p,*args:update(p/100))
        if key in catalog.KIT:
            pitch={"kick":36,"snare":38,"hh":42,"ride":51,"crash":49,"toms":45}[key]
            for n in hits:
                n["note"]=pitch
        parts={"drums":dict(notes=hits,engine="DSP · GM")}
    else:
        events,engine=transcribe.extract(x,"poly",lambda p,*args:update(p/100),s.device)
        parts={"poly":dict(notes=events,engine=engine)}
    if s.cache:
        s.cache.notes(i,clean,{"parts":parts})
    return parts

def part_groups(s,i,clean,update):
    parts=notes(s,i,clean,update)
    k="drums" if parts.get("drums",{}).get("notes") else "poly"
    data,parts=midi_tools.prepare(main_data(s),parts,s.midi_options)
    name=separation.NAMES.get(s.stem_keys[i],s.stem_keys[i])
    if not parts.get(k,{}).get("notes"):
        return [(name+(" - Percussion" if k=="drums" else ""),[])]
    return [(name+" - "+label,x) for label,x in clip.select(data,parts,k,[],s.delta)]

def arrangement(s,only=False):
    data,_=midi_tools.prepare(main_data(s),{},s.midi_options)
    return clip.select(data,{},"arrangement",["chords"] if only else ["chords","bass","melody"],s.delta)

def folder(base,title):
    name=safe(title)
    path=Path(base)/name
    count=1
    while path.exists():
        count+=1
        path=Path(base)/(name+" ("+str(count)+")")
    return path

def transfer_format(s):
    # Preserve UVR float headroom for drag-and-drop and FL Pack as well.
    return "float" if s.uvr_studio and s.out_format=="float" else "wav24"

def export_all(s,base,pack):
    d=theory.transpose(main_data(s),s.delta)
    suffix=f" - {d['bpm']:.3f}BPM - {d['key']} {d['scale']}" if pack else " - UVR"
    target=folder(base,d["title"][:58]+suffix)
    tmp=target.parent/(".harmonia-"+uuid.uuid4().hex)
    tmp.mkdir()
    try:
        if pack:
            clip.write(tmp/"Full Mix.mid",d,arrangement(s))
            clip.write(tmp/"Chords.mid",d,arrangement(s,True))
            offset=d.get("offset",0) if d.get("align_bar1") else 0
            lines=[f"{max(0,c['start']-offset):.3f}\t{c['end']-offset:.3f}\t{c['name']}"
                   for c in d["chords"] if c["end"]>offset]
            (tmp/"Chords.txt").write_text("\n".join(lines)+"\n",encoding="utf8")
        for i,key in enumerate(s.stem_keys):
            name=safe(separation.NAMES.get(key,key))
            def step(f):
                return s.report(int(98*(i+f)/len(s.stem_keys)),("FL Pack" if pack else "UVR")+" · "+name)
            step(0)
            clean=i in (s.cleaned if pack else s.enabled)
            fmt=transfer_format(s) if pack else s.out_format
            media_io.write(tmp/(name+(".flac" if fmt=="flac" else ".wav")),
                           s.cleaned[i] if clean else s.raw_tracks[i],fmt,lambda f:step(f*.15),grid=d)
            if pack:
                groups=part_groups(s,i,clean,lambda f:step(.15+.84*f))
                clip.write(tmp/(name+".mid"),d,groups)
        s.report(99,"FL Pack" if pack else "UVR")
        tmp.rename(target)
        return str(target)
    finally:
        if tmp.exists():
            shutil.rmtree(tmp,ignore_errors=True)

def prepare_drag(s,req,dest):
    kind=req["kind"]
    i=int(req.get("index",-1))
    name=safe(main_data(s)["title"])[:52]
    if kind in ("wav","stem"):
        if not 0<=i<len(s.stem_keys):
            raise ValueError("Stem")
        name+=" - "+safe(separation.NAMES.get(s.stem_keys[i],s.stem_keys[i]))
        if i in s.enabled:
            name+=" - Clean"
    else:
        name+=" - "+{"chords":"Chords","full":"Full Mix","roll":"Piano roll"}[kind]
    if kind=="wav":
        media_io.write(dest,s.pcm_for(i),transfer_format(s),grid=main_data(s))
    else:
        if kind=="stem":
            groups=part_groups(s,i,i in s.enabled,lambda f:s.report(round(f*99),"MIDI"))
        elif kind=="roll":
            groups=s.selection(req)
        else:
            groups=arrangement(s,kind=="chords")
        if not any(notes for _,notes in groups):
            raise ValueError(clip.NO_NOTES)
        clip.write(dest,main_data(s),groups)
    final=dest.with_name(name+dest.suffix)
    dest.replace(final)
    return final
