"""Bridge the locally installed Ultimate Vocal Remover 6 CLI to the stem mixer."""
import logging
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

from . import HOME, SR, media_io, separation

ARCH = {"MDX-Net": "mdx", "VR Arc": "vr", "Demucs": "demucs"}
PAIRS = ("Vocals/Instrumental", "Drums/No Drums", "Bass/No Bass", "Other/No Other",
         "4 Stem Ensemble", "Multi-stem Ensemble")
ALGORITHMS = ("Average", "Average Spec", "Max Spec", "Min Spec", "Median Spec",
              "Max Wave", "Min Wave", "Median Wave")
NOT_FOUND = "Chọn thư mục cài UVR6 có UVR_CLI.exe."
NO_OUTPUT = "UVR6 không trả về stem WAV hợp lệ."


def installations():
    """Use installer records, never a model folder or a program found on PATH."""
    if os.name != "nt":
        return
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for suffix in ("", "WOW6432Node\\"):
            try:
                with winreg.OpenKey(hive, "Software\\"+suffix+"Microsoft\\Windows\\CurrentVersion\\Uninstall") as root:
                    for i in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root, winreg.EnumKey(root, i)) as key:
                                name = winreg.QueryValueEx(key, "DisplayName")[0]
                                if "Ultimate Vocal Remover 6" in name:
                                    yield Path(winreg.QueryValueEx(key, "InstallLocation")[0])
                        except (OSError, TypeError):
                            continue
            except OSError:
                continue


def executable(folder):
    if not folder.is_absolute() or not (folder/"models").is_dir():
        return None
    path = folder/"UVR_CLI.exe"
    return path if path.is_file() and (folder/"UVR.exe").is_file() else None


def locate():
    try:
        saved = Path((HOME/"uvr6-install.txt").read_text(encoding="utf8"))
        if executable(saved):
            return executable(saved)
    except (OSError, ValueError):
        pass
    return next((exe for path in installations() if (exe := executable(path))), None)


def parse_catalog(text):
    models = []
    group = None
    for line in text.splitlines():
        header = re.fullmatch(r"(.+?) \(\d+\):", line.strip())
        if header:
            group = header[1] if header[1] in ARCH else None
        elif group and line.startswith("  "):
            name, _, status = line.strip().partition("  [")
            if name:
                models.append(dict(id=group+": "+name, name=name, arch=group, method=ARCH[group],
                                   ready=not status or status=="known]"))
    return models


def command(exe):
    # Keep UVR's standalone preferences and the user's output folder untouched.
    return [str(exe), "--user-data-dir", str(HOME/"uvr6-data"), "--models-dir", str(exe.parent/"models")]


def process_options(exe):
    env = os.environ.copy()
    for key in ("PYTHONPATH", "PYTHONHOME", "UVR_MODELS_DIR"):
        env.pop(key, None)
    env.update(PYTHONUTF8="1", PYINSTALLER_RESET_ENVIRONMENT="1")
    return dict(cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def discover(folder=None):
    exe = executable(Path(folder)) if folder else locate()
    if not exe:
        if folder:
            raise ValueError(NOT_FOUND)
        return None

    def query(args):
        result = subprocess.run(args, **process_options(exe), stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=30)
        if result.returncode:
            raise ValueError(NOT_FOUND)
        return result.stdout.decode("utf8", "replace")

    version = re.search(r"Ultimate Vocal Remover 6 v?(6\.[\d.]+)", query([str(exe),"--version"]))
    if not version:
        raise ValueError(NOT_FOUND)
    models = parse_catalog(query([*command(exe),"list-models"]))
    if folder:
        (HOME/"uvr6-install.txt").write_text(str(exe.parent), encoding="utf8")
    return dict(folder=str(exe.parent), version=version[1], models=models, pairs=PAIRS,
                algorithms=ALGORITHMS)


def arguments(info, options, source, dest):
    """Only validated model tags and literal settings can reach the CLI."""
    method = options.get("method")
    ids = options.get("models")
    available = {row["id"]: row for row in info["models"] if row["ready"]}
    if method not in (*ARCH.values(), "ensemble") or not isinstance(ids, list) or not ids:
        raise ValueError("Chọn model UVR6.")
    if any(not isinstance(k,str) or k not in available for k in ids) or len(set(ids)) != len(ids):
        raise ValueError("Cập nhật danh sách model UVR6.")
    args = ["separate", "--defaults", "--method", method, "--format", "WAV",
            "--output", str(dest), "--set", "wav_type_set=32-bit Float",
            "--set", "is_normalization=false", "--set", "is_limiter=false",
            "--set", "is_save_all_outputs_ensemble=false"]
    if options.get("cpu"):
        args.append("--cpu")
    if method == "ensemble":
        if len(ids) < 2:
            raise ValueError("Chọn ít nhất hai model UVR6.")
        pair = options.get("pair")
        alg = options.get("algorithm","").split("/")
        if pair not in PAIRS or len(alg) != (2 if "/" in pair else 1) or any(a not in ALGORITHMS for a in alg):
            raise ValueError("UVR6 · Ensemble")
        args.extend(["--stem-pair", pair, "--algorithm", "/".join(alg)])
        weighted = any(a in ("Average", "Average Spec") for a in alg)
        for uid in ids:
            args.extend(["--model", uid])
            weight = options.get("weights",{}).get(uid,1)
            if type(weight) is not int or not 1 <= weight <= 10:
                raise ValueError("UVR6 · 1–10")
            if weighted and weight != 1:
                args.extend(["--weight", f"{uid}={weight}"])
    else:
        model = available[ids[0]]
        if len(ids)!=1 or model["method"]!=method:
            raise ValueError("Chọn model UVR6.")
        args.extend(["--model",model["name"]])
    return args+[str(source)]


def run_cli(exe, args, log, report):
    # ConsoleReporter emits stages, not a reliable percentage. Allow cancellation
    # even while a GPU model is loading or no new text has been written.
    stage = "UVR6 · Khởi động"
    with log.open("wb") as out, log.open("rb") as reader:
        proc = subprocess.Popen([*command(exe), *args], **process_options(exe),
                                stdout=out, stderr=subprocess.STDOUT)
        try:
            part = ""
            while proc.poll() is None:
                block = reader.read(65536).decode("utf8", "replace")
                for line in block.splitlines():
                    match = re.search(r"Model (\d+/\d+)", line)
                    if match:
                        part = match[1]+" · "
                    for token, title in (("Loading model","Nạp model"),("Running inference","Tách âm"),
                                         ("Ensembling outputs","Phối model"),("Saving ","Ghi stem")):
                        if token in line:
                            stage = "UVR6 · "+part+title
                report(10, stage)
                time.sleep(.15)
            if proc.returncode:
                reader.seek(max(0,reader.seek(0,2)-2400))
                detail = reader.read().decode("utf8","replace").strip()
                logging.warning("UVR6 exit %s: %s",proc.returncode,detail)
                last = next((s.strip() for s in reversed(detail.splitlines()) if s.strip()),"")
                raise RuntimeError(f"UVR6 · {last[:220] or proc.returncode}")
        finally:
            if proc.poll() is None:
                from .processes import stop_job
                stop_job(proc)


def stem_name(path):
    # The CLI receives a fixed input basename so parentheses in song titles
    # cannot be mistaken for a channel name.
    labels = re.findall(r"\(([^()]+)\)", path.stem)
    key = re.sub("[^a-z0-9]", "", labels[0].lower()) if labels else ""
    if not key:
        raise ValueError(NO_OUTPUT)
    return {"vocal":"vocals","instrumentals":"instrumental","hihat":"hh",
            "noreverbnoecho":"noreverb","noreverbecho":"noreverb","noecho":"noreverb",
            "backingvocals":"backing","leadvocals":"lead"}.get(key,key)


def read_stems(dest, folder, frames, report):
    import numpy as np
    import soundfile as sf
    files = sorted(dest.glob("*.wav"))
    if not files:
        raise ValueError(NO_OUTPUT)
    tracks = {}
    for i,path in enumerate(files):
        name = stem_name(path)
        if name in tracks or path.is_symlink():
            raise ValueError(NO_OUTPUT)
        with sf.SoundFile(path) as f:
            if f.samplerate != SR or f.channels not in (1,2) or not len(f) or abs(len(f)-frames)>4096:
                raise ValueError(NO_OUTPUT)
            # No clip, normalization or fade on import. Preserve peaks above 0 dBFS.
            target = separation.raw(folder, f"uvr6-{i}", (frames,2))
            offset = 0
            while offset < min(frames,len(f)):
                report(90+int(8*(i+offset/frames)/len(files)), "UVR6 · Nhập stem")
                audio = f.read(min(SR*5, frames-offset), dtype="float32", always_2d=True)
                if not len(audio) or not np.isfinite(audio).all():
                    raise ValueError(NO_OUTPUT)
                target[offset:offset+len(audio)] = audio
                offset += len(audio)
            target[offset:] = 0
            target.flush()
            tracks[name] = target
    order = ("vocals","instrumental","lead","backing","bass","drums","guitar","piano","other")
    return {k:tracks[k] for k in dict.fromkeys((*order,*tracks)) if k in tracks}


def separate(info, options, pcm, folder, report):
    if not info:
        raise ValueError(NOT_FOUND)
    exe = executable(Path(info["folder"]))
    if not exe:
        raise ValueError(NOT_FOUND)
    with tempfile.TemporaryDirectory(dir=folder, ignore_cleanup_errors=True) as work:
        source, dest = Path(work)/"mix.wav", Path(work)/"stems"
        args = arguments(info, options, source, dest)
        report(1, "UVR6 · Chuẩn bị")
        media_io.write(source, pcm, "float", lambda f: report(1+int(7*f), "UVR6 · Chuẩn bị"))
        report(9,"UVR6 · Khởi động")
        run_cli(exe,args,folder/"uvr6.log",report)
        tracks = read_stems(dest,folder,len(pcm),report)
        report(99,"Ghép các kênh")
        return tracks
