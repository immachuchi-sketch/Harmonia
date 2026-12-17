"""Independent numerical references and cache lifecycle tests for the Windows core."""
import json
import os
import sys
import subprocess
import numpy as np
import pytest
from harmonia import core,interface,project_cache,SR

native=pytest.mark.skipif(core is None,reason="Rust extension unavailable")


def test_lazy_startup():
    code="""import sys
import harmonia.service
assert not set(('torch','onnxruntime','audio_separator','basic_pitch','librosa','scipy','sounddevice')).intersection(sys.modules)
"""
    subprocess.run([sys.executable,"-c",code],check=True)


def test_protected_disk_lru(tmp_path):
    a,b,c=[project_cache.Project(x*64,tmp_path).path for x in "abc"]
    for i,p in enumerate([a,b,c]):
        for name in ["mix.raw","wave-mix.0.hw3","session.json","grid.json","saved-stem.raw"]:
            (p/name).write_bytes(b"123")
        os.utime(p,(10+i,10+i))
    assert project_cache.trim(tmp_path,12,c)==12
    assert not (a/"mix.raw").exists() and not (a/"wave-mix.0.hw3").exists()
    assert (b/"mix.raw").exists()
    assert project_cache.trim(tmp_path,0,c)==6
    assert (c/"mix.raw").exists()
    for p in (a,b,c):
        for name in ("grid.json","session.json","saved-stem.raw"):
            assert (p/name).read_bytes()==b"123"


def test_cache_settings_and_legacy(tmp_path,monkeypatch):
    monkeypatch.setattr(interface,"HOME",tmp_path)
    interface.preferences(dict(cacheMB=1024))
    assert interface.preferences(dict(cacheMB=-1))["cacheMB"]==1024
    data={"offset":.021,"beat":11.125,"name":"Chậm"}
    p=tmp_path/"grid.json"
    p.write_text(json.dumps(data),encoding="utf8")
    assert project_cache.read(p)==data
    project_cache.save(p,data)
    assert p.read_bytes().startswith(b"HC03") and project_cache.read(p)==data


@native
def test_magnitude():
    x=np.random.default_rng(36).normal(size=(18,4608)).astype("f4")
    expected=np.abs(np.fft.rfft(x.astype("f8"),8192)[:,:1024])
    np.testing.assert_allclose(core.magnitude(x,8192,1024),expected,atol=6e-5,rtol=1e-5)


@native
def test_scnet_round_trip():
    a=np.random.default_rng(19).normal(0,.1,(2,475*1024)).astype("f4")
    x=core.scnet_in(a)
    frame=np.pad(a[1],2048,mode="reflect")[:4096]
    np.testing.assert_allclose(x.reshape(4,2049,476)[2,:,0],np.fft.rfft(frame,norm="ortho").real,atol=2e-6)
    y=core.scnet_out(np.tile(x,(4,1)))
    np.testing.assert_allclose(y,np.tile(a,(4,1)),atol=1e-6)


@native
def test_wave_cache_corruption_and_accuracy(tmp_path,monkeypatch):
    a=np.random.default_rng(1).uniform(-1,1,(SR*2+17,2)).astype("f4")
    def build():
        return core.Wave(len(a),tmp_path/"wave-mix").columns(a,0,len(a),437,"off")
    values=build()
    monkeypatch.setattr(interface,"core",None)
    np.testing.assert_allclose(values,interface.waveform(a,0,3,437),atol=1)
    path=tmp_path/"wave-mix.0.hw3"
    assert path.exists() and build()==values
    path.write_bytes(b"HW03broken")
    assert build()==values and path.stat().st_size>50


@native
def test_mic_phrase_48k(tmp_path):
    import soundfile as sf
    from harmonia import transcribe,audio
    from tests.ui_midi import PITCHES,phrase
    p=tmp_path/"voice.wav"
    sf.write(p,phrase(),48000)
    pcm=audio.decode(p,tmp_path/"test.raw",lambda *args:None)
    notes,_=transcribe.extract(pcm,"hum",lambda *args:None)
    assert [n["note"] for n in notes]==PITCHES
