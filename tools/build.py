"""Build a Windows portable directory. Build artefacts are never written into the source tree."""
from pathlib import Path
import tomllib
import harmonia_core
import hashlib,importlib.metadata as md,shutil,os,sys,subprocess,tempfile
from PIL import Image,ImageDraw
from model import HASH
ROOT=Path(__file__).resolve().parents[1]
build=Path(os.getenv("HARMONIA_BUILD",Path(tempfile.gettempdir())/"Harmonia-build"))
build.mkdir(parents=True,exist_ok=True)
out=Path(os.getenv("HARMONIA_DIST",Path.home()/"Downloads"/"Harmonia"))
out.mkdir(parents=True,exist_ok=True)
worker="--worker" in sys.argv
stage=build/"worker-dist" if worker else out
app="HarmoniaWorker" if worker else "Harmonia"
model=ROOT/"model"
if hashlib.sha256((model/"nmp.onnx").read_bytes()).hexdigest()!=HASH:
    raise ValueError("Unexpected Basic Pitch model")
notices=build/"licenses"
notices.mkdir(exist_ok=True)
for name in ("numpy scipy mido python-stretch miniaudio pythonnet pywebview sounddevice psutil onnxruntime cffi "
             "clr_loader bottle packaging flatbuffers coloredlogs humanfriendly protobuf pycparser typing_extensions "
             "pyreadline3 sympy mpmath av soundfile PyAudioWPatch").split():
    try:
        dep=md.distribution(name)
    except md.PackageNotFoundError:
        continue
    for path in dep.files or ():
        if path.name.lower().startswith(("license","copying","thirdpartynotices")):
            file=dep.locate_file(path)
            if file.is_file():
                dest=notices/name/str(path).replace("/","-").replace("\\","-")
                dest.parent.mkdir(exist_ok=True)
                shutil.copyfile(file,dest)
for f in (ROOT/"licenses").glob("*"):
    if f.is_file():
        shutil.copyfile(f,notices/f.name)
for f in (Path(sys.base_prefix)/"LICENSE.txt",Path(sys.base_prefix)/"Lib"/"LICENSE.txt"):
    if f.exists():
        shutil.copyfile(f,notices/"Python.txt")
        break
for name in ["LICENSE","NOTICE"]:
    shutil.copyfile(model/name,notices/("BasicPitch-"+name+".txt"))
cargo=Path(os.environ.get("CARGO_HOME",Path.home()/".cargo"))/"registry"/"src"
for dep in tomllib.loads((ROOT/"native"/"Cargo.lock").read_text(encoding="utf8"))["package"]:
    if "source" not in dep:
        continue
    name=dep["name"]+"-"+dep["version"]
    for source in cargo.glob("*/"+name):
        folder=notices/"Rust"/name
        folder.mkdir(parents=True,exist_ok=True)
        for path in source.rglob("*"):
            if path.is_file() and path.name.lower().startswith(("licence","license","copying","notice","copyright")):
                shutil.copyfile(path,folder/"-".join(path.relative_to(source).parts))
        shutil.copyfile(source/"Cargo.toml",folder/"Cargo.toml")
shutil.make_archive(str(out/"ThirdParty"),"zip",notices)
logo=Image.new("RGBA",(256,256))
draw=ImageDraw.Draw(logo)
draw.rounded_rectangle((0,0,255,255),radius=50,fill="#171717")
for i,(a,b) in enumerate([(13,20),(6,24),(10,19),(4,22),(12,17)]):
    x=38+i*45
    draw.rounded_rectangle((x-13,16+a*7,x+13,42+b*7),radius=13,fill="#f9f9f9")
icon=build/"harmonia.ico"
logo.save(icon,format="ICO",sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
cmd=[sys.executable,"-m","PyInstaller","--noconfirm","--onedir","--console" if worker else "--windowed","--noupx",
     "--name",app,"--icon",str(icon),"--specpath",str(build),"--workpath",str(build/"work"),
     "--distpath",str(stage),"--collect-binaries","onnxruntime",
     "--hidden-import","clr","--hidden-import","pythonnet",
     "--hidden-import","_cffi_backend","--hidden-import","harmonia_core",
     "--add-data",str(out/"ThirdParty.zip")+";licenses","--add-data",str(ROOT/"harmonia"/"network.py")+";harmonia"]
cmd.extend(["--add-data",str(ROOT/"harmonia"/"transcribe.py")+";harmonia"])
cmd.extend(["--add-data",str(ROOT/"harmonia"/"uvr_worker.py")+";harmonia"])
if (ROOT/"harmonia"/"demix.py").exists():
    cmd.extend(["--add-data",str(ROOT/"harmonia"/"demix.py")+";harmonia"])
cmd.extend(["--collect-all","av","--collect-all","pyaudiowpatch","--collect-all","_soundfile_data"])
for package in "torch pytest _pytest hypothesis notebook matplotlib tkinter PyQt5 PyQt6 PySide6 sympy IPython pandas PIL".split():
    cmd.extend(["--exclude-module",package])
if worker:
    cmd.extend(["--exclude-module","webview",str(ROOT/"worker.py")])
else:
    cmd.extend(["--hidden-import","webview.platforms.edgechromium",
                "--hidden-import","webview.platforms.winforms",
                "--add-data",str(ROOT/"ui")+";ui",str(ROOT/"main.py")])
subprocess.run(cmd,check=True,cwd=ROOT)
dest=stage/app/"models"
dest.mkdir(exist_ok=True)
shutil.copyfile(model/"nmp.onnx",dest/"nmp.onnx")

if worker:
    shutil.copytree(stage/app,out/"worker",dirs_exist_ok=True)
