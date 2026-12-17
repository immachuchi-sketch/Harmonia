"""Gain invariants across inference, overlap-add, monitoring and export."""
from pathlib import Path
from types import SimpleNamespace
import threading

import numpy as np
import pytest
import soundfile as sf

from harmonia import media_io, producer, project_cache, uvr_worker
from harmonia.playback import Player
from harmonia.service import Studio


class ArraySeparator:
    """Exercise the independent input/output peak limits of the NumPy adapter."""
    def __init__(self):
        self.model_instance = SimpleNamespace(normalization_threshold=1., amplification_threshold=0.)
        self.calls = 0

    def separate_numpy(self, x, sample_rate):
        self.calls += 1
        def limit(y):
            ceiling = self.model_instance.normalization_threshold
            peak = np.max(np.abs(y))
            return y * (ceiling / peak) if peak > ceiling else y
        x = limit(x)
        return {"Other": limit(x * 1.5), "Vocals": limit(-.5 * x)}


def test_no_level_steps_between_uvr_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(uvr_worker, "SR", 1000)
    src = tmp_path / "input.raw"
    x = np.full((73333, 2), .36, dtype="f4")
    x[:, 1] *= -.5
    x[56000] = [1., -.5]    # over-unity bed only in the second block
    x[-1800] = [-1.23, .4]  # downstream cleanup can receive a float over
    x.tofile(src)
    s = ArraySeparator()
    predict = uvr_worker.raw_predictor(s, "kim1")
    uvr_worker.process(predict, "kim1", src, tmp_path, lambda f: None)
    assert s.calls == 3
    bed, voice = [np.fromfile(tmp_path / (k+".raw"), dtype="f4").reshape(-1,2)
                  for k in ("instrumental","vocals")]
    np.testing.assert_allclose(bed, x*1.5, atol=2e-7)
    np.testing.assert_allclose(bed+voice, x, atol=2e-7)
    assert bed[56000,0] == 1.5
    assert not any(y.any() for y in predict(x[:3000]*0).values())


@pytest.mark.parametrize("peak", [0., .05, .55, 1., 1.27])
def test_mdx_net_undo_extra_peak_once(peak):
    model = SimpleNamespace(primary_stem_name="Vocals",secondary_stem_name="Instrumental",compensate=1.05)
    def infer(x,sample_rate):
        y = x*.4*np.max(np.abs(x))
        return {"Vocals":y, "Instrumental":x-y*model.compensate}
    predict = uvr_worker.raw_predictor(SimpleNamespace(model_instance=model,separate_numpy=infer),
                                       "onnx", mdx_net=True)
    x = np.array([[peak, -peak/2],[0.,0.]],dtype="f4")
    pair = predict(x)
    np.testing.assert_allclose(pair["vocals"], x*.42, atol=1e-7)
    np.testing.assert_allclose(sum(pair.values()), x, atol=1e-7)


def test_float_studio_plays_selected_stem_and_restores(tmp_path):
    pcm = np.full((44100,2), .5, "f4")
    player = Player.__new__(Player)
    player.lock = threading.RLock()
    player.error = ""
    player.load(pcm)
    s = Studio.__new__(Studio)
    s.player, s.bus, s.enabled = player, -1, set()
    s.out_format, s.uvr_studio = "float", True
    stem = np.memmap(tmp_path/"single.raw",dtype="f4",mode="w+",shape=pcm.shape)
    stem[:] = pcm*.4
    player.stems = [stem]
    s.monitor_stems()
    player.control({"gains":[1.], "playing":True})
    _, y = player._render()
    np.testing.assert_allclose(y, stem[:len(y)])
    cache = project_cache.Project("e"*64, tmp_path)
    cache.publish({"vocals":stem}, "UVR", [], "float", studio=True)
    restored = project_cache.Project("e"*64, tmp_path)
    assert restored.restore(len(stem))
    assert restored.index["studio"] and restored.index["fmt"] == "float"
    s.uvr_studio = False
    s.monitor_stems()
    assert not player.remixed and producer.transfer_format(s) == "wav24"


@pytest.mark.parametrize("fallback", [False,True])
def test_float_headroom_export_drag_and_pack(tmp_path, monkeypatch, fallback):
    if fallback:
        monkeypatch.setattr(media_io, "core", None)
    x = np.array([[.05,-.05],[1.35,-1.14],[.2,-.2]],dtype="f4")
    d = dict(title="Gain",bpm=120,meter="4/4",duration=2.,offset=0,key="C",scale="Major",
             chords=[dict(start=0,end=1.8,notes=[60,64,67],name="C")],melody=[],bass=[])
    s = SimpleNamespace(uvr_studio=True,out_format="float",bus=-1,data=d,delta=0,
                        cleaned={},enabled=set(),stem_keys=["instrumental"],raw_tracks=[x],
                        pcm_for=lambda i:x,report=lambda *args:None,midi_options={})
    monkeypatch.setattr(producer,"part_groups",lambda *args:[("Part",[(0.,1.,60,90)])])
    files = [producer.prepare_drag(s,dict(kind="wav",index=0),tmp_path/"drag.wav")]
    for pack in (False,True):
        folder = Path(producer.export_all(s,tmp_path,pack))
        files.append(folder/"Instrumental.wav")
    for output in files:
        assert sf.info(output).subtype=="FLOAT"
        np.testing.assert_array_equal(sf.read(output,dtype="float32")[0],x)
