"""Real WebView2 producer workflows, with synthetic audio and sandboxed file dialogs."""
import os
import time
import mido
import soundfile as sf


def exercise(base,w,js,click,change,expect,snap,record):
    js("document.documentElement.dataset.glass='smoked'")
    expect("d.uvr && !busy")
    from harmonia.native import file_drop
    from System.Windows.Forms import DataFormats
    file=base/"test.mid"
    obj=file_drop(file)
    assert obj.GetDataPresent(DataFormats.FileDrop)
    assert list(obj.GetData(DataFormats.FileDrop))==[str(file)]
    record("Native CF_HDROP payload OK")
    snap("home")
    expect("!d.stemKeys.length && $('#pack').title.includes('Full Mix.mid')")
    folder=base/"no-stems"
    folder.mkdir()
    w.create_file_dialog=lambda *a,**kw:[str(folder)]
    click("#pack")
    expect("!busy&&job.task==='pack'",30)
    bare=next(folder.glob("*BPM*"))
    assert {p.name for p in bare.iterdir()}=={"Full Mix.mid","Chords.mid","Chords.txt"}
    assert len(mido.MidiFile(bare/"Full Mix.mid").tracks)==4
    record("FL Pack without stems contains just the two MIDI files and chord text")
    click("#pinTop")
    expect("$('#pinTop').classList.contains('active')")
    time.sleep(.3)
    assert w.native.TopMost
    click("#pinTop")
    click("#miniWin")
    expect("innerWidth<610")
    snap("mini")
    click("#miniWin")
    expect("innerWidth>900")
    click("[data-tempo=half]")
    expect("d.bpm===48")
    click("[data-tempo=double]")
    expect("d.bpm===96")
    js("seek(1.25);void 0")
    expect("Math.abs(pos-1.25)<.01")
    click("[data-tempo=beat]")
    expect("d.offset===1.25")
    click("#clickBeat")
    expect("d.click")
    click("#beatMenu")
    change("#tickGain",35,"input")
    expect("d.gain===.35")
    js("pop.hidePopover()")
    click("#clickBeat")
    click("#cleanMidi")
    change("#quant","8T")
    change("#scaleMode","snap")
    change("#minLength",65,"input")
    expect("d.processing.minimum===65&&d.processing.scale==='snap'&&d.processing.grid==='8T'")
    snap("tidy")
    midi=base/"chords.mid"
    w.create_file_dialog=lambda *a, **kw:str(midi)
    click('[data-clip=chords]')
    end=time.monotonic()+8
    while not midi.exists() and time.monotonic()<end:
        time.sleep(.1)
    assert {"time_signature","set_tempo","marker"}<={m.type for m in mido.MidiFile(midi)}
    js("pop.hidePopover()")
    click("[data-tab=uvr]")
    expect("$('#uvr [data-field=model]')&&uvBy('kim2')&&uvBy('ft')")
    expect("$('[data-field=format]').value==='float'")
    snap("single")
    click("[data-view=ensemble]")
    expect("uv.models.length===2")
    change("[data-field=algorithm]","min")
    js("clearFeedback()")
    snap("ensemble")
    change("[data-field=preset]","kit")
    expect("$$('[data-pick]:checked').length===6")
    change("[data-field=preset]","inst")
    expect("uv.models.join(',')==='kim2,kim1' && $('[data-field=format]').value==='float'")
    click("[data-view=catalog]")
    expect("$$('.modelRow').length>=16")
    snap("catalog")
    change("#uvSearch","Kim","input")
    expect("$$('.modelRow').length>=2")
    click("[data-act=language]")
    expect("lang==='en'")
    snap("english")
    click("[data-act=language]")
    click("[data-tab=mixer]")
    expect("$('#mixer .bedPick')")
    snap("split")
    record("Pin, mini, timing, MIDI cleanup, beat marker, presets and model discovery OK")
    if os.getenv("STUDIO_PRODUCER")=="layout":
        return
    click("[data-tab=uvr]")
    click("[data-view=single]")
    change("[data-field=model]","scnet")
    change("[data-field=format]","flac")
    click("[data-uvr=run]")
    expect("busy")
    expect("!busy&&d.stemKeys.length===4",180)
    expect("$('#uvChannel') && $$('.uvResult [data-out]').length===2")
    snap("results")
    click("[data-uvr=result]")
    expect("tab==='mixer'&&$$('.stemWave canvas').every(e=>e.dataset.rendered)")
    snap("mixer")
    i=js("d.stemKeys.indexOf('bass')")
    js(f"""(()=>{{const row=document.querySelectorAll('.track')[{i}];
        row.dispatchEvent(new PointerEvent('pointerdown',{{bubbles:true}}));row.focus()}})()""")
    expect(f"focusedStem==={i}")
    for k in ["KeyS","KeyM","KeyM"]:
        js("document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{bubbles:true,code:'"+k+"'}))")
    expect(f"solo[{i}]&&!muted[{i}]")
    audio=base/"bass.flac"
    w.create_file_dialog=lambda *a, **kw:str(audio)
    click(f'[data-stem=wav][data-id="{i}"]')
    end=time.monotonic()+10
    while not audio.exists() and time.monotonic()<end:
        time.sleep(.1)
    assert sf.info(audio).subtype=="PCM_24"
    click(f'[data-stem=clean][data-id="{i}"]')
    expect("$$('.cleanup input:checked').map(el=>el.value).join(',')==='highpass'")
    click("#accept")
    expect(f"!busy&&d.enabled.includes({i})")
    expect("$('#pack').title.includes('4 WAV') && $('#pack').title.includes('6 MIDI')")
    w.create_file_dialog=lambda *a, **kw:[str(base)]
    click("#pack")
    expect("busy",10)
    expect("!busy&&job.task==='pack'",150)
    pack=next(base.glob("*BPM*"))
    assert len(list(pack.glob("*.wav")))==4
    assert len(list(pack.glob("*.mid")))==6
    assert (pack/"Chords.txt").is_file()
    for file in pack.glob("*.mid"):
        assert {"set_tempo","time_signature"}<={m.type for m in mido.MidiFile(file)}
    js("api('practice');void 0")
    expect("d.revision>1&&!busy&&d.stemKeys.length===4&&d.enabled.length===1",40)
    record("WebView2 SCNet, stem shortcuts, FLAC 24, cleaned pack and cache reload OK")
