"""Isolated audio-separator and ONNX inference. Input and output are stereo float32."""
import hashlib
import json
import logging
import os
from pathlib import Path
import re
import sys
import time

import numpy as np

SR = 44100
MODELS = {
    "ht": "htdemucs_6s.yaml",
    "ft": "htdemucs_ft.yaml",
    "kim2": "melband_roformer_inst_v2.ckpt",
    "kim1": "melband_roformer_inst_v1e.ckpt",
    "bs": "model_bs_roformer_ep_317_sdr_12.9755.ckpt",
    "mel": "model_mel_band_roformer_ep_3005_sdr_11.4360.ckpt",
    "mdx": "MDX23C-8KFFT-InstVoc_HQ.ckpt",
    "onnx": "UVR-MDX-NET-Inst_HQ_3.onnx",
    "kara": "mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956.ckpt",
    "drumsep": "MDX23C-DrumSep-aufr33-jarredou.ckpt",
    "dry": "UVR-DeEcho-DeReverb.pth",
    "denoise": "UVR-DeNoise-Lite.pth",
    "bleed": "mel_band_roformer_bleed_suppressor_v1.ckpt",
}
_XL="https://github.com/ZFTurbo/Music-Source-Separation-Training/releases/download/v1.0.13/"
SPECIAL = {
 "xl":{
    "model_scnet_ep_54_sdr_9.8051.ckpt":(_XL,"fd889cc1d97619ccac59280ecc859c190cd3cc1b1557fbe3a19b1610bb67e410"),
    "config_musdb18_scnet_xl.yaml":(_XL,"0b4f3fe26d2bb62e5254799dc1b6aaf6b3c934093a0b83e1b2e8917ebe34fcbc")},
 "exp":{
    "BS_Inst_EXP_VRL.ckpt":("https://huggingface.co/pcunwa/BS-Roformer-Inst-EXP-Value-Residual/resolve/d477ee398f162f3ec410a2be29b38b0158556d98/","c035e2a102243405e45bf33faa175f62fd7118f63b62771fafdf81062b804131"),
    "BS_Inst_EXP_VRL.yaml":("https://raw.githubusercontent.com/TRvlvr/application_data/main/mdx_model_data/mdx_c_configs/","e2062203e48d5d63c5c7be8cc9c13b4491720027c5c7f97a98745c6aa5473e5e")},
}
EXTRAS = {
    "scnet": ("v0.2.1/scnet_int8_dml.onnx", "86c35a1f513de688149d5a36c16a0bb1c67c60dcdfa01563ffda7e73708676db"),
    "mega": ("v0.2.0/mvsep_mega_53.onnx", "d3b1c838303a44cffdb7358c536ec99ebf8ded1f1c34075144c413839b40101a"),
}
# Output indices in the MVSep Mega 53 waveform export, ordered by instrument.
FAMILIES = {"strings": (7, 9, 37, 47, 48), "synth": (38,), "brass": (8, 18, 43, 44, 45),
            "woodwinds": (5, 10, 17, 21, 30, 34, 50, 52)}


class Status:
    def __init__(self, folder):
        self.folder = folder
        self.last = 0

    def __call__(self, pct, message):
        while (self.folder / "pause").exists():
            time.sleep(.12)
        tmp = self.folder / "status.tmp"
        tmp.write_text(json.dumps([round(pct), message]), encoding="utf8")
        try:
            tmp.replace(self.folder / "status.json")
        except PermissionError:
            pass


def fetch(url, file, expected, report):
    import requests
    file = Path(file)
    if not file.name or Path(url.split("/")[-1]).name != file.name and file.suffix != ".json":
        raise ValueError("Model filename mismatch")
    if file.is_file():
        with file.open("rb") as f:
            if expected and hashlib.file_digest(f, "sha256").hexdigest() == expected:
                return
        if not expected and file.suffix == ".json":
            json.loads(file.read_bytes())
            return
    temp = file.with_suffix(file.suffix + "." + str(os.getpid()) + ".part")
    try:
        with requests.get(url, stream=True, timeout=(12, 90)) as response:
            response.raise_for_status()
            length = int(response.headers.get("content-length", 0))
            count = 0
            digest = hashlib.sha256()
            with temp.open("wb") as out:
                for block in response.iter_content(256 * 1024):
                    out.write(block)
                    count += len(block)
                    digest.update(block)
                    ratio = count / length if length else 0
                    if count == len(block) or time.monotonic() - report.last > .14:
                        report.last = time.monotonic()
                        size = f"{count / 1048576:.1f} MB"
                        if length:
                            size += f" · {ratio:.0%}"
                        report(3 + 32 * ratio, "Tải model · " + file.name + " · " + size)
            if expected and digest.hexdigest() != expected:
                raise RuntimeError("SHA-256 mismatch: " + file.name)
            if not expected:
                json.loads(temp.read_bytes())
            temp.replace(file)
    finally:
        temp.unlink(missing_ok=True)


def reuse(cache, linked, key, report):
    """Use a verified local UVR weight without opening the original for writing."""
    if not linked:
        return
    import shutil
    known={}
    if key not in EXTRAS:
        import audio_separator
        known=json.loads((Path(audio_separator.__file__).parent/"model-checksums.json").read_bytes())["sha256"]
    known.update({k:v[1] for k,v in SPECIAL.get(key,{}).items()})
    if key in EXTRAS:
        known[Path(EXTRAS[key][0]).name]=EXTRAS[key][1]
    for name,original in linked.items():
        if Path(name).name!=name or name not in known:
            continue
        dest=cache/name
        if dest.exists():
            continue
        report(2,"UVR · "+name)
        with open(original,"rb") as src:
            if hashlib.file_digest(src,"sha256").hexdigest()!=known[name]:
                if name.endswith(".yaml"):
                    continue
                raise RuntimeError("SHA-256 mismatch: "+name)
        try:
            dest.hardlink_to(original)
        except OSError:
            tmp=dest.with_suffix(dest.suffix+"."+str(os.getpid())+".part")
            try:
                shutil.copyfile(original,tmp)
                tmp.replace(dest)
            finally:
                tmp.unlink(missing_ok=True)


def special(key,cache,report,cuda,only):
    import torch
    import yaml
    for name,(base,sha) in SPECIAL[key].items():
        fetch(base+name,cache/name,sha,report)
    if only:
        return
    weights,config=SPECIAL[key]
    args=yaml.load((cache/config).read_bytes(),Loader=yaml.FullLoader)["model"]
    if key=="xl":
        from harmonia_xl.scnet.scnet import SCNet
        model=SCNet(**args)
    else:
        from harmonia_xl.bs_roformer.bs_roformer_experimental import BSRoformer
        model=BSRoformer(**args,use_value_residual_learning=True)
    device="cuda" if cuda else "cpu"
    model.load_state_dict(torch.load(cache/weights,map_location="cpu",weights_only=True))
    model.eval().to(device)
    def predict(x):
        buf=torch.from_numpy(x.T.copy()).unsqueeze(0).to(device)
        audio=model(buf)[0].detach().cpu().numpy()
        if key=="xl":
            return {name:y.T for name,y in zip(args["sources"],audio)}
        y=audio.reshape(2,-1).T
        y=np.pad(y,((0,max(0,len(x)-len(y))),(0,0)))[:len(x)]
        return {"instrumental":y,"vocals":x-y}
    return predict


def separator(key, cache, out, report, cuda, only=False):
    import torch
    from audio_separator.separator import Separator

    class LocalSeparator(Separator):
        def check_ffmpeg_installed(self):
            # This worker uses separate_numpy only. It never invokes the file encoders.
            return

        def download_file_if_not_exists(self, url, output_path, verify_checksum=False):
            file = Path(output_path).resolve()
            if file.parent != cache or not url.startswith("https://"):
                raise RuntimeError("Unexpected model path")
            checksum = self.get_model_checksums().get(file.name)
            if verify_checksum and not checksum:
                raise RuntimeError("Missing model checksum " + file.name)
            fetch(url, file, checksum, report)

    s = LocalSeparator(model_file_dir=str(cache), output_dir=str(out), log_level=logging.WARNING,
        normalization_threshold=1.0, use_soundfile=True,
        demucs_params={"segment_size": "Default", "shifts": 1, "overlap": .25, "segments_enabled": True},
        mdxc_params={"segment_size": 256, "override_model_segment_size": False, "batch_size": 1,
                     "overlap": None, "pitch_shift": 0})
    if not cuda:
        s.torch_device = torch.device("cpu")
        s.onnx_execution_provider = ["CPUExecutionProvider"]
    name=MODELS.get(key,key.removeprefix("file:"))
    if only:
        s.download_model_files(name)
        return
    s.load_model(model_filename=name)
    from audio_separator.separator.architectures.mdx_separator import MDXSeparator
    return raw_predictor(s, key, isinstance(s.model_instance, MDXSeparator))


def raw_predictor(separator, key, mdx_net=False):
    """Keep the same gain reference for every block, stem and cleanup pass."""
    model = separator.model_instance
    # audio-separator 0.49.1 validates a ceiling <= 1 in its file-export
    # constructor. Its NumPy path also applies that ceiling separately to
    # the input and each returned stem. Disable it on this worker's instance
    # only. A residual can exceed full scale even if its mix does not.
    model.normalization_threshold = float("inf")
    model.amplification_threshold = 0.0

    def predict(x):
        stems = separator.separate_numpy(x, sample_rate=SR)
        if mdx_net:
            # MDX-Net multiplies an already unscaled estimate by the block
            # peak. Undo just that factor and keep fixed model compensation
            # identical on the two sides of the subtraction.
            primary = stems[model.primary_stem_name]
            peak = np.max(np.abs(x))
            if peak > 0:
                primary = (primary / peak) * np.float32(model.compensate)
            else:
                primary = np.zeros_like(x)
            stems = {model.primary_stem_name: primary, model.secondary_stem_name: x - primary}
        if key=="kim1":
            stems={("instrumental" if k.lower()=="other" else k):y for k,y in stems.items()}
        return {re.sub("[^a-z0-9]", "", name.lower()): np.asarray(y, "f4") for name, y in stems.items()}
    return predict


def spectral(session, x):
    length = 475 * 1024
    buf = np.zeros((2, length), "f4")
    buf[:, :len(x)] = x.T
    if native:
        data=native.scnet_in(buf).reshape(1,4,2049,476)
    else:
        from scipy.fft import rfft,irfft
        frames=np.lib.stride_tricks.sliding_window_view(np.pad(buf,((0,0),(2048,2048)),mode="reflect"),4096,axis=1)[:,::1024]
        z=rfft(frames,norm="ortho")
        data=np.ascontiguousarray(np.stack((z.real,z.imag),1).transpose(0,1,3,2).reshape(1,4,2049,476))
    y = session.run(None, {session.get_inputs()[0].name: data})[0]
    if native:
        audio=native.scnet_out(np.ascontiguousarray(y).reshape(16*2049,476))
    else:
        re,im=y.reshape(8,2,2049,476).transpose(1,0,3,2)
        frames=irfft(re+1j*im,norm="ortho")
        audio=np.zeros((8,length+4096),"f4")
        for t in range(476):
            audio[:,t*1024:t*1024+4096]+=frames[:,t]
        audio=audio[:,2048:-2048]
        audio[:,:1024]/=3
        audio[:,1024:-1024]/=4
        audio[:,-1024:]/=3
    return dict(zip(("drums", "bass", "other", "vocals"), audio.reshape(4, 2, -1).transpose(0, 2, 1)[:, :len(x)]))


def mega(session, x):
    buf = np.zeros((1, 2, 131072), "f4")
    buf[0, :, :len(x)] = x.T
    raw = session.run(None, {session.get_inputs()[0].name: buf})
    y = np.asarray(raw, dtype="f4").reshape(53, 2, -1)[:, :, :len(x)]
    # Multiple outputs may describe the same sound. Choose the strongest estimate
    # per family per frame group, and let the residual masks bound their sum.
    return {name: y[max(indices, key=lambda i: np.mean(y[i] ** 2))].T for name, indices in FAMILIES.items()}


def onnx_predictor(key, cache, report, device):
    import onnxruntime as ort
    name, checksum = EXTRAS[key]
    path = cache / Path(name).name
    fetch("https://github.com/tucktuckg00se/intersect-stem-models/releases/download/" + name, path, checksum, report)
    settings = ort.SessionOptions()
    settings.intra_op_num_threads = 4
    settings.log_severity_level = 3
    providers = {"CUDA":["CUDAExecutionProvider"],"DirectML":["DmlExecutionProvider"]}.get(device,[]) + ["CPUExecutionProvider"]
    if device=="DirectML":
        settings.enable_mem_pattern=False
        settings.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    session = ort.InferenceSession(str(path), sess_options=settings, providers=providers)
    if providers[0] not in session.get_providers():
        raise RuntimeError(providers[0]+" unavailable")
    return lambda x: (spectral if key == "scnet" else mega)(session, x)


def process(predict, key, path, out, report):
    pcm = np.memmap(path, dtype="f4", mode="r").reshape(-1, 2)
    size = {"xl":485100,"exp":485100,"scnet": 475 * 1024, "mega": 131072}.get(key, SR * 36)
    overlap = min(size // 2, 2 * SR)
    result = {}
    start = 0
    while start < len(pcm):
        stop = min(len(pcm), start + size)
        report(start / len(pcm))
        block = np.array(pcm[start:stop], dtype="f4")
        # Supply context for very short clips, then trim to sample-accurate length.
        if key not in EXTRAS and len(block) < 3 * SR:
            block = np.pad(block, ((0, 3 * SR - len(block)), (0, 0)))
        outputs = predict(block)
        if not outputs or result and result.keys() != outputs.keys():
            raise RuntimeError("Missing model output")
        for label, signal in outputs.items():
            if not re.fullmatch("[a-z0-9]+", label) or not np.isfinite(signal).all():
                raise ValueError("Invalid neural output")
            if label not in result:
                result[label] = np.memmap(out / (label + ".raw"), "f4", "w+", shape=pcm.shape)
            z = result[label]
            n = min(stop - start, len(signal))
            z[start+n:stop] = 0
            cross = min(n, overlap) if start else 0
            if cross:
                w = np.linspace(0, 1, cross, dtype="f4")[:, None]
                z[start:start+cross] *= 1 - w
                z[start:start+cross] += signal[:cross] * w
            z[start+cross:start+n] = signal[cross:n]
        if stop == len(pcm):
            break
        start = stop - overlap
    for m in result.values():
        m.flush()
    return list(result)


native=None

def main(job):
    global native
    if job["device"] == "CPU":
        os.environ["CUDA_VISIBLE_DEVICES"] = "-1"
    os.environ.pop("AUDIO_SEPARATOR_MODEL_DIR", None)
    out, cache = Path(job["out"]), Path(job["cache"]).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    report = Status(out)
    report(1, "Khởi tạo · " + job["key"])
    from contextlib import nullcontext
    key=job["key"]
    if key in EXTRAS:
        import onnxruntime as ort
        available=ort.get_available_providers() if job["device"]!="CPU" else []
        cuda="CUDAExecutionProvider" in available
        device="CUDA" if cuda else "DirectML" if "DmlExecutionProvider" in available else "CPU"
        if cuda:
            cuda_dir=Path(ort.__file__).resolve().parent.parent/"torch"/"lib"
            if cuda_dir.is_dir():
                dll_handle=os.add_dll_directory(str(cuda_dir))
                os.environ["PATH"]=str(cuda_dir)+os.pathsep+os.environ["PATH"]
                if hasattr(ort,"preload_dlls"):
                    ort.preload_dlls(directory=str(cuda_dir))
        if job.get("core") and sys.version_info[:2]==(3,12):
            import importlib.util
            try:
                spec=importlib.util.spec_from_file_location("harmonia_core",job["core"])
                native=importlib.util.module_from_spec(spec)
                spec.loader.exec_module(native)
            except (ImportError,OSError):
                native=None
        guard=nullcontext()
    else:
        import torch
        torch.set_num_threads(min(os.cpu_count() or 4, 6))
        cuda=job["device"]!="CPU" and torch.cuda.is_available()
        if cuda and key=="onnx":
            import onnxruntime as ort
            cuda="CUDAExecutionProvider" in ort.get_available_providers()
        device="CUDA" if cuda else "CPU"
        guard=torch.no_grad()
    report(2, "Nạp model · " + key + " · " + device)
    only=not job["files"]
    reuse(cache,job.get("linked"),key,report)
    with guard:
        if key in SPECIAL:
            predict=special(key,cache,report,cuda,only)
        elif key in EXTRAS:
            if only:
                name,sha=EXTRAS[key]
                fetch("https://github.com/tucktuckg00se/intersect-stem-models/releases/download/"+name,cache/Path(name).name,sha,report)
            else:
                predict=onnx_predictor(key,cache,report,device)
        else:
            predict=separator(key,cache,out,report,cuda,only)
        results = []
        n = len(job["files"])
        for i, file in enumerate(job["files"]):
            dest = out / str(i)
            dest.mkdir(exist_ok=True)
            def progress(frac):
                report(37 + 62 * (i + frac) / n, f"{key.upper()} · {device} · {i+1}/{n}")
            results.append(process(predict, key, file, dest, progress))
    (out / "result.json").write_text(json.dumps({"device":device, "outputs":results}), encoding="utf8")


if __name__ == "__main__":
    main(json.loads(Path(sys.argv[1]).read_text(encoding="utf8")))
