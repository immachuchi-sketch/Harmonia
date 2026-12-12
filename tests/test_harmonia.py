from copy import deepcopy
import json,time
from xml.etree import ElementTree as ET
import pytest
import mido
import numpy as np
from harmonia import SR,analysis,theory,stems,export,audio,practice
from harmonia.database import Library
from harmonia.playback import stretch,Player
from harmonia.service import Cancelled,Studio

def nop(*_): pass

@pytest.fixture(scope="module")
def fixture(tmp_path_factory):
    folder=tmp_path_factory.mktemp("wave")
    path=folder/"Bài A & B.wav"
    practice.render(path,[[36,52,55,60],[31,50,55,59],[33,52,57,60],[29,53,57,60]]*2)
    pcm=audio.decode(path,folder/"mix.raw",nop)
    d=analysis.analyze(pcm,"Balanced",nop)
    d["title"]=path.stem
    return path,pcm,d

@pytest.mark.parametrize("name",["C","Dbmaj7","Em9","F#dim","Abaug","D7sus4","Bb/C","N","G13","Am11"])
def test_theory(name):
    assert theory.move(theory.move(name,7),-7)==theory.move(name,0)
    if name!="N":
        root,quality,bass=theory.split(name)
        assert theory.voice(name)[0]%12==bass
        assert all(12<=k<=115 for k in theory.voice(name))

def test_function_and_guitar():
    assert theory.function("Am","C","Major")[:2]==("vi","Thay thế chủ âm")
    assert theory.function("G7","C","Major")[0]=="V7"
    frets=theory.frets("G/B")
    pitches=[s+f for s,f in zip((40,45,50,55,59,64),frets) if f>=0]
    assert min(pitches)%12==11 and {p%12 for p in pitches}=={7,11,2}
    with pytest.raises(ValueError):theory.split("Hminor")

def test_recognition(fixture):
    _,x,d=fixture
    assert d["engine"].startswith("Basic Pitch")
    assert [c["name"] for c in d["chords"]]==["C","G","Am","F"]*2
    assert d["progression"]==["C","G","Am","F"]
    assert abs(d["bpm"]-120)<1 and d["meter"]=="4/4"
    assert max(abs(c["start"]-i*2) for i,c in enumerate(d["chords"]))<=.1
    assert d["bass"] and d["melody"] and len(d["peaks"])>1000
    assert d["chords"][-1]["end"]==len(x)/SR
    assert d["offset"]<.1

def test_silence():
    d=analysis.analyze(np.zeros((SR,2),dtype="f"),"Fast",nop)
    assert [c["name"] for c in d["chords"]]==["N"] and d["key"]=="?"
    assert not d["bass"] and not d["melody"] and not d["beatConfidence"]

@pytest.mark.parametrize("beats,meter",[(3,"3/4"),(4,"4/4"),(5,"5/4"),(6,"6/8"),(7,"7/8")])
def test_regular_accents(tmp_path,beats,meter):
    wav=tmp_path/"meter.wav"
    practice.render(wav,[[36,52,55,60],[31,50,55,59],[33,52,57,60],[29,53,57,60]]*2,116,beats,1)
    x=audio.decode(wav,tmp_path/"meter.raw",nop)
    d=analysis.analyze(x,"Fast",nop)
    assert d["meter"]==meter and d["offset"]<.1
    assert abs(analysis.bar_length(d)-beats*60/116)<.05

def test_edits(fixture):
    d=deepcopy(fixture[2])
    analysis.edit_chords(d,dict(op="quantize",unit="bar"))
    assert d["chords"][1]["start"]==2.
    analysis.edit_chords(d,dict(op="split",i=0,time=.72))
    analysis.edit_chords(d,dict(op="chord",i=1,name="G/B",notes=[47,55,62],start=.73))
    assert d["chords"][0]["end"]==.73
    moved=theory.transpose(d,2)
    assert moved["chords"][1]["name"]=="A/C#" and moved["chords"][1]["notes"]==[49,57,64]
    analysis.edit_chords(d,dict(op="merge",i=0))
    assert d["chords"][0]["end"]==2.
    with pytest.raises(ValueError):
        analysis.edit_chords(d,dict(op="split",i=0,time=8))

def test_db(tmp_path,fixture):
    path,_,d=fixture
    db=Library(tmp_path)
    key=audio.digest(path,nop)
    db.put(key,path,d,.4)
    db.put(key,path,theory.transpose(d,2))
    assert db.get(key,"Balanced",True)["key"]==d["key"]
    assert db.get(key,"Balanced")["key"]==theory.move(d["key"],2)
    assert db.get(key,"Fast") is None
    assert len(db.songs())==len(db.history())==1
    db.remove(key)
    assert not db.songs() and path.is_file()

def test_midi_timing(tmp_path,fixture):
    d=fixture[2]
    path=tmp_path/"export.mid"
    export.write(path,d,"MIDI",["chords","bass","melody"])
    mid=mido.MidiFile(path)
    assert [t.name for t in mid.tracks]==["Tempo","Chords","Bass","Melody"]
    assert mid.ticks_per_beat==960
    assert mid.tracks[0][1].tempo==500000
    for k,track in zip(export.TRACKS,mid.tracks[1:]):
        pos=0
        expected=[]
        actual=[]
        for c in d[k]:
            for note in c["notes"] if k=="chords" else [c["note"]]:
                expected.extend([(round(c["start"]*1920),"note_on",note),(round(c["end"]*1920),"note_off",note)])
        for msg in track:
            pos+=msg.time
            if msg.type in ("note_on","note_off"):
                actual.append((pos,msg.type,msg.note))
        assert sorted(expected)==sorted(actual)
    export.write(path,d,"MIDI",["melody"])
    assert len(mido.MidiFile(path).tracks)==2

@pytest.mark.parametrize("kind",list(export.EXT))
def test_formats(tmp_path,fixture,kind):
    d=fixture[2]
    path=tmp_path/("Song"+export.EXT[kind])
    export.write(path,d,kind,["chords","bass"])
    assert path.stat().st_size>90
    if kind=="MusicXML":
        root=ET.parse(path)
        assert len(root.findall("part"))==2
        for m in root.findall(".//measure"):
            assert sum(int(n.findtext("duration")) for n in m.findall("note") if n.find("chord") is None)==3840
    elif kind=="JSON":
        assert "melody" not in json.loads(path.read_text(encoding="utf8"))
    elif kind=="Chord Sheet":
        assert "&amp;" in path.read_text(encoding="utf8")

def test_stems(tmp_path,fixture):
    x=fixture[1][:SR*2]
    tracks=stems.separate(x,tmp_path,fixture[2]["melody"],nop)
    assert len(tracks)==4
    assert np.max(abs(sum(tracks)-x))<1e-4

@pytest.mark.parametrize("speed,pitch",[(.75,0),(1,5),(1.25,-3)])
def test_independent_controls(speed,pitch):
    x=np.sin(2*np.pi*440*np.arange(SR*2)/SR).astype("f")
    y=stretch(np.column_stack([x,x]),speed,pitch)
    assert abs(len(y)*speed-len(x))<2
    peak=np.argmax(abs(np.fft.rfft(y[:,0])))*SR/len(y)
    assert abs(peak-440*2**(pitch/12))<4

def test_control_loop(fixture):
    p=Player()
    try:
        p.load(fixture[1])
        p.control({"seek":3.,"loop":[2.,2.5]})
        assert p.pos==2.
        with pytest.raises(ValueError):
            p.control({"loop":[4,3]})
    finally:
        p.close()

def test_cancel(tmp_path,monkeypatch):
    import harmonia.service as svc
    monkeypatch.setattr(svc,"HOME",tmp_path)
    s=Studio()
    try:
        s.abort.set()
        with pytest.raises(Cancelled):
            s.report(10,"test")
    finally:
        s.close()
