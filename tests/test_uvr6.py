"""Offline CLI adapter contracts. Live integration uses STUDIO_UVR6=full."""
from pathlib import Path
import numpy as np
import pytest
import soundfile as sf
from harmonia import uvr6, SR


def listing():
    return uvr6.parse_catalog("""VR Arc (1):
  DeNoise  [known]
MDX-Net (3):
  Kim V2  [known]
  Kim V1  [known]
  Unknown  [needs setup]
Demucs (1):
  v4 | htdemucs_ft
Apollo (1):
  Unsupported [known]
""")


def test_installed_only():
    models=listing()
    assert len(models)==5
    assert [x["method"] for x in models]==["vr","mdx","mdx","mdx","demucs"]
    assert [x["ready"] for x in models]==[True,True,True,False,True]
    args=uvr6.arguments({"models":models},{"method":"demucs","models":[models[-1]["id"]],"cpu":True},
                        Path("A B.wav"),Path("A B"))
    assert args[args.index("--model")+1]=="v4 | htdemucs_ft"
    assert args[-1]=="A B.wav" and "--cpu" in args and "--defaults" in args
    assert "wav_type_set=32-bit Float" in args
    assert "is_limiter=false" in args and "is_normalization=false" in args


def ensemble(**kwargs):
    return dict(dict(method="ensemble",models=["MDX-Net: Kim V1","MDX-Net: Kim V2"],
                     pair="Vocals/Instrumental",algorithm="Average/Average",
                     weights={"MDX-Net: Kim V1":2}),**kwargs)


def test_weighted_and_spectral():
    def cmd(**opts):
        return uvr6.arguments(dict(models=listing()),ensemble(**opts),Path("song.wav"),Path("results"))
    assert "MDX-Net: Kim V1=2" in cmd() and cmd().count("--model")==2
    assert "--weight" not in cmd(algorithm="Max Spec/Min Spec")
    assert "--cpu" not in cmd()
    assert "Median Wave" in cmd(pair="4 Stem Ensemble",algorithm="Median Wave")


@pytest.mark.parametrize("values",[
    dict(method="mdx",models=["VR Arc: DeNoise"]),
    dict(method="mdx",models=["MDX-Net: Unknown"]),
    dict(method="mdx",models=["MDX-Net: fake"]), dict(method="other"),
    dict(models=["MDX-Net: Kim V1"]*2), dict(models=[]),dict(pair="Bad"),
    dict(algorithm="Average"),dict(weights={"MDX-Net: Kim V1":11}),
])
def test_reject_stale_or_invalid_request(values):
    with pytest.raises(ValueError):
        uvr6.arguments(dict(models=listing()),ensemble(**values),Path("song.wav"),Path("results"))


def test_float_import_with_padding(tmp_path):
    folder=tmp_path/"result"
    folder.mkdir()
    bed=np.array([[1.23,-1.03],[.18,-.18]],dtype="f4")
    sf.write(folder/"1_mix_(Instrumental).wav",bed,SR,subtype="FLOAT")
    sf.write(folder/"1_mix_(Vocals).wav",np.array([-.4,.1,.1]),SR,subtype="FLOAT")
    stems=uvr6.read_stems(folder,tmp_path,3,lambda *args:None)
    assert list(stems)==["vocals","instrumental"]
    np.testing.assert_array_equal(stems["instrumental"][:2],bed)
    np.testing.assert_array_equal(stems["instrumental"][2],[0.,0.])
    np.testing.assert_array_equal(stems["vocals"][:,0],stems["vocals"][:,1])


@pytest.mark.parametrize("rate,frames,value",[(48000,48000,.1),(SR,100,.1),(SR,SR,float("nan"))])
def test_bad_stem_rejected(tmp_path,rate,frames,value):
    sf.write(tmp_path/"1_mix_(Bass).wav",np.full((frames,2),value,"f4"),rate,subtype="FLOAT")
    with pytest.raises(ValueError):
        uvr6.read_stems(tmp_path,tmp_path,SR,lambda *a:None)


def test_no_install(tmp_path,monkeypatch):
    monkeypatch.setattr(uvr6,"HOME",tmp_path)
    monkeypatch.setattr(uvr6,"installations",lambda:iter([]))
    assert uvr6.discover() is None
    with pytest.raises(ValueError):
        uvr6.discover(tmp_path)
    assert not (tmp_path/"uvr6-install.txt").exists()
