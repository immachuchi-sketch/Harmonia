"""Offline model contracts, cascade accounting, restoration and mixing."""
import threading
import numpy as np
import pytest
from harmonia import separation as sp, cleanup, SR
from harmonia.playback import Player


def tone(freq=220):
    y = .25*np.sin(np.arange(SR)*2*np.pi*freq/SR)
    return np.column_stack([y,y]).astype("f4")


class Models:
    def __init__(self, folder, fail=""):
        self.folder,self.fail=folder,fail
        self.calls=[]
        self.skipped=[]

    def report(self,*args):
        return False

    def single(self,key,x,*args):
        self.calls.append(key)
        if key==self.fail:
            raise RuntimeError("optional model offline")
        if key=="ht":
            return dict.fromkeys(["vocals","drums","bass","piano","guitar","other"],x/6)
        if key=="scnet":
            return dict.fromkeys(["vocals","drums","bass","other"],x/4)
        if key=="drumsep":
            return {"hh":x*.25,"ride":x*.1,"crash":x*.15}
        if key=="mega":
            return dict.fromkeys(["woodwinds","strings","brass","synth"],x*.2)
        return {"vocals":x*.6,"instrumental":x*.4}

    def run(self,key,files,*args):
        self.calls.append(key)
        return [{"noreverb":x*.8,"reverb":x*.2} if key=="dry" else {"noise":x*.1,"nonoise":x*.9} for x in files]


@pytest.mark.parametrize("mode,n", [("quick",4),("standard",6),("extended",12)])
@pytest.mark.parametrize("model", sp.ENGINES)
def test_cascade_preserves_mix(tmp_path,mode,n,model):
    x=tone()
    engine=Models(tmp_path)
    tracks=sp.cascade(x,mode,model,engine)
    assert len(tracks)==n and not engine.skipped
    assert engine.calls[0]==model
    np.testing.assert_allclose(sum(tracks.values()),x,atol=1e-6)


def test_optional_pass_failure_keeps_parent(tmp_path):
    engine=Models(tmp_path,"mega")
    tracks=sp.cascade(tone(),"extended","ht",engine)
    assert engine.skipped==["mega"] and "other" in tracks and len(tracks)==8
    assert not sp.has_signal(np.zeros_like(tone()))
    with pytest.raises(ValueError):
        sp.cascade(np.zeros_like(tone()),"quick","ht",engine)


def test_cpu_fallback(monkeypatch,tmp_path):
    engine=sp.Engine(tmp_path,"Auto",lambda *a:False)
    monkeypatch.setattr(sp,"installed",lambda:True)
    attempts=[]
    def run(key,files,device,*args):
        attempts.append(device)
        if device!="CPU":
            raise RuntimeError("out of VRAM")
        return [{"vocals":files[0]}]
    monkeypatch.setattr(engine,"_run",run)
    assert engine.single("ht",tone(),0,100)["vocals"].shape==(SR,2)
    assert attempts==["Auto","CPU"]
    class Cancelled(BaseException):
        pass
    monkeypatch.setattr(engine,"_run",lambda *args: (_ for _ in ()).throw(Cancelled()))
    with pytest.raises(Cancelled):
        engine.single("ht",tone(),0,100)


def test_cleanup_neural_chain_and_gate(tmp_path):
    engine=Models(tmp_path)
    x=tone()
    x[:SR//2]=.00001
    before=x.copy()
    y=cleanup.clean({"lead":x,"bass":x},["dry","denoise","gate"],engine)
    assert engine.calls==["dry","denoise"]
    np.testing.assert_array_equal(x,before)
    for row in y.values():
        assert row.shape==x.shape and np.max(np.abs(row[:SR//4]))<1e-7
        np.testing.assert_allclose(row[-500:],x[-500:]*.72,atol=1e-6)


def test_highpass_exemptions_and_true_peak(tmp_path):
    x=tone(12)
    engine=Models(tmp_path)
    y=cleanup.clean(dict.fromkeys(["bass","drums","piano"],x),["highpass"],engine)
    for k in ["bass","drums"]:
        np.testing.assert_array_equal(x,y[k])
    assert np.std(y["piano"])<np.std(x)*.2
    x=tone(12000)
    peak=cleanup.clean({"synth":x},["peak"],engine)["synth"]
    assert 20*np.log10(cleanup.true_peak(peak))==pytest.approx(-1,abs=.01)
    silent=cleanup.clean({"lead":x*0},["peak"],engine)["lead"]
    assert not np.any(silent)


def test_dynamic_mixer_gains_and_clean_playback():
    player=Player.__new__(Player)
    player.lock=threading.RLock()
    player.error=""
    player.load(tone())
    player.stems=[player.pcm/12 for _ in range(12)]
    player.control({"gains":[0]*11+[.5],"playing":True})
    _,x=player._render()
    np.testing.assert_allclose(x,player.pcm[:len(x)]/24)
    player.stems[0]=np.zeros_like(player.pcm)
    player.remixed=True
    player.control({"gains":[1]*12})
    _,x=player._render()
    np.testing.assert_allclose(x,player.pcm[:len(x)]*11/12,atol=1e-6)


def test_retire_stem_jobs_and_close(tmp_path):
    from harmonia.service import Studio
    import tempfile
    from pathlib import Path
    from types import SimpleNamespace

    studio=Studio.__new__(Studio)
    studio.session=tempfile.TemporaryDirectory(dir=tmp_path)
    studio.tmp=folder=Path(studio.session.name)
    base,old,new=(folder/name for name in ("base","old","new"))
    studio.stem_jobs={base,old,new}
    for job in studio.stem_jobs:
        job.mkdir()
    (base/"spare.raw").touch()
    (old/"superseded.raw").touch()
    studio.raw_tracks=[sp.raw(base,"bass",(32,2))]
    studio.cleaned={0:sp.raw(new,"clean-bass",(32,2))}
    studio.lock=threading.RLock()
    studio.prune_jobs()
    assert not old.exists() and not (base/"spare.raw").exists()
    assert (base/"bass.raw").exists() and (new/"clean-bass.raw").exists()
    studio.player=studio.mic=SimpleNamespace(close=lambda:None)
    studio.worker=None
    studio.separated={}
    studio.abort,studio.go=threading.Event(),threading.Event()
    studio.close()
    assert not folder.exists()


def test_restoration_selects_instrumental_for_bleed():
    x=tone()
    assert cleanup.restored({"bleed":x*0, "instrumental":x},"bleed") is x


def test_worker_overlap_and_short_clip(tmp_path):
    from harmonia.uvr_worker import process
    for frames in (19991, 7*SR):
        x=np.resize(tone(),(frames,2))
        src=tmp_path/"source.raw"
        x.tofile(src)
        progress=[]
        assert process(lambda block:{"vocals":block},"mega",src,tmp_path,progress.append)==["vocals"]
        y=np.fromfile(tmp_path/"vocals.raw",dtype="f4").reshape(-1,2)
        np.testing.assert_allclose(x,y,atol=1e-6)
        assert progress==sorted(progress)
    assert len(progress)>1
