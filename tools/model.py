from pathlib import Path
import hashlib
import urllib.request

REV="9991303bba609a3b93089d13ec80d1d495083596"
HASH="2c3c1d144bfa61ad236e92e169c13535c880469a12a047d4e73451f2c059a0ec"
if __name__=="__main__":
    folder=Path(__file__).resolve().parents[1]/"model"
    folder.mkdir(exist_ok=True)
    for rel in ["LICENSE","NOTICE","basic_pitch/saved_models/icassp_2022/nmp.onnx"]:
        data=urllib.request.urlopen("https://raw.githubusercontent.com/spotify/basic-pitch/"+REV+"/"+rel,timeout=45).read()
        if rel.endswith("onnx") and hashlib.sha256(data).hexdigest()!=HASH:
            raise RuntimeError("Unexpected Basic Pitch checksum")
        (folder/Path(rel).name).write_bytes(data)
