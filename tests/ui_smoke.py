"""Run the actual native UI and exercise non-destructive workflows in an isolated library."""
import os,time,sys,json,tempfile
from pathlib import Path
if __name__=="__main__":
    base=Path(sys.argv[1]).resolve()
    if (base/"library").exists():
        base=Path(tempfile.mkdtemp(dir=base,prefix="qa-"))
    base.mkdir(parents=True,exist_ok=True)
    os.environ["HARMONIA_HOME"]=str(base/"library")
    import webview
    import main
    original=webview.start
    create=webview.create_window
    def isolated(*args,**kw):
        return create(*args,focus=False,**kw)
    webview.create_window=isolated
    report=base/"ui.txt"
    report.write_text("",encoding="utf8")
    def record(msg):
        with report.open("a",encoding="utf8") as f:
            print(msg,file=f,flush=True)
    def capture(w,name):
        from System import Action
        from System.IO import FileStream,FileMode
        from Microsoft.Web.WebView2.Core import CoreWebView2CapturePreviewImageFormat as Fmt
        stream=FileStream(str(base/(name+".png")),FileMode.Create)
        tasks=[]
        def launch():
            tasks.append(w.native.webview.CoreWebView2.CapturePreviewAsync(Fmt.Png,stream))
        w.native.Invoke(Action(launch))
        completed=tasks[0].Wait(12000)
        stream.Close()
        if not completed or not (base/(name+".png")).stat().st_size:
            raise RuntimeError("No frame for "+name)
    def check():
        import traceback
        w=webview.windows[0]
        js=w.evaluate_js
        def expect(condition,timeout=6):
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                if js("Boolean("+condition+")"):
                    return
                time.sleep(.08)
            raise AssertionError(condition+" / "+js("JSON.stringify([tab,pos,ci,lastBar,lang,document.querySelector('#toast').textContent,document.querySelector('#formError')?.textContent])"))
        def click(sel):
            js(f'document.querySelector("{sel}").click()')
        def act(name):
            click("[data-act="+name+"]")
        def change(name,value,event="change"):
            js(f'{{let n=document.querySelector("#{name}");n.value={json.dumps(value)};n.dispatchEvent(new Event("{event}"))}}')
        def snap(name):
            time.sleep(.48)
            capture(w,name)
            record([name,js("""[innerWidth,innerHeight,...["#bars","#inspector","footer","body"].map(k=>{
                const e=document.querySelector(k);return [e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight]})]""")])
        def dialog():
            expect('document.querySelector("dialog").open')
        def close():
            click("[data-act=close]")
            expect('!document.querySelector("dialog").open')
        def submit():
            click("#accept")
            expect('!document.querySelector("dialog").open')
        try:
            expect("typeof d!=='undefined'&&d&&d.chords.length&&!busy&&detail?.length",35)
            expect("!playing&&lang==='vi'&&ci===0&&d.chords[0].name==='Cmaj7'")
            expect("tab==='roll'&&midiSource==='arrangement'&&songs[0].practice")
            snap("first")
            click("[data-tab=bars]")
            snap("start")
            change("scrub",38600,"input")
            expect("ci===4&&lastBar===4&&Math.abs(pos-11.58)<.05")
            expect("document.querySelector('.bar.now .on').dataset.chord==='4'&&document.querySelector('#current').textContent==='C'")
            snap("main")
            act("language")
            expect("lang==='en'&&document.documentElement.lang==='en'&&Math.abs(pos-11.58)<.05")
            snap("english")
            act("system")
            dialog()
            snap("settings")
            change("locale","vi")
            submit()
            expect("lang==='vi'&&lastBar===4")
            record("Language and timeline OK")
            act("edit")
            dialog()
            change("chord","Dm7","input")
            submit()
            expect("cs(ci).name==='Dm7'&&d.canUndo")
            act("language")
            expect("lang==='en'&&cs(ci).name==='Dm7'&&pos>11")
            act("undo")
            expect("cs(ci).name==='C'")
            act("next")
            expect("ci===5")
            act("prev")
            expect("ci===4")
            act("roman")
            expect("roman&&document.querySelector('.bar.now b').textContent==='I'")
            act("roman")
            act("zoomin")
            expect("span<20&&detail?.length")
            act("zoomout")
            expect("span===d.duration")
            act("zoomin")
            act("fit")
            expect("span===d.duration")
            act("loop")
            dialog()
            change("from",9.0)
            change("to",10.9)
            submit()
            expect("ab&&pos===9&&ci===3")
            snap("loop")
            click("#loopInfo")
            expect("!ab")
            act("mute")
            expect("val('vol')==='0'&&!pending")
            change("speed",.75)
            change("pitch",2)
            change("shift",2)
            expect("rate===.75&&d.shift===2")
            change("shift",0)
            expect("d.shift===0")
            act("play")
            expect("playing&&pos>10.15&&ci===4&&lastBar===4")
            act("play")
            expect("!playing")
            record("Playback, seek, pitch, transpose, loop and zoom OK")
            click("[data-tab=roll]")
            click("[data-inst=Guitar]")
            expect("document.querySelector('#diagram svg')")
            snap("roll")
            w.resize(955,670)
            time.sleep(.25)
            click("[data-tab=bars]")
            snap("guitar")
            expect("document.querySelector('#diagram text').getBoundingClientRect().height>=11")
            click("[data-inst=Synth]")
            click("[data-note]")
            act("preview")
            click("[data-inst=Piano]")
            snap("small")
            click("header [data-act=rail]")
            expect("document.body.classList.contains('railOpen')")
            change("search","xyz","input")
            expect("document.querySelector('.noSongs')")
            change("search","","input")
            expect("document.querySelector('[data-open]')")
            act("history")
            dialog()
            close()
            act("rail")
            w.resize(1360,870)
            time.sleep(.4)
            js("""window.actualSongs=songs;
                songs=Array.from({length:5000},(_,i)=>({...songs[0],id:String(i),title:'Window '+i}));
                renderList();$('#songs').scrollTop=300000;void 0""")
            expect("!!document.querySelector('[data-open=\"4999\"]')&&document.querySelectorAll('.song').length<40")
            js("songs=window.actualSongs;$('#songs').scrollTop=0;renderList();void 0")
            record("Instruments, 5000-row library, search and history OK")
            from harmonia.export import EXT
            for kind,suffix in EXT.items():
                dest=base/("check-"+kind+suffix)
                w.create_file_dialog=lambda *args,**kwargs:str(dest)
                act("export")
                dialog()
                change("kind",kind)
                submit()
                assert dest.stat().st_size>20,kind
                assert js("document.querySelector('#trackStatus').textContent")=="Saved "+dest.name
            record("All 6 export formats OK")
            act("meta")
            dialog()
            change("bpm",114)
            submit()
            expect("d.bpm===114")
            act("undo")
            expect("d.bpm===96")
            act("tools")
            dialog()
            act("section")
            change("label","Bridge")
            submit()
            expect("d.sections.some(s=>s.label==='Bridge')")
            act("undo")
            expect("!d.sections.some(s=>s.label==='Bridge')")
            click("[data-tab=mixer]")
            act("stems")
            expect("d.stems==='DSP'&&!busy",45)
            click("[data-solo]")
            click("[data-mute]")
            expect("solo[0]&&muted[0]&&!pending")
            snap("mixer")
            js("""window.actualStems=d.stemKeys;
                d.stemKeys=Array.from({length:30},(_,i)=>window.actualStems[i%4]);
                mixer();$('#mixer').scrollTop=2000;void 0""")
            expect("!!document.querySelector('[data-channel=\"29\"]')&&document.querySelectorAll('.track').length<20")
            js("d.stemKeys=window.actualStems;mixer();$('#mixer').scrollTop=0;void 0")
            expect("document.querySelectorAll('.track').length===4")
            act("refine")
            dialog()
            submit()
            expect("d.engine.startsWith('DSP')&&!busy",45)
            act("undo")
            expect("!d.engine.startsWith('DSP')")
            record("Metadata, stems, refine, undo OK")
            change("mode","Fast")
            expect("!document.querySelector('#switch').hidden")
            act("switch")
            expect("d.mode==='Fast'&&!busy",30)
            change("mode","Balanced")
            expect("!document.querySelector('#switch').hidden")
            act("switch")
            expect("d.mode==='Balanced'&&!busy",30)
            assert json.loads((base/"library"/"interface.json").read_text())["language"]=="en"
            change("scrub",38000,"input")
            expect("ci===4&&pos>11")
            act("edit")
            dialog()
            act("split")
            expect("d.chords.length===13")
            act("prev")
            expect("ci===4")
            act("edit")
            dialog()
            act("merge")
            expect("d.chords.length===12")
            for op in ("beat","bar","reset"):
                prev=js("version")
                act("tools")
                dialog()
                act(op)
                expect(f"version>{prev}&&!document.querySelector('dialog').open")
                act("undo")
                expect(f"version>{prev+1}")
            click("[data-tab=bars]")
            click("[data-suggest]")
            dialog()
            submit()
            expect("d.canUndo")
            act("undo")
            expect("cs(ci).name==='C'")
            record("Split, merge, quantize, restore and suggestions OK")
            original=base/"library"/"practice"/"Mưa qua hiên.wav"
            w.create_file_dialog=lambda *args,**kwargs:[str(original)]
            act("file")
            expect("d.revision>3&&!busy",20)
            click("[data-del]")
            dialog()
            submit()
            expect("!d&&!songs.length")
            expect("document.querySelector('#trackStatus').hidden&&document.querySelector('#toast').hidden")
            assert original.exists()
            snap("empty")
            act("practice")
            expect("d?.chords?.length===12&&!busy",30)
            expect("lang==='en'")
            record("Local file open, removal and practice reload OK")
            record("OK")
        except Exception:
            record(traceback.format_exc())
        finally:
            w.destroy()
    def launch(**kw):
        original(check,**kw)
    webview.start=launch
    main.main()
    if not report.read_text(encoding="utf8").endswith("OK\n"):
        raise SystemExit(1)
