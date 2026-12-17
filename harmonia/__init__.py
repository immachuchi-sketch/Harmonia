"""Harmonia for Windows."""
from pathlib import Path
import os
import sys

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
HOME = Path(os.getenv("HARMONIA_HOME", Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Harmonia"))
MODELS = Path(os.getenv("HARMONIA_MODELS", HOME / "models"))
BUNDLED_MODEL = (Path(sys.executable).parent / "models" if getattr(sys,"frozen",False) else ROOT / "model") / "nmp.onnx"
MODEL = Path(os.getenv("HARMONIA_MODEL", MODELS / "nmp.onnx" if (MODELS / "nmp.onnx").is_file() else BUNDLED_MODEL))
GPU = Path(os.getenv("HARMONIA_GPU", HOME / "cuda" / "Scripts" / "python.exe"))
SR = 44100
FPS = 20
VERSION = "1.0.0"  # cache key retained for saved analyses
APP_VERSION = "3.0.4"
try:
    if os.getenv("HARMONIA_PYTHON_ONLY")=="1":
        raise ImportError
    import harmonia_core as core
except ImportError:
    core=None
