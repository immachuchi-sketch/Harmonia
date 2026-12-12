"""Harmonia for Windows."""
from pathlib import Path
import os
import sys

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
HOME = Path(os.getenv("HARMONIA_HOME", Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Harmonia"))
MODEL = Path(os.getenv("HARMONIA_MODEL", ROOT / "model" / "nmp.onnx"))
GPU = Path(os.getenv("HARMONIA_GPU", HOME / "cuda" / "Scripts" / "python.exe"))
SR = 44100
FPS = 20
VERSION = "1.0.0"  # cache key retained for saved analyses
APP_VERSION = "2.2.0"
