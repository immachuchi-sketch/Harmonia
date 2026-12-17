"""Compile the extension against the exact CPython interpreter used to freeze Harmonia."""
import os
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

root=Path(__file__).resolve().parents[1]
crate=root/"native"
target=Path(os.environ.get("CARGO_TARGET_DIR",crate/"target")).resolve()
env=dict(os.environ,PYO3_PYTHON=sys.executable,CARGO_TARGET_DIR=str(target))
env["PATH"]=sys.base_prefix+os.pathsep+env["PATH"]
env.setdefault("LIBCLANG_PATH",str(Path(sysconfig.get_path("purelib"))/"clang"/"native"))
env.setdefault("CARGO_BUILD_JOBS","6")
for args in (["build"],["test","--lib"]):
    subprocess.run(["cargo",*args,"--locked","--release"],cwd=crate,env=env,check=True)
dest=Path(sysconfig.get_path("platlib"))/"harmonia_core.pyd"
shutil.copyfile(target/"release"/"harmonia_core.dll",dest)
subprocess.run([sys.executable,"-c","import harmonia_core as c; print(c.Output,c.Capture,c.Grid,c.Wave)"],check=True)
