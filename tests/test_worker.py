"""Local worker protocol tests, including off-line transport during modal UI."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading

import pytest

import worker


def run(studio, packets):
    requests = b"".join(json.dumps(p, ensure_ascii=False).encode() + b"\n" for p in packets)
    output = io.BytesIO()
    worker.serve(studio, io.BytesIO(requests), output)
    return {p["id"]: p for p in map(json.loads, output.getvalue().splitlines())}


def test_worker_routes_and_stops():
    class Studio:
        def start(self, path):
            self.path = path

        def dispatch(self, cmd, arg):
            return [cmd, arg, self.path]

    audio = "C:/Nhạc/Đêm qua.wav"
    result = run(Studio(), [
        dict(id=1, method="drop", args=[audio]),
        dict(id=2, method="call", args=["play", {"seek": 1.25}]),
        dict(id=3, method="__getattribute__", args=["_studio"]),
        dict(id=4, method="call", args={}),
        dict(id=0, method="shutdown", args=[]),
        dict(id=5, method="drop", args=["after"]),
    ])
    assert set(result) == {1, 2, 3, 4}
    assert result[1]["result"] is None
    assert result[2]["result"] == dict(ok=True, value=["play", {"seek": 1.25}, audio])
    assert result[3]["error"] and result[4]["error"]


def test_worker_transport_during_dialog():
    modal = threading.Event()
    tick = threading.Event()

    class Studio:
        def dispatch(self, cmd, arg):
            if cmd == "file":
                modal.set()
                assert tick.wait(2)
            elif cmd == "clock":
                assert modal.wait(2)
                tick.set()
                return 1.25

    result = run(Studio(), [dict(id=1, method="call", args=["file"]),
                            dict(id=2, method="call", args=["clock"])])
    assert result[2]["result"]["value"] == 1.25
    assert result[1]["result"]["ok"]


def test_worker_process(tmp_path):
    env = {**os.environ, "HARMONIA_HOME": str(tmp_path)}
    output = subprocess.run([sys.executable, "worker.py", "--hwnd", "0"], env=env, check=True,
                            cwd=Path(__file__).resolve().parents[1], capture_output=True,
                            input=b'{"id":1,"method":"call","args":["view",null]}\n',
                            timeout=20).stdout
    assert json.loads(output)["result"]["value"]["songs"] == []
    assert not list(tmp_path.glob("session-*"))


@pytest.mark.skipif(os.name != "nt", reason="Windows OLE")
def test_winforms_owner_and_file_drop(tmp_path):
    from harmonia.worker_window import WorkerWindow
    window = WorkerWindow(1234)
    midi = str(tmp_path / "Bài luyện tập.mid")

    def inspect(forms):
        from System.Threading import Thread
        from System.Windows.Forms import IWin32Window, DataFormats
        owner = IWin32Window(forms.Owner(window.hwnd))
        assert owner.Handle.ToInt64() == 1234
        assert str(Thread.CurrentThread.GetApartmentState()) == "STA"
        assert forms.file_drop(midi).GetData(DataFormats.FileDrop)[0] == midi

    window._invoke(inspect)
    window._invoke(inspect)
