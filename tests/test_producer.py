"""Offline contracts for the production workflows. No GPU, device or network required."""
from types import SimpleNamespace
from copy import deepcopy
import time
import wave
import mido
import numpy as np
import pytest
import soundfile as sf
from harmonia import SR, catalog, clip, ensemble, media_io, midi_tools, project_cache, producer
from harmonia.loopback import Recorder
from harmonia.separation import raw


def sample(n=SR):
    x=np.sin(np.arange(n)*2*np.pi*330/SR).astype("f4")*.18
    return np.column_stack((x,x))


class Mock:
    def __init__(self,folder):
        self.folder=folder
        self.skipped=[]
        self.calls=[]
        self.library=SimpleNamespace(specs=catalog.SPECS)

    def report(self,*args):
        return False

    def single(self,key,x,lo,hi):
        self.calls.append((key,x))
        if key=="drumsep":
            return {k:x/6 for k in catalog.KIT}
        if key in ("ft","xl","ht"):
            names=catalog.FOUR+(["guitar","piano"] if key=="ht" else [])
            return {k:x/len(names) for k in names}
        factor={"bs":.4,"mel":.6}.get(key,.25)
        return {"vocals":x*factor,"instrumental":x*(1-factor)}


def test_discover_existing_uvr(tmp_path):
    cache=tmp_path/"cache"
    uv=tmp_path/"portable"/"UVR 6"/"models"
    root=uv/"MDX_Net_Models"
    root.mkdir(parents=True)
    for name in ["inst_v1e.ckpt","model_scnet_ep_54_sdr_9.8051.ckpt","random.pth",catalog.ALIAS[catalog.filename("drumsep")][0]]:
        (root/name).touch()
    library=catalog.Library(tmp_path,cache,uv)
    rows={r["key"]:r for r in library.info()["models"]}
    assert rows["kim1"]["status"]==rows["xl"]["status"]==rows["drumsep"]["status"]=="linked"
    assert rows["ft"]["status"]==""
    assert "random.pth" not in str(rows)
    assert library.files("kim1")[catalog.filename("kim1")]==str(root/"inst_v1e.ckpt")
    assert not cache.exists()


@pytest.mark.parametrize("fft,div",[(2048,2),(4096,2),(2048,4),(4096,4)])
@pytest.mark.parametrize("algo",["avg","min","max"])
def test_ensemble_complex_bins(tmp_path,fft,div,algo):
    engine=Mock(tmp_path)
    x=sample(2*SR+3456)
    y=ensemble.ensemble(engine,x,["bs","mel"],"vocals",dict(fft=fft,div=div,algorithm=algo))
    expected={"avg":.5,"min":.4,"max":.6}[algo]
    np.testing.assert_allclose(y["vocals"],x*expected,atol=1e-6)
    np.testing.assert_allclose(y["instrumental"],x*(1-expected),atol=1e-6)


def test_single_and_compatible_models(tmp_path):
    engine=Mock(tmp_path)
    x=sample()
    result=ensemble.studio(engine,x,dict(view="single",model="bs",outputs=["vocals"]))
    assert list(result)==["vocals"]
    for models in (["bs","bs"],["bs","dry"]):
        with pytest.raises(ValueError):
            ensemble.ensemble(engine,x,models,"vocals",{})


@pytest.mark.parametrize("preset",["drums","kit"])
def test_two_stage_preset(tmp_path,preset):
    engine=Mock(tmp_path)
    x=sample()
    y=ensemble.studio(engine,x,dict(view="ensemble",preset=preset))
    assert [k for k,_ in engine.calls]==["kim2","xl","ft"]+(["drumsep"] if preset=="kit" else [])
    for _,bed in engine.calls[1:3]:
        np.testing.assert_allclose(bed,x*.75,atol=1e-6)
    assert set(y)==(set(catalog.KIT) if preset=="kit" else {"drums"})
    np.testing.assert_allclose(sum(y.values()),x*.75/4,atol=1e-6)


def test_stems_always_use_clean_bed(tmp_path):
    engine=Mock(tmp_path)
    x=sample()
    y=ensemble.split(engine,x,dict(engine="ht",mode="standard",lead=True,kit=True))
    assert [k for k,_ in engine.calls]==["bs","kim2","ht","kara","drumsep"]
    np.testing.assert_allclose(engine.calls[2][1],x*.75,atol=1e-6)
    assert set(catalog.KIT).issubset(y) and "lead" in y and "backing" in y


def song():
    return dict(bpm=120,meter="6/8",duration=2.,offset=.125,key="C",scale="Major",
                chords=[dict(start=.19,end=.71,notes=[60,64,67])],melody=[],bass=[])


@pytest.mark.parametrize("grid,value",[("off",.19),("16",.25),("8",.125),("8T",.125),("4",.125)])
def test_note_tools_and_tempo_map(tmp_path,grid,value):
    d=song()
    part=dict(poly=dict(notes=[dict(start=.19,end=.44,note=61,velocity=110),dict(start=.61,end=.63,note=60,velocity=51)]))
    old=deepcopy((d,part))
    opt=dict(grid=grid,scale="snap",minimum=45)
    p,q=midi_tools.prepare(d,part,opt)
    assert (d,part)==old
    assert q["poly"]["notes"]==[dict(start=value,end=pytest.approx(value+.25),note=60,velocity=110)]
    opt["scale"]="filter"
    assert midi_tools.prepare(d,part,opt)[1]["poly"]["notes"]==[]
    assert midi_tools.polish(part["poly"]["notes"],d,opt,True)[0]["note"]==61
    out=tmp_path/"notes.mid"
    clip.write(out,p,clip.select(p,q,"poly",[]))
    mf=mido.MidiFile(out)
    markers=[m for m in mf if m.type=="marker"]
    assert markers[0].text=="Beat 1"
    assert next(m for m in mf if m.type=="set_tempo").tempo==500000
    signature=next(m for m in mf if m.type=="time_signature")
    assert (signature.numerator,signature.denominator)==(6,8)
    assert next(m for m in mf if m.type=="note_on").velocity==110
    assert mf.length==pytest.approx(2.)


def test_click_alignment_and_tempo():
    d=song()
    assert midi_tools.tempo(d,"half")=={"bpm":60}
    assert midi_tools.tempo(d,"double")=={"bpm":240}
    assert midi_tools.tempo(d,"beat",1.73)=={"offset":1.73}
    y=midi_tools.pulse((120,"6/8",.125,.6),0,SR,1).ravel()
    assert not y[:5500].any() and y[5512:5800].max()>y[16537:16800].max()>.08
    assert not midi_tools.pulse((96,"4/4",0,0),0,SR,.5).any()


def test_cache_versions(tmp_path):
    c=project_cache.Project("a"*64,tmp_path)
    assert not c.restore(SR)
    original=raw(tmp_path,"test",(SR,2))
    original[:]=sample()
    clean=raw(tmp_path,"alt",(SR,2))
    clean[:]=original*.9
    c.save_mix(original)
    c.publish({"vocals":original},"test",[],"wav24")
    c.update({0:clean},{0})
    c.notes(0,True,{"data":"clean"})
    new=project_cache.Project("a"*64,tmp_path)
    a,b,enabled=new.restore(SR)
    assert enabled==[0] and new.notes(0,True)=={"data":"clean"} and new.notes(0,False) is None
    np.testing.assert_array_equal(a["vocals"],original)
    np.testing.assert_array_equal(b[0],clean)
    assert new.wave("mix",[0,1,200,"off"],lambda:[1])==[1]
    assert new.wave("mix",[0,1,200,"off"],lambda:[2])==[1]
    assert new.wave("mix",[0,1,200,"color"],lambda:[2])==[2]
    assert new.restore(44) is None
    assert project_cache.Project("b"*64,tmp_path).mix() is None


@pytest.mark.parametrize("fmt,subtype",[("wav16","PCM_16"),("wav24","PCM_24"),("flac","PCM_24")])
def test_outputs(tmp_path,fmt,subtype):
    path=tmp_path/("test."+fmt)
    x=sample()
    media_io.write(path,x,fmt)
    assert sf.info(path).subtype==subtype
    np.testing.assert_allclose(sf.read(path)[0],x,atol=4e-5)


def test_loopback_mock(tmp_path,monkeypatch):
    import pyaudiowpatch as pa
    class Stream:
        def read(self,n,**kw):
            time.sleep(.002)
            return bytes(n*4)
        def close(self):
            pass
    class Host:
        def get_default_wasapi_loopback(self):
            return dict(isLoopbackDevice=True,defaultSampleRate=48000,maxInputChannels=2,index=32,name="Output")
        def open(self,**kw):
            assert kw["input_device_index"]==32 and kw["input"]
            return Stream()
        def terminate(self):
            pass
    monkeypatch.setattr(pa,"PyAudio",Host)
    r=Recorder()
    assert r.start(tmp_path)=="Output"
    end=time.monotonic()+5
    while r.samples<26000 and time.monotonic()<end:
        time.sleep(.01)
    with wave.open(str(r.finish(True))) as f:
        assert f.getframerate()==48000 and f.getnframes()>=26000
    r.start(tmp_path)
    r.finish(False)
    assert not r.path.exists()
