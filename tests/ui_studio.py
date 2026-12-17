"""Exercise real WebView2 and isolated DSP stem MIDI without playing sound."""
import json
import os
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

from tests.ui_midi import read_notes, SilentOutput, screenshot


def run(base):
    if os.getenv('STUDIO_POLISH') == 'native':
        from tests.ui_native import run as native_check
        return native_check(base)
    home = base / "library"
    home.mkdir(parents=True)
    os.environ["HARMONIA_HOME"] = str(home)
    wave_db = os.getenv("STUDIO_WAVE_DB")
    if wave_db:
        import sqlite3
        import shutil
        os.environ["HARMONIA_MUTED_CHECK"] = "1"
        local = home / "library.sqlite3"
        shutil.copyfile(wave_db, local)
        with sqlite3.connect(local) as db:
            song = db.execute("SELECT id FROM songs ORDER BY changed DESC LIMIT 1").fetchone()[0]
        db.close()
        (home / "interface.json").write_text(json.dumps({"last": song, "first": False, "waveform": "color"}))
    import webview
    import main
    from harmonia import playback, HOME
    assert HOME == home
    if os.getenv("STUDIO_SYNC")=="device":
        if playback.core:
            os.environ["HARMONIA_MUTED_CHECK"]="1"
        else:
            from tests.ui_sync import muted_device
            playback.sd=SimpleNamespace(OutputStream=muted_device)
    else:
        playback.sd = SimpleNamespace(OutputStream=SilentOutput)
    report = base / "ui.txt"

    def record(value):
        with report.open("a", encoding="utf8") as log:
            print(value, file=log, flush=True)

    def check():
        w = webview.windows[0]
        js = w.evaluate_js

        def expect(condition, timeout=8):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if js("Boolean(" + condition + ")"):
                    return
                time.sleep(.08)
            raise AssertionError(condition + " / " + js("document.body.innerText.slice(-700)"))

        def click(selector):
            sel = "document.querySelector(" + json.dumps(selector) + ")"
            expect(f"{sel} && !{sel}.disabled")
            js(sel + ".click()")

        def change(selector, value, event="change"):
            js(f"""{{let el=document.querySelector({json.dumps(selector)});
                el.value={json.dumps(value)};el.dispatchEvent(new Event('{event}',{{bubbles:true}}))}}""")

        def snap(name):
            screenshot(w, base / (name + ".png"))
            record([name, js("""[innerWidth,innerHeight,...['body','footer','#roll','#inspector']
                 .map(k=>{const e=document.querySelector(k);return [e.scrollWidth-e.clientWidth,
                 e.scrollHeight-e.clientHeight]})]""")])

        def save(name, kind):
            path = base / (name + ".mid")
            w.create_file_dialog = lambda *a, **kw: str(path)
            click("#saveMidi")
            end = time.monotonic() + 10
            while not path.exists() and time.monotonic() < end:
                time.sleep(.07)
            assert path.is_file(), js("document.body.innerText.slice(-500)")
            midi, pitches = read_notes(path, kind)
            record(f"{name}.mid / SMF {midi.type} / {len(pitches)} notes")
            return midi, pitches

        def all_waves(style):
            count = {"off": 3, "color": 4, "multiband": 6}[style]
            expect(f"waveStyle==='{style}' && detail?.[0]?.length==={count} && wholeData?.[0]?.length==={count}")
            expect("$$('.stemWave canvas').length===4 && "
                   "$$('.stemWave canvas').every(c=>c.dataset.rendered===waveStyle)")
            fingerprints = js("$$('.stemWave canvas').map(c=>c.toDataURL())")
            assert len(set(fingerprints)) == 4
            assert js("getComputedStyle($('#wave')).backgroundColor==='rgba(0, 0, 0, 0)'")
            assert js("getComputedStyle($('#wave')).boxShadow==='none'")
            record([style, [len(x) for x in fingerprints]])

        try:
            expect("typeof d!=='undefined' && d?.chords.length && !busy && detail?.length", 50)
            assert js("waveStyle==='color'")
            if os.getenv("STUDIO_UVR6"):
                from tests.ui_uvr6 import exercise
                exercise(base,w,js,click,change,expect,snap,record)
                record("OK")
                return
            if wave_db:
                # Cover first open, whole-song fit, a temporary empty reply and all renderers.
                expect("d.bus===-1 && d.peaks?.length && wholeData?.[0]?.length===4")
                js("displayView([0,d.duration]);seek(Math.min(21,d.duration*.25));void 0")
                expect("!pending && span===d.duration && winKey===waveKey(-1,0,d.duration,waveW) && detail?.length")
                def coverage():
                    return js("""['timeline','navWave','overview'].map(id=>{
                        const c=document.getElementById(id),w=c.width,h=c.height;
                        const y=Math.floor(h/2+(id==='timeline'?3*h/c.clientHeight:0));
                        const a=c.getContext('2d').getImageData(0,y,w,1).data;
                        let visible=0;
                        for(let i=0;i<a.length;i+=4)
                            if(a[i+3]>125 && Math.max(a[i],a[i+1],a[i+2])>130)visible++;
                        return visible/w;
                    })""")
                js("""window.realApi=api;window.emptyReplies=0;
                    api=(cmd,p)=>cmd==='waveform' && !window.emptyReplies++ ?
                        Promise.resolve([]):window.realApi(cmd,p);void 0""")
                for style,count in (("off",3),("multiband",6),("color",4)):
                    js(f"setWaves('{style}');void 0")
                    expect(f"detail?.[0]?.length==={count} && wholeData?.[0]?.length==={count} "
                           "&& wholeData!==wavePreview() && detail.some(p=>p[0]>0)")
                    ratios = coverage()
                    record([style, ratios])
                    assert min(ratios) > .1, ratios
                    snap("wave-"+style)
                js("api=window.realApi;void 0")
                record("OK")
                return
            if os.getenv("STUDIO_SYNC"):
                from tests.ui_sync import exercise
                exercise(base,w,js,click,change,expect,snap,record)
                record("OK")
                return
            if os.getenv("STUDIO_POLISH") == "layout":
                from tests.ui_polish import exercise
                exercise(w,js,click,expect,snap,record)
                record("OK")
                return
            if os.getenv("STUDIO_PRODUCER"):
                from tests.ui_producer import exercise
                exercise(base,w,js,click,change,expect,snap,record)
                record("OK")
                return
            if os.getenv("STUDIO_PLAYLIST"):
                from tests.ui_playlist import exercise
                exercise(base, os.getenv("STUDIO_PLAYLIST"), w, js, click, change, expect, snap, record)
                record("OK")
                return
            original = js("JSON.stringify(d.chords)")
            gpu = os.getenv("STUDIO_CUDA") == "1"
            demucs = os.getenv("STUDIO_DEMUCS") == "1"
            if gpu:
                click("[data-act=system]")
                expect("$('dialog').open && $('#device')")
                change("#device","CUDA")
                click("#accept")
                expect("!$('dialog').open")
            click("[data-tab=mixer]")
            click("[data-act=demucs]" if demucs else "[data-act=stems]")
            expect("d.stems==='Hybrid Demucs' && !busy" if demucs else "d.stems==='DSP' && !busy", 120)
            all_waves("color")
            snap("stems")
            js("""(()=>{const c=$('#timeline'), b=c.getBoundingClientRect();
                 c.dispatchEvent(new PointerEvent('pointermove',{clientX:b.left+100,clientY:b.top+65}))})()""")
            expect("!$('#tip').hidden && !$('#hoverLine').hidden && $('#tip').textContent.length>0")
            assert js("['#wave','#timeline','#playedWave'].every(k=>getComputedStyle($(k)).backgroundColor==='rgba(0, 0, 0, 0)')")
            snap("hover")
            js("hideTip()")
            for style in ["off", "multiband", "color"]:
                click("[data-act=system]")
                expect("$('dialog').open && $('#waveStyle')")
                assert js("[...$('#waveStyle').options].map(x=>x.textContent)") == ["Off","Color map","Multiband"]
                change("#glass","smoked")
                change("#waveStyle",style)
                all_waves(style)
                if style=="multiband":
                    time.sleep(.3)
                    snap("settings")
                click("#accept")
                expect("!$('dialog').open")
                assert json.loads((home / "interface.json").read_text())["waveform"]==style
                time.sleep(.36)
                snap(style)
            click("[data-act=system]")
            expect("$('dialog').open")
            change("#waveStyle","off")
            click(".buttons [data-act=close]")
            all_waves("color")
            js("""(()=>{
                const c=$('.stemWave canvas'), b=c.getBoundingClientRect();
                // The generated PointerEvent is synthetic, no OS pointer is acquired.
                c.setPointerCapture=()=>{};
                c.hit=(type,x)=>c.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:4,
                    clientY:b.top+4,clientX:b.left+b.width*x}));
                c.hit('pointerdown',.35);c.hit('pointerup',.35)
            })()""")
            expect("Math.abs(pos-10.5)<.2")
            js("""(()=>{let c=$('.stemWave canvas');c.hit('pointerdown',.2);
                     c.hit('pointermove',.4);c.hit('pointerup',.4)})()""")
            expect("ab && Math.abs(ab[0]-6)<.2 && Math.abs(ab[1]-12)<.2")
            click("#loopInfo")
            expect("!ab")
            w.resize(940,650)
            time.sleep(.45)
            snap("small")
            assert js("$('#mixer').scrollHeight<=$('#mixer').clientHeight+1")
            w.resize(1360,870)
            for i in range(4):
                click("[data-tab=mixer]")
                click(f"[data-analyze='{i}']")
                expect(f"d.bus==={i} && !busy && tab==='roll' && detail?.length",60)
                expect("noteTotal>0 && d.chords.length>0 && $('#bus').value===String(d.bus)")
                record(js("[d.bus,$('#bus').selectedOptions[0].text,d.engine,midiSource,noteTotal,d.chords.length,d.melody.length]"))
                if gpu:
                    assert "CUDA" in js("d.engine")
                click("#monitor")
                expect("monitoring && playing && !pending")
                click("#play")
                expect("!playing")
                click("#monitor")
                expect("!monitoring")
                midi, pitches = save("bus-"+str(i),0)
                assert pitches and {n for n in pitches}==set(js("rollParts[0].map(n=>n.note)"))
                if i==2 and js("midiSource==='drums'"):
                    assert all(e.channel==9 for e in midi.tracks[0] if e.type=="note_on")
                if i==0:
                    time.sleep(.36)
                    snap("vocal")
                    change("#source","arrangement")
                    expect("midiSource==='arrangement'")
                    click("[data-tab=bars]")
                    snap("chords")
                    click("[data-act=language]")
                    expect("lang==='en'")
            change("#bus","-1")
            expect("d.bus===-1 && !busy && tab==='roll'")
            assert js("JSON.stringify(d.chords)") == original
            assert js("d.readyStems.join(',')==='0,1,2,3'")
            change("#bus","0")
            expect("d.bus===0 && noteTotal>0")
            click("[data-tab=mixer]")
            all_waves("color")
            snap("english")
            record("OK")
        except Exception:
            record(traceback.format_exc())
        finally:
            w.destroy()

    start=webview.start
    webview.start=lambda **kw:start(check,**kw)
    main.main()
    assert not list(home.glob("session-*/**/*.raw")), "Leaked session audio"
    if not report.read_text(encoding="utf8").endswith("OK\n"):
        raise SystemExit(1)


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
