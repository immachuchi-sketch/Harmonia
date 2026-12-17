"""Regression cases for recovery and cancellation in the Windows release."""
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest
from harmonia import SR, audio, project_cache, uvr_worker
from harmonia.database import Library


def test_damaged_caches_recover_independently(tmp_path):
    db = Library(tmp_path)
    score = dict(chords=[], duration=2, key="C", scale="Major", meter="4/4",
                 mode="Fast", bpm=96, engine="DSP")
    db.put("song", tmp_path / "source.wav", score, .2)
    db.notes("song", "poly", dict(notes=[]))
    with db.connect() as c:
        c.execute("UPDATE cache SET edits=x'ff'")
        c.execute("UPDATE transcription SET notes=x'ff'")
    assert db.get("song", "Fast") == score
    assert db.notes("song", "poly") is None
    with db.connect() as c:
        c.execute("UPDATE cache SET original=x'ff'")
    assert db.get("song", "Fast") is None


def test_truncated_pcm_and_manifest(tmp_path):
    cache = project_cache.Project("0"*64, tmp_path)
    (cache.path/"mix.raw").write_bytes(bytes(128))
    assert cache.mix(1.) is None
    good = np.memmap(tmp_path/"source.raw", "f4", "w+", shape=(SR,2))
    cache.save_mix(good)
    assert cache.mix(1.).shape == good.shape
    for manifest in [{"raw": [], "clean": {}}, {"raw": {"bass": None}, "clean": {}}, ["mix"]]:
        cache.manifest.write_text(json.dumps(manifest))
        assert cache.restore(SR) is None


def test_missing_source_and_deleted_library_row(tmp_path):
    from harmonia.service import Studio
    with pytest.raises(ValueError, match="tệp gốc"):
        audio.digest(tmp_path/"lost.mp4", lambda *args: None)
    with pytest.raises(ValueError, match="thư viện"):
        Studio.dispatch(SimpleNamespace(db=Library(tmp_path)), "open", "removed")


@pytest.mark.parametrize("failure", ["checksum", "cancel"])
def test_bad_download_preserves_existing_model(tmp_path, monkeypatch, failure):
    dest = tmp_path/"test.ckpt"
    dest.write_bytes(b"original")

    class Response:
        headers = {}
        def __enter__(self):
            return self
        def __exit__(self, *args):
            pass
        def raise_for_status(self):
            pass
        def iter_content(self, size):
            yield b"partial"
            if failure == "cancel":
                raise InterruptedError("cancel")

    monkeypatch.setitem(sys.modules, "requests", SimpleNamespace(get=lambda *a, **kw: Response()))
    with pytest.raises(InterruptedError if failure=="cancel" else RuntimeError):
        uvr_worker.fetch("https://example.invalid/test.ckpt", dest, "0"*64, uvr_worker.Status(tmp_path))
    assert dest.read_bytes()==b"original"
    assert not list(tmp_path.glob("*.part"))


def test_worker_boot_does_not_eagerly_load_models():
    import subprocess
    subprocess.run([sys.executable, "-c", "import sys, harmonia.service; "
                    "assert {'torch','onnxruntime','audio_separator','scipy'}.isdisjoint(sys.modules)"],
                   check=True, cwd=Path(__file__).resolve().parents[1], timeout=20)


def test_cancel_reaps_child_interpreter(tmp_path):
    import subprocess
    import time
    import psutil
    from harmonia.processes import stop_job
    ready = tmp_path/"pid"
    script = ("import subprocess,sys,time,pathlib; "
              "p=subprocess.Popen([sys.executable,'-c','import time;time.sleep(25)']); "
              "pathlib.Path(sys.argv[1]).write_text(str(p.pid));time.sleep(25)")
    proc = subprocess.Popen([sys.executable, "-c", script, str(ready)])
    try:
        for _ in range(150):
            if ready.exists() and ready.stat().st_size:
                break
            time.sleep(.04)
        child = psutil.Process(int(ready.read_text()))
    finally:
        pids = stop_job(proc)
    assert child.pid in pids and not child.is_running() and proc.returncode is not None


@pytest.mark.parametrize("device,limited,requested", [
    ("Auto", True, "CPU"), ("Auto", False, "Auto"), ("CUDA", True, "CUDA"), ("CPU", True, "CPU")])
def test_vram_pressure_only_changes_auto(monkeypatch, tmp_path, device, limited, requested):
    from harmonia import separation
    engine = separation.Engine(tmp_path, device, lambda *args: None)
    monkeypatch.setattr(separation, "installed", lambda: True)
    monkeypatch.setattr(separation, "low_vram", lambda: limited)
    monkeypatch.setattr(engine, "_run", lambda model, sources, backend, *args: backend)
    for model in ("bs", "mel", "kim1", "kim2"):
        assert engine.run(model, [object()], 0, 100) == requested
        assert engine.run(model, [], 0, 100) == device
    assert engine.run("ht", [object()], 0, 100) == device

