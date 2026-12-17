"""Timing contracts at the decoded PCM, callback and FL Studio boundaries."""
from types import SimpleNamespace
import threading

import mido
import numpy as np
import pytest
import soundfile as sf

from harmonia import SR, beatgrid, clip, media_io, midi_tools, project_cache
from harmonia.beatgrid import Grid, propose
from harmonia.playback import Player, UNIT

def track(**kw):
    return dict(dict(bpm=127.985,meter="4/4",offset=.12725,duration=600,align_bar1=True,
                     tempo_markers=[dict(beat=128,bpm=139.98),dict(beat=256,bpm=111.557)]),**kw)

@pytest.mark.parametrize("meter",["4/4","3/4","6/8"])
def test_grid_10min(meter):
    g=Grid(track(meter=meter))
    for t in [*np.linspace(0,600,12001),*g.times]:
        assert abs(g.beat_to_time(g.time_to_beat(t))-t)<1e-10
    for p in g.parts:
        assert g.time_to_beat(p["time"])==p["beat"]

def test_two_point_and_local_anchor():
    d=track(tempo_markers=[])
    target=d["offset"]+256*60/139.987654
    edit=propose(d,dict(action="stretch",beat=256,position=target))
    assert abs(edit["bpm"]-139.987654)<1e-10
    g=Grid(track())
    moved=Grid(propose(track(),dict(action="stretch",beat=128,position=g.times[1]+.1)))
    assert abs(moved.times[1]-g.times[1]-.1)<1e-10
    assert abs(moved.times[2]-g.times[2])<1e-10
    with pytest.raises(ValueError):
        propose(track(),dict(action="stretch",beat=128,position=0))

@pytest.mark.parametrize("speed",[.5,1,1.25,1.75])
def test_rendered_impulse_positions(speed):
    g=Grid(track(tempo_markers=[dict(beat=4,bpm=105.55)]))
    n=round(5*SR/speed)
    frames=[round(g.beat_to_time(i)*SR/speed) for i in range(10)]
    timing=(g,.7)
    # Force the first impulse onto a split, and vary block sizes.
    cuts=sorted(set([0,n,frames[0],frames[3]+5,*range(0,n,739)]))
    y=np.concatenate([midi_tools.pulse(timing,a*speed/SR,b-a,speed)[:,0] for a,b in zip(cuts,cuts[1:])])
    np.testing.assert_array_equal(y,midi_tools.pulse(timing,0,n,speed)[:,0])
    for i,k in enumerate(frames):
        assert y[k-1]==0 and y[k]==pytest.approx((.44 if i%4 else .72)*.7)
        assert np.argmax(np.abs(y[k-10:k+10]))==10

@pytest.mark.parametrize("offset",[.125,-.125])
@pytest.mark.parametrize("aligned",[True,False])
def test_wav_midi_parity(tmp_path,offset,aligned):
    offset=round(offset*SR)/SR
    d=track(bpm=120.,duration=2.,offset=offset,align_bar1=aligned,tempo_markers=[dict(beat=2,bpm=134.567)])
    g=Grid(d)
    frames=2*SR
    pcm=np.full((frames,2),.2,dtype="f")
    point=round(g.beat_to_time(2)*SR)
    pcm[point]=.8
    before=pcm.copy()
    media_io.write(tmp_path/"a.wav",pcm,"float",grid=d)
    y,rate=sf.read(tmp_path/"a.wav")
    cut=round(offset*SR) if aligned else 0
    assert rate==SR and len(y)==frames-cut and np.argmax(y[:,0])==point-cut
    assert np.array_equal(pcm,before)
    if cut>0:
        assert y[0,0]==0 and y[87,0]==pytest.approx(.2)
    if cut<0:
        assert not y[:-cut].any()
    for parts in (1,2):
        groups=[("Piano",[(max(0,offset),.23,60,99),(g.beat_to_time(2),1.9,64,100)])]*parts
        clip.write(tmp_path/"a.mid",d,groups)
        mid=mido.MidiFile(tmp_path/"a.mid")
        now=0
        msg=[]
        for m in mid.tracks[0]:
            now+=m.time
            if m.type=="set_tempo":
                msg.append((now,m.tempo))
        assert msg[0]==(0,500000)
        assert msg[1][1]==mido.bpm2tempo(134.567)
        if aligned:
            assert msg[1][0]==2*mid.ticks_per_beat
        at=0
        for m in mid.tracks[-1]:
            at+=m.time
            if m.type=="note_on":
                if m.note==64:
                    assert at==msg[1][0]
                elif aligned and offset>0:
                    assert at==0
        elapsed=0
        for m in mid:
            elapsed+=m.time
            if m.type=="note_on" and m.note==64:
                assert abs(elapsed-(point-cut)/SR)<.0003

def test_padding_and_transient_refinement():
    bpm=127.985
    off=round(1.20753*SR)
    x=np.zeros((SR*36,2),"f")
    kicks=off+np.rint(np.arange(70)*60*SR/bpm).astype(int)
    x[kicks]=.4
    x[kicks[::4]]=1
    d=track(bpm=128.17,offset=0,duration=len(x)/SR,tempo_markers=[])
    beatgrid.refine(d,x,"drums")
    assert round(d["offset"]*SR)==off
    assert abs(d["bpm"]-bpm)<=.001
    assert beatgrid.transient(x,off/SR+.022)==off/SR
    assert beatgrid.percussion({"vocals":x*.3,"kick":x}) is x

def make_player():
    p=Player.__new__(Player)
    p.lock=threading.RLock()
    p.error=""
    pcm=np.random.default_rng(27).uniform(-.1,.1,(SR*3,2)).astype("f4")
    p.load(pcm)
    p.volume=1
    p.stems=[pcm*.5,pcm*.5]
    return p

def test_device_clock_phase_while_switching():
    p=make_player()
    p.control(dict(seek=1.,playing=True,loop=[1.,1.416]))
    p.device=SimpleNamespace(time=17+110.5/SR)
    p._produce()
    out=np.empty((400,2),"f4")
    p._output(out,400,SimpleNamespace(outputBufferDacTime=17),None)
    assert p.clock()==1+110/SR
    np.testing.assert_array_equal(out,p.pcm[SR:SR+400])
    p.control(dict(gains=[1,0]))
    p._produce()
    p._output(out,400,None,None)
    np.testing.assert_array_equal(out,p.stems[0][SR+400:SR+800])
    p.listen_to(SimpleNamespace(render=lambda a,b:p.pcm[a:b]*.3))
    p._produce()
    p._output(out,400,None,None)
    np.testing.assert_array_equal(out,p.pcm[SR+800:SR+1200]*.3)
    p.listen_to(None)
    p.control(dict(seek=1.4,playing=True,gains=[1,1]))
    p._produce()
    p._produce()
    out=np.empty((2048,2),"f4")
    p._output(out,len(out),None,None)
    idx=SR+(round(.4*SR)+np.arange(len(out)))%round(.416*SR)
    np.testing.assert_array_equal(out,p.pcm[idx])

def test_rate_and_pitch_loop_residual():
    p=make_player()
    p.control(dict(playing=True,loop=[1.,1.213],speed=1.275,pitch=3))
    p.click=(Grid(track(offset=1)),.1)
    out=np.empty((727,2),"f4")
    for i in range(47):
        p._produce()
        p._produce()
        p._output(out,len(out),None,None)
        assert p.phase==SR*UNIT+((i+1)*len(out)*1275000)%(round(.213*SR)*UNIT)

def test_project_grid(tmp_path):
    project=project_cache.Project("0"*64,tmp_path)
    d=propose(track(),dict(action="nudge",ms=-1))
    project_cache.save(project.path/"grid.json",d)
    saved=project_cache.read(project_cache.Project("0"*64,tmp_path).path/"grid.json")
    assert Grid(saved).parts==Grid(d).parts
    assert saved["calibrated"] and saved["align_bar1"]

def test_decoded_mp3_downbeat(tmp_path):
    import av
    from fractions import Fraction
    from harmonia import analysis,audio
    path=tmp_path/"beats.mp3"
    bpm=127.985
    x=np.zeros(SR*32,"f")
    off=round(.3267*SR)
    kicks=off+np.rint(np.arange(65)*60*SR/bpm).astype(int)
    for k,i in enumerate(kicks):
        t=np.arange(4500)/SR
        x[i:i+4500]=(np.cos(2*np.pi*t*100)*np.exp(-t*40))*(.8 if k%4==0 else .33)
    with av.open(str(path),"w") as container:
        stream=container.add_stream("libmp3lame",rate=SR)
        stream.layout="stereo"
        for i in range(0,len(x),1152):
            f=av.AudioFrame.from_ndarray(np.stack([x[i:i+1152]]*2),format="fltp",layout="stereo")
            f.sample_rate=SR
            f.pts=i
            f.time_base=Fraction(1,SR)
            for packet in stream.encode(f):
                container.mux(packet)
        for packet in stream.encode():
            container.mux(packet)
    y=np.concatenate(list(audio.blocks(path)))
    d=analysis.analyze(y,"Fast",lambda *_:None)
    peak=np.argmax(abs(y[:SR,0]))
    assert abs(round(d["offset"]*SR)-peak)<=2
    assert abs(d["bpm"]-bpm)<.002

def test_half_sample_at_125ms(tmp_path):
    d=track(offset=.125,duration=1,tempo_markers=[])
    grid=Grid(d)
    # 5512.5 frames at 44.1 kHz. A relative round-to-even would move the
    # onset by one frame as the output callback alternates odd/even sizes.
    p=make_player()
    p.control(dict(seek=.125))
    assert p.phase==5513*UNIT
    pcm=np.zeros((SR,2),"f")
    pcm[5513]=.75
    media_io.write(tmp_path/"trim.wav",pcm,"float",grid=d)
    y,_=sf.read(tmp_path/"trim.wav")
    assert y[0,0]==.75
    for a in (0,1,5512,5513):
        click=midi_tools.pulse((grid,.5),a/SR,5600-a,1)
        assert np.argmax(click)==5513-a
