"""UVR job orchestration. All expensive neural work runs in a cancellable helper."""
import json
import logging
import os
from pathlib import Path
import shutil
import subprocess
import time
import uuid
import numpy as np
from . import ROOT, HOME, SR, catalog

RUNTIME = Path(os.environ.get("HARMONIA_UVR", HOME / "uvr"))
PYTHON = RUNTIME / "Scripts/python.exe"
CACHE = Path(os.environ.get("HARMONIA_MODELS", HOME / "models"))
NAMES = {"vocals":"Vocals", "lead":"Lead Vocal", "backing":"Backing Vocals",
         "drums":"Drums", "percussion":"Percussion", "bass":"Bass", "guitar":"Guitar",
         "piano":"Keyboards", "strings":"Strings", "synth":"Synth", "brass":"Brass",
         "woodwinds":"Woodwinds", "other":"Other"}
ENGINES = {"ht":"HTDemucs v4", "scnet":"SCNet", "bs":"BS-Roformer",
           "mel":"Mel-Band Roformer", "mdx":"MDX23C", "onnx":"MDX-Net"}
PRO_NAMES={**ENGINES,"xl":"SCNet-XL","ft":"HTDemucs ft"}
NAMES.update(instrumental="Instrumental",kick="Kick",snare="Snare",hh="Hi-Hat",toms="Toms",
    crash="Crash",ride="Ride",noreverb="Dry",reverb="Reverb",nonoise="Denoised",noise="Noise",
    clean="Clean",bleed="Bleed",nodrums="Without drums",nobass="Without bass",noother="Without other")
ORDER = ("vocals","lead","backing","bass","drums","percussion","guitar","piano",
         "strings","synth","brass","woodwinds","other")


def low_vram():
    """Avoid paging Roformer weights into shared memory on a busy Windows GPU."""
    try:
        exe = Path(os.environ["SystemRoot"]) / "System32" / "nvidia-smi.exe"
        free = subprocess.check_output(
            [str(exe), "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
            creationflags=subprocess.CREATE_NO_WINDOW, stderr=subprocess.DEVNULL, timeout=2)
        return int(free.splitlines()[0]) < 2048
    except (KeyError, IndexError, OSError, ValueError, subprocess.SubprocessError):
        return False


def installed():
    return PYTHON.is_file() and (RUNTIME / "Lib/site-packages/audio_separator").is_dir()


def raw(folder, label, shape):
    return np.memmap(folder / (label + ".raw"), "f4", "w+", shape=shape)


class Engine:
    def __init__(self, folder, device, report):
        self.folder, self.device, self.report = folder, device, report
        self.used = []
        self.skipped = []
        self.library=catalog.Library(RUNTIME,CACHE)

    def _run(self, key, sources, device, lo, hi):
        out = self.folder / (key.replace(":","-") + "-" + uuid.uuid4().hex[:10])
        out.mkdir()
        from . import core
        job = dict(key=key, core=core.__file__ if core else None, linked=self.library.files(key), cache=str(CACHE), out=str(out), device=device,
                   files=[str(x.filename) for x in sources])
        spec = out / "job.json"
        spec.write_text(json.dumps(job), encoding="utf8")
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONHOME", None)
        env["PATH"] = str(PYTHON.parent) + os.pathsep + env.get("PATH", "")
        status = out / "status.json"
        with (out / "engine.log").open("w+", encoding="utf8", errors="replace") as log:
            proc = subprocess.Popen([str(PYTHON), "-I", str(ROOT/"harmonia/uvr_worker.py"), str(spec)],
                env=env, cwd=out, stdout=log, stderr=log, creationflags=subprocess.CREATE_NO_WINDOW)
            pct, label = 0, "Khởi tạo · " + key
            try:
                while proc.poll() is None:
                    try:
                        pct, label = json.loads(status.read_bytes())
                    except (ValueError, OSError):
                        pass
                    overall = lo + round((hi-lo)*pct/100)
                    if self.report(overall, label, False):
                        marker = out / "pause"
                        marker.touch()
                        self.report(overall, label)
                        marker.unlink(missing_ok=True)
                    time.sleep(.1)
                self.report(hi, label)
                if proc.returncode:
                    log.seek(0)
                    detail = log.read()[-2400:]
                    logging.error("UVR %s: %s", key, detail)
                    raise RuntimeError(key + " · " + (detail.strip().splitlines() or ["UVR"])[-1][:220])
            finally:
                from .processes import stop_job
                for pid in stop_job(proc):
                    for temp in CACHE.glob(f"*.{pid}.part"):
                        temp.unlink(missing_ok=True)
        output = json.loads((out / "result.json").read_bytes())
        if output["device"] not in self.used:
            self.used.append(output["device"])
        return [{k: np.memmap(out / str(i) / (k+".raw"), mode="r", dtype="f4", shape=sources[i].shape)
                 for k in names} for i, names in enumerate(output["outputs"])]

    def run(self, key, sources, lo, hi):
        if not installed():
            raise RuntimeError("Cài UVR bằng install.ps1 -UVR")
        if sources and self.device == "Auto" and key in ("bs","mel","kim1","kim2") and low_vram():
            self.report(lo, "VRAM < 2 GiB · CPU · " + key)
            return self._run(key, sources, "CPU", lo, hi)
        try:
            return self._run(key, sources, self.device, lo, hi)
        except RuntimeError as exc:
            if not sources or self.device == "CPU" or any(x in str(exc) for x in ("download", "SHA-256", "HTTP", "Connection")):
                raise
            self.report(lo, "Thử lại trên CPU · " + key)
            return self._run(key, sources, "CPU", lo, hi)

    def single(self, key, pcm, lo, hi):
        return self.run(key, [pcm], lo, hi)[0]


def has_signal(pcm):
    # A local loud passage should survive even if the rest of the song is quiet.
    for i in range(0, len(pcm), SR):
        piece = pcm[i:i+SR]
        if np.mean(piece*piece) > 1e-8 and np.max(np.abs(piece)) > .0005:
            return True
    return False


def combine(folder, key, parts):
    y = raw(folder, key, parts[0][1].shape)
    for i in range(0, len(y), 8*SR):
        frame = slice(i, i+8*SR)
        y[frame] = sum(a*x[frame] for a, x in parts)
    y.flush()
    return y


def families(folder, other, candidates, report):
    """Bound overlapping Mega predictions by the available residual spectrum."""
    from scipy import signal
    keys = [k for k in ("strings","synth","brass","woodwinds") if k in candidates and has_signal(candidates[k])]
    if not keys:
        return {"other":other}
    dest = {k:raw(folder, k, other.shape) for k in keys+["other"]}
    for i in range(0, len(other), SR*3):
        report(91 + round(7*i/len(other)), "Tách nhóm nhạc cụ")
        lo, end = max(0,i-4096), min(len(other),i+3*SR)
        section = slice(lo, min(len(other),end+4096))
        def stft(x):
            return signal.stft(x[section].T, nperseg=2048, noverlap=1536)[2]
        z = stft(other)
        estimate = {k:stft(candidates[k]) for k in keys}
        residual = z - sum(estimate.values())
        power = {k:np.abs(v)**2 for k,v in estimate.items()}
        norm = np.abs(residual)**2 + sum(power.values()) + 1e-12
        for k in keys:
            block = signal.istft(z * (power[k]/norm), nperseg=2048, noverlap=1536)[1].T
            dest[k][i:end] = block[i-lo:end-lo]
        dest["other"][i:end] = other[i:end] - sum(dest[k][i:end] for k in keys)
    for x in dest.values():
        x.flush()
    return dest


def cascade(pcm, mode, model, engine, prepared=None, lead=True, kit=False):
    if mode not in ("quick","standard","extended") or model not in PRO_NAMES:
        raise ValueError("Invalid UVR split")
    folder = engine.folder
    count = {"quick":4,"standard":6,"extended":12}[mode]
    if shutil.disk_usage(folder).free < pcm.nbytes * (count*2+6) + 256*2**20:
        raise OSError("Không đủ dung lượng tạm")
    total = 42 if mode == "extended" else 75 if prepared is not None and lead else 97
    source, vocal = pcm, prepared
    if model not in ("ht", "scnet","xl","ft"):
        pair = engine.single(model, pcm, 0, total//2)
        vocal = pair["vocals"]
        source = pair["instrumental"]
    network = model if model in ("scnet","xl","ft") else "ht"
    result = engine.single(network, source, total//2 if vocal is not None and prepared is None else 0, total)
    if network != "ht" and mode != "quick":
        extra = engine.single("ht", result["other"], total-1, total+1)
        result.update(guitar=extra["guitar"], piano=extra["piano"])
        result["other"] = combine(folder, "bed", [(1,result["other"]),(-1,extra["guitar"]),(-1,extra["piano"])])
    if vocal is not None:
        result["other"] = combine(folder, "spill", [(1,result["other"]),(1,result["vocals"])])
        result["vocals"] = vocal
    if mode == "quick" and "guitar" in result:
        result["other"] = combine(folder, "instruments", [(1,result["other"]),(1,result.pop("guitar")),(1,result.pop("piano"))])
    if mode == "extended" or (prepared is not None and lead):
        stages=[] if not lead else [("vocals","kara",42 if mode=="extended" else 76,58 if mode=="extended" else 97)]
        if mode=="extended":
            if not kit:
                stages.append(("drums","drumsep",58,73))
            stages.append(("other","mega",73,91))
        for key, stage, lo, hi in stages:
            if not has_signal(result[key]):
                continue
            try:
                sub = engine.single(stage, result[key], lo, hi)
                if key == "vocals":
                    lead = sub["vocals"]
                    backing = combine(folder,"backing",[(1,result[key]),(-1,lead)])
                    del result[key]
                    result.update(lead=lead, backing=backing)
                elif key == "drums":
                    metal = [(1,sub[k]) for k in ("hh","ride","crash") if k in sub]
                    if not metal:
                        raise ValueError("No cymbal outputs")
                    perc = combine(folder, "percussion", metal)
                    result.update(percussion=perc, drums=combine(folder,"kit",[(1,result[key]),(-1,perc)]))
                else:
                    result.update(families(folder, result[key], sub, engine.report))
            except (RuntimeError, KeyError, ValueError, OSError):
                logging.exception("Skipping optional %s", stage)
                engine.skipped.append(stage)
    dest = {k:result[k] for k in ORDER if k in result and has_signal(result[k])}
    if not dest:
        raise ValueError("Không có tín hiệu âm thanh")
    return dest
