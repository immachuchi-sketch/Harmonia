"""Discover supported checkpoints without importing Torch in the desktop process."""
from functools import lru_cache
from pathlib import Path
import json
import os
import re
from . import HOME
from .uvr_worker import MODELS, EXTRAS, SPECIAL

PAIRS=["vocals","instrumental"]
FOUR=["vocals","drums","bass","other"]
KIT=["kick","snare","hh","toms","crash","ride"]
SPECS={
 "bs":("vocals","BS-Roformer · Viperx 1297",PAIRS),
 "mel":("vocals","Mel-Roformer · Viperx 1143",PAIRS),
 "kim2":("instrumental","MelBand Roformer Kim · Inst V2",PAIRS),
 "kim1":("instrumental","MelBand Roformer Kim · Inst V1 (E)",PAIRS),
 "exp":("instrumental","BS-Roformer · Inst EXP",PAIRS),
 "mdx":("vocals","MDX23C · InstVoc HQ",PAIRS),
 "onnx":("instrumental","MDX-Net · Inst HQ 3",PAIRS),
 "ht":("multi","HTDemucs · 6s",FOUR+["guitar","piano"]),
 "ft":("multi","HTDemucs · ft",FOUR),
 "xl":("multi","SCNet-XL · 4 stems",FOUR),
 "scnet":("multi","SCNet · ONNX",FOUR),
 "drumsep":("drums","MDX23C · DrumSep 6",KIT),
 "kara":("kara","Mel-Band Karaoke",["lead","backing"]),
 "dry":("restore","UVR De-Echo / De-Reverb",["noreverb","reverb"]),
 "denoise":("restore","UVR De-Noise Lite",["nonoise","noise"]),
 "bleed":("restore","Mel-Band Bleed Suppressor",["clean","bleed"]),
 "mega":("multi","Mega 53 · Instrument groups",["strings","synth","brass","woodwinds"]),
}
ALIAS={
 "melband_roformer_inst_v1e.ckpt":["inst_v1e.ckpt"],
 "MDX23C-DrumSep-aufr33-jarredou.ckpt":["aufr33-jarredou_DrumSep_model_mdx23c_ep_141_sdr_10.8059.ckpt"],
}
CONFIG={
 "ht":["5c90dfd2-34c22ccb.th"],
 "ft":["04573f0d-f3cf25b2.th","92cfc3b6-ef3bcb9c.th","d12395a8-e57c48e6.th","f7e0c4bc-ba3fe64a.th"],
 "kim1":["config_melbandroformer_inst.yaml"],"kim2":["config_melbandroformer_inst_v2.yaml"],
 "bs":["model_bs_roformer_ep_317_sdr_12.9755.yaml"],"mel":["model_mel_band_roformer_ep_3005_sdr_11.4360.yaml"],
 "kara":["mel_band_roformer_karaoke_aufr33_viperx_sdr_10.1956_config.yaml"],
 "drumsep":["config_drumsep_mdx23c.yaml"],"mdx":["model_2_stem_full_band_8k.yaml"],
 "bleed":["config_mel_band_roformer_bleed_suppressor_v1.yaml"]
}

def filename(key):
    if key in SPECIAL:
        return next(iter(SPECIAL[key]))
    if key in EXTRAS:
        return Path(EXTRAS[key][0]).name
    return MODELS.get(key,key.removeprefix("file:"))

def default_folder():
    try:
        item=json.loads((HOME/"model-link.json").read_text(encoding="utf8"))
        return Path(item["folder"]) if item["folder"] else None
    except (ValueError,OSError,KeyError,TypeError):
        pass
    if os.name!="nt":
        return None
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        for op in ("", "WOW6432Node\\"):
            try:
                with winreg.OpenKey(hive,"Software\\"+op+"Microsoft\\Windows\\CurrentVersion\\Uninstall") as root:
                    for i in range(winreg.QueryInfoKey(root)[0]):
                        try:
                            with winreg.OpenKey(root,winreg.EnumKey(root,i)) as app:
                                if "Ultimate Vocal Remover" not in winreg.QueryValueEx(app,"DisplayName")[0]:
                                    continue
                                folder=Path(winreg.QueryValueEx(app,"InstallLocation")[0])/"models"
                                if folder.is_dir():
                                    return folder
                        except OSError:
                            continue
            except OSError:
                continue

def link(folder):
    if folder and not Path(folder).is_dir():
        raise ValueError("UVR · models")
    HOME.mkdir(exist_ok=True,parents=True)
    (HOME/"model-link.json").write_text(json.dumps({"folder":str(folder or "")}),encoding="utf8")

def scan(folder):
    result={}
    if folder and Path(folder).is_dir():
        for root,dirs,files in os.walk(folder):
            if len(Path(root).relative_to(folder).parts)>6:
                dirs.clear()
            for file in files:
                if file.lower().endswith((".yaml",".ckpt",".th",".onnx",".pth")):
                    result[file.lower()]=str(Path(root)/file)
    return result

@lru_cache(maxsize=2)
def metadata(runtime):
    site=runtime/"Lib/site-packages/audio_separator"
    try:
        scores=json.loads((site/"models-scores.json").read_text(encoding="utf8"))
        hashes=json.loads((site/"model-checksums.json").read_text(encoding="utf8"))["sha256"]
        return scores,hashes
    except (OSError,ValueError,KeyError):
        return {},{}

def specs(runtime, files):
    choices=SPECS.copy()
    scores,hashes=metadata(runtime)
    known={filename(k).lower() for k in choices}
    for name,meta in scores.items():
        if name.lower() in known or name not in hashes or not name.endswith((".onnx",".pth",".ckpt",".yaml")):
            continue
        title=meta.get("model_name","")
        more={"UVR-MDX-NET-Inst_HQ_4.onnx","Kim_Inst.onnx","Kim_Vocal_2.onnx","UVR-DeNoise.pth",
              "UVR_MDXNET_KARA_2.onnx","5_HP-Karaoke-UVR.pth","6_HP-Karaoke-UVR.pth"}
        if not title or "VIP" in title or (name not in more and name.lower() not in files):
            continue
        labels=[re.sub("[^a-z0-9]","",k.lower()) for k in meta.get("stems",[]) or []]
        match=re.search(r"kuielab_[ab]_(\w+)",name)
        if match:
            k=match[1]
            labels=[k,"instrumental" if k=="vocals" else "no"+k]
        group="multi" if len(labels)>2 or "drums" in labels else "restore" if re.search("echo|noise|reverb",title,re.I) else "instrumental" if "inst" in title.lower() else "vocals"
        if "kara" in name.lower():
            group="kara"
        choices["file:"+name]=(group,title.split(": ")[-1],labels or PAIRS)
    return choices

class Library:
    def __init__(self,runtime,cache,folder=None):
        self.root=default_folder() if folder is None else folder
        self.linked=scan(self.root)
        self.local=scan(cache)
        self.specs=specs(runtime,{**self.local,**self.linked})

    def files(self,key):
        if key not in self.specs:
            raise ValueError("UVR · model")
        files=list(SPECIAL[key]) if key in SPECIAL else [filename(key),*CONFIG.get(key,[])]
        result={}
        for name in files:
            if name.lower() not in self.local:
                for alt in [name,*ALIAS.get(name,[])]:
                    if alt.lower() in self.linked:
                        result[name]=self.linked[alt.lower()]
                        break
        return result

    def info(self):
        rows=[]
        for key,(group,title,labels) in self.specs.items():
            name=filename(key)
            files=self.files(key)
            needed=CONFIG[key] if key in ("ht","ft") else [name]
            status="linked" if files and all(k in files or k.lower() in self.local for k in needed) else "local" if all(k.lower() in self.local for k in needed) else ""
            rows.append(dict(key=key,group=group,name=title,outputs=labels,status=status,file=name))
        return dict(folder=str(self.root or ""),models=rows)
