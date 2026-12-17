"""Install pinned, hash-checked SCNet and experimental Roformer modules into the isolated UVR venv."""
from pathlib import Path
import hashlib
import sysconfig
import requests

COMMIT = "3e6b5011d1a1cd827bd755e87604b11e1d659d5c"
BASE = f"https://raw.githubusercontent.com/ZFTurbo/Music-Source-Separation-Training/{COMMIT}/models/"
FILES = {
    "scnet/scnet.py":"a024c6a6b3e5eda6da29f052076772c277183dc273f144b4feca1c565030e1ed",
    "scnet/separation.py":"4fdda9982003b795c3b5d964f998ca0bc416d7c232b813706a6088b16a1a1639",
    "bs_roformer/bs_roformer_experimental.py":"737994b5f2c203e3142a7f9779b10eec00cfc069cbbe363da9498b4823d49028",
    "bs_roformer/attend.py":"9e2bc619b93482c61bf18b807f170c5a95f94a68dc7832171b3377d8114ad661",
}

if __name__ == "__main__":
    dest = Path(sysconfig.get_paths()["purelib"])/"harmonia_xl"
    for file, sha in FILES.items():
        response = requests.get(BASE+file, timeout=40)
        response.raise_for_status()
        if hashlib.sha256(response.content).hexdigest()!=sha:
            raise RuntimeError("SHA-256 mismatch: "+file)
        fn=dest/file
        fn.parent.mkdir(exist_ok=True,parents=True)
        fn.write_bytes(response.content.replace(b"from models.bs_roformer.attend import",b"from .attend import"))
    from harmonia_xl.scnet.scnet import SCNet
    from harmonia_xl.bs_roformer.bs_roformer_experimental import BSRoformer
    print("SCNet-XL and BS-Roformer EXP ready")
