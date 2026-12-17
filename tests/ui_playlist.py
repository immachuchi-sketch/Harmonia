"""WebView2 navigation and live UVR integration. Uses the isolated ui_studio harness."""
import os
import time
from scipy.io import wavfile
import numpy as np
import mido


def exercise(base, mode, w, js, click, change, expect, snap, record):
    js("document.documentElement.dataset.glass='smoked'")
    expect("document.documentElement.dataset.desktop==='solid'")
    assert js("Math.abs(playlist.step('6/8',120,'bar')-1.5)<1e-6")
    assert js("playlist.snap(1.1,.25,.5,10)===1.25")
    assert js("playlist.snap(1.1,.25,0,10)===1.1")
    assert js("playlist.loop(4,2).join(',')==='2,4' && playlist.loop(3,3.02)===null")
    assert js("playlist.edge(2,12,'in',4,30).join(',')==='6,6'")
    assert js("playlist.edge(2,12,'out',5,30).join(',')==='2,15'")
    assert js("""(()=>{for(let u=0;u<=1;u+=.013){
      const [x,w]=playlist.zoom(4,15,30,.625,u);
      if(Math.abs(x+w*u-(4+15*u))>.00001)return false
    }return true})()""")
    js("""$('#navigator').setPointerCapture=()=>{};window.gesture=(selector,type,u,opt={})=>{
      const c=$(selector),b=c.getBoundingClientRect();c.setPointerCapture=()=>{};
      const kind=type==='wheel'?WheelEvent:PointerEvent;
      c.dispatchEvent(new kind(type,{cancelable:true,bubbles:true,pointerId:10,
       clientX:b.left+u*b.width,clientY:b.top+8,...opt}));
    };void 0""")
    def gesture(selector, kind, x, opt="{}"):
        js(f"gesture('{selector}','{kind}',{x},{opt})")
    click("#unit")
    expect("units==='time'")
    click("#unit")
    click("#follow")
    expect("!follow")
    change("#gridSnap","beat")
    gesture("#timeline","pointerdown",.24)
    gesture("#timeline","pointerup",.24)
    expect("Math.abs(pos-pinned(7.2))<.05")
    gesture("#timeline","pointerdown",.21,"{button:2}")
    gesture("#timeline","pointermove",.41,"{buttons:2}")
    gesture("#timeline","pointerup",.41,"{button:2}")
    expect("ab&&Math.abs(ab[0]-pinned(6.3))<.05&&Math.abs(ab[1]-pinned(12.3))<.05")
    gesture("#timeline","dblclick",.3)
    expect("!ab")
    change("#gridSnap","none")
    gesture("#timeline","wheel",.4,"{ctrlKey:true,deltaY:-240}")
    expect("span<21&&left>0&&detail?.length&&Math.abs(left+span*.4-12)<.12")
    prev=js("left")
    gesture("#timeline","wheel",.4,"{shiftKey:true,deltaY:70}")
    expect(f"left>{prev}")
    gesture("#timeline","pointerdown",.4,"{button:1}")
    gesture("#timeline","pointermove",.6,"{buttons:4}")
    gesture("#timeline","pointerup",.6,"{button:1}")
    expect(f"left<{prev}")
    expect("!viewToken && detail?.length")
    record(js("[left,span,$('#navThumb').style.left,$('#navThumb').style.width]"))
    gesture("#navThumb","pointerdown",.55)
    gesture("#navigator","pointermove",.65)
    gesture("#navigator","pointerup",.65)
    record(js("[left,span]"))
    expect("left>6&&!viewToken")
    gesture("#navThumb i:last-child","pointerdown",.5)
    gesture("#navigator","pointermove",.67)
    gesture("#navigator","pointerup",.67)
    expect("span<17")
    snap("zoom")
    click("[data-act=fit]")
    click("#follow")
    expect("follow && span===d.duration")
    js("displayView([18,6]);frozenUntil=0;syncClock(3)")
    expect("left===18 && !playing")
    js("syncClock(3,true)")
    expect("left<3 && left+span>3")
    click("[data-act=fit]")
    record("Ruler, snapping, zoom, both pan gestures, follow and loop OK")
    click("[data-tab=mixer]")
    expect("$('#mixer .splitType') && d.uvr")
    change("#mixer .splitType",mode)
    change("#mixer .splitEngine","ht")
    # Exercise one complementary pair on low-VRAM hosts, keeping the full
    # instrumental separation and all playback/cleanup/export assertions.
    if os.getenv("STUDIO_PAIR"):
        pair=os.environ["STUDIO_PAIR"]
        assert pair in ("mel","bs")
        change("#mixer .vocPick",pair)
        change("#mixer .bedPick",pair)
        expect(f"$('#mixer .vocPick').value==='{pair}' && $('#mixer .bedPick').value==='{pair}'")
    snap("split")
    click("#mixer [data-stem=start]")
    expect("busy",10)
    click("[data-act=cancel]")
    expect("!busy && !d.stems",20)
    click("#mixer [data-stem=start]")
    expect("!busy && d.stems && d.stemKeys.includes('bass')",480)
    expect("$$('.stemWave canvas').every(c=>c.dataset.rendered===waveStyle)")
    record(js("[d.stems,d.stemKeys,d.skipped]"))
    assert not js("d.skipped.length")
    assert js("d.stemKeys.length") <= {"quick":4,"standard":6,"extended":12}[mode]
    assert js("Math.abs($('#wave').getBoundingClientRect().left-$('.stemWave').getBoundingClientRect().left)<1.1 && Math.abs(waveW-$('.stemWave').clientWidth)<1.1")
    i=js("d.stemKeys.indexOf('bass')")
    def selector(action):
        return f'[data-stem={action}][data-id="{i}"]'
    click(f'[data-solo="{i}"]')
    change(f'[data-level="{i}"]',74,"input")
    expect(f"solo[{i}] && Math.abs(mixState()[{i}]-.74)<.001 && !pending")
    click("#play")
    expect("playing")
    js("""(()=>{let start=performance.now(),moves=0,last='';
      window.playRate=0;
      const measure=now=>{
       const v=$('#cursor').style.transform;
       if(last!==v){moves++;last=v}
       if(now-start<2400)requestAnimationFrame(measure);
       else window.playRate=moves*1000/(now-start)
      };requestAnimationFrame(measure)})()""")
    expect("window.playRate>0",10)
    record(["Playhead updates / second",js("window.playRate")])
    click("#play")
    expect("!playing")
    snap("separated")
    def export_wav(key):
        target=base/(key+".wav")
        w.create_file_dialog=lambda *a, **kw:str(target)
        click(selector("wav"))
        end=time.monotonic()+12
        while not target.is_file() and time.monotonic()<end:
            time.sleep(.06)
        sr,a=wavfile.read(target)
        assert sr==44100 and a.shape==(44100*30,2)
        return a
    raw=export_wav("original")
    click(selector("clean"))
    expect("$('dialog').open && $$('.cleanup input').length===6")
    assert js("$('.cleanup label').offsetHeight<65")
    snap("cleanup")
    # Bass bypasses the default high-pass. Normalization is deliberately opt-in.
    expect("!$('.cleanup input[value=peak]').checked")
    click('.cleanup input[value=peak]')
    expect("$('.cleanup input[value=peak]').checked")
    if mode=="extended":
        click('.cleanup input[value=dry]')
        click('.cleanup input[value=denoise]')
    click("#accept")
    expect(f"!busy && d.enabled.includes({i})",180)
    clean=export_wav("clean")
    assert not np.array_equal(clean,raw)
    from harmonia.cleanup import true_peak
    assert abs(20*np.log10(true_peak(clean))+1)<.02
    click("#play")
    expect("playing")
    click(selector("ab"))
    expect(f"!switchingAudio&&!d.enabled.includes({i}) && playing")
    click("#play")
    expect("!playing")
    assert np.array_equal(export_wav("restored"),raw)
    click(selector("ab"))
    expect(f"!switchingAudio&&d.enabled.includes({i})")
    snap("cleaned")
    midi=base/"cleaned.mid"
    w.create_file_dialog=lambda *a, **kw:str(midi)
    click(selector("midi"))
    expect(f"d.bus==={i} && tab==='roll' && noteTotal>0 && !busy",60)
    end=time.monotonic()+12
    while not midi.is_file() and time.monotonic()<end:
        time.sleep(.08)
    file=mido.MidiFile(midi)
    pitches=[m.note for m in file.tracks[0] if m.type=="note_on" and m.velocity]
    assert pitches and set(pitches)==set(js("rollParts[0].map(n=>n.note)"))
    record(["Clean MIDI",len(pitches)])
    snap("midi")
    click("[data-tab=mixer]")
    click("[data-stem=batch]")
    click("#accept")
    expect("!busy&&d.enabled.length===d.stemKeys.length",60)
    expect(f"solo[{i}] && Math.abs(mixState()[{i}]-.74)<.001")
    snap("batch")
    record("Solo, gain, cancellation, WAV, A/B playback, MIDI and batch cleanup OK")
