"""Build a Windows one-file EXE. Build artefacts are never written into the source tree."""
from pathlib import Path
import hashlib,importlib.metadata as md,shutil,os,sys,subprocess,tempfile
from PIL import Image,ImageDraw
from model import HASH
ROOT=Path(__file__).resolve().parents[1]
build=Path(os.getenv("HARMONIA_BUILD",Path(tempfile.gettempdir())/"Harmonia-build"))
build.mkdir(parents=True,exist_ok=True)
out=Path(os.getenv("HARMONIA_DIST",Path.home()/"Downloads"/"Harmonia"))
out.mkdir(parents=True,exist_ok=True)
model=ROOT/"model"
if hashlib.sha256((model/"nmp.onnx").read_bytes()).hexdigest()!=HASH:
    raise ValueError("Unexpected Basic Pitch model")
notices=build/"licenses"
notices.mkdir(exist_ok=True)
for name in ("numpy scipy mido python-stretch miniaudio pythonnet pywebview sounddevice psutil onnxruntime cffi "
             "clr_loader bottle packaging flatbuffers coloredlogs humanfriendly protobuf pycparser typing_extensions "
             "pyreadline3 sympy mpmath").split():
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
shutil.make_archive(str(out/"ThirdParty"),"zip",notices)
logo=Image.new("RGBA",(256,256))
draw=ImageDraw.Draw(logo)
draw.rounded_rectangle((0,0,255,255),radius=50,fill="#162a49")
for i,(a,b) in enumerate([(13,20),(6,24),(10,19),(4,22),(12,17)]):
    x=38+i*45
    draw.rounded_rectangle((x-13,16+a*7,x+13,42+b*7),radius=13,fill="#96dcff")
icon=build/"harmonia.ico"
logo.save(icon,format="ICO",sizes=[(n,n) for n in (16,24,32,48,64,128,256)])
cmd=[sys.executable,"-m","PyInstaller","--noconfirm","--onefile","--windowed","--noupx",
     "--name","Harmonia","--icon",str(icon),"--specpath",str(build),"--workpath",str(build/"work"),
     "--distpath",str(out),"--collect-binaries","onnxruntime","--hidden-import","webview.platforms.edgechromium",
     "--hidden-import","webview.platforms.winforms","--hidden-import","clr","--hidden-import","pythonnet",
     "--hidden-import","_cffi_backend","--add-data",str(ROOT/"ui")+";ui","--add-data",str(model)+";model",
     "--add-data",str(out/"ThirdParty.zip")+";licenses","--add-data",str(ROOT/"harmonia"/"network.py")+";harmonia"]
cmd.extend(["--add-data",str(ROOT/"harmonia"/"transcribe.py")+";harmonia"])
if (ROOT/"harmonia"/"demix.py").exists():
    cmd.extend(["--add-data",str(ROOT/"harmonia"/"demix.py")+";harmonia"])
for package in "torch av pytest matplotlib tkinter PyQt5 PyQt6 PySide6 sympy IPython pandas PIL".split():
    cmd.extend(["--exclude-module",package])
cmd.append(str(ROOT/"main.py"))
subprocess.run(cmd,check=True,cwd=ROOT)
