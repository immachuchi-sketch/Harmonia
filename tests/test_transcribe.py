"""Synthetic audio fixtures contain neither precomputed posteriors nor chord annotations."""
import json
import pytest
from harmonia import transcribe,SR
import numpy as np

def tone(notes,duration=.48,vib=.0,g=.33,decay=.79):
    t=np.arange(round(duration*SR))/SR
    x=np.zeros(len(t))
    for n in notes:
        freq=440*2**((n-69+vib*np.sin(2*np.pi*5.1*t))/12)
        a=2*np.pi*np.cumsum(freq)/SR
        x+=np.sin(a)+.24*np.sin(a*2+.1)+.12*np.sin(a*3)+.08*np.sin(a*4)
    x*=g*np.clip(t*145,0,1)*np.clip((t[-1]-t)*73,0,1)*np.exp(-t*decay)
    return np.stack((x,x),axis=-1).astype("f")
def report(*a): pass


def test_vibrato_hum_and_noise():
    expected=[60,62,64,65,67,69,71,72]
    pcm=np.concatenate([tone([n],vib=.45) for n in expected])
    pcm+=np.random.default_rng(42).normal(scale=.006,size=pcm.shape)
    events,engine=transcribe.extract(pcm,"hum",report)
    assert engine=="YIN · CPU"
    assert [e["note"] for e in events]==expected
    for i,e in enumerate(events):
        assert abs(e["start"]-i*.48)<.075
        assert abs(e["end"]-(i+1)*.48)<.075
        assert 0<e["velocity"]<128
    assert all(a["end"]<=b["start"] for a,b in zip(events,events[1:]))
    json.dumps(events,allow_nan=False)


def test_repeated_hum_and_pauses():
    pause=tone([],.17)
    pcm=np.concatenate((pause,tone([54],g=.25),pause,tone([54],g=.05),pause))
    events,_=transcribe.extract(pcm,"hum",report)
    a,b=events
    assert a["note"]==b["note"]==54
    assert a["velocity"]>b["velocity"]
    assert b["start"]-a["end"]>.13
    assert a["start"]>.13


def test_hum_overlap_boundaries():
    # Straddle the six-second inference chunk and exercise a phase-cancelled pair.
    pcm=tone([59],6.3,vib=.4,decay=0)
    pcm[:,1]*=-1
    events,_=transcribe.extract(pcm,"hum",report)
    assert len(events)==1 and events[0]["note"]==59
    assert events[0]["end"]>6.25


def test_real_polyphonic_onnx_and_timing():
    score=[[60,64,67],[62,65,69],[59,62,67],[60,64,67]]
    pcm=np.concatenate([tone(ch,.75,g=.2) for ch in score])
    events,engine=transcribe.extract(pcm,"poly",report,"CPU")
    assert engine=="Basic Pitch · CPU"
    for i,expected in enumerate(score):
        played=[e for e in events if abs(e["start"]-i*.75)<.045]
        assert sorted(e["note"] for e in played)==expected
        assert all(abs(e["end"]-(i+1)*.75)<.065 for e in played)
    assert len(events)==12
    assert events==sorted(events,key=lambda e:e["start"])
    json.dumps(events,allow_nan=False)


def test_rearticulation_and_true_octaves():
    pcm=np.concatenate([tone(z,.75,g=.20) for z in [[60,72],[60],[55],[48]]])
    events,_=transcribe.extract(pcm,"poly",report,"CPU")
    assert sorted(e["note"] for e in events if e["start"]<.1)==[60,72]
    assert len([e for e in events if e["note"]==60])==2
    for n in {e["note"] for e in events}:
        seq=[e for e in events if e["note"]==n]
        assert all(a["end"]<=b["start"] for a,b in zip(seq,seq[1:]))


@pytest.mark.parametrize("mode",["hum","poly"])
def test_silence_and_cancellation(mode):
    pcm=tone([],.8)
    assert transcribe.extract(pcm,mode,report)[0]==[]
    class Cancelled(BaseException): pass
    def stop(*args): raise Cancelled()
    with pytest.raises(Cancelled):
        transcribe.extract(pcm,mode,stop)
