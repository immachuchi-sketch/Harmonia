"""Non-interactive smoke test for the Windows bundle. Uses no external audio."""
import json,logging,tempfile,time,os
from pathlib import Path
from . import HOME
def run():
    import webview
    from . import practice,audio,analysis,export,stems,ROOT,clip,transcribe
    from .service import hardware,Studio,Bridge
    import mido
    from . import core
    status={"device":hardware(),"core":"Rust" if core else "Python"}
    dest=HOME/"selfcheck.json"
    try:
        with tempfile.TemporaryDirectory(dir=HOME,ignore_cleanup_errors=True) as folder:
            path=Path(folder)
            from tests.formats import run as formats
            # Match the background thread used for Media Foundation decoding.
            from concurrent.futures import ThreadPoolExecutor
            with ThreadPoolExecutor(1) as pool:
                pool.submit(formats,path).result(timeout=45)
            status["containers"]=["mp4","webm","mkv","wav","ogg","flac","mp3","m4a"]
            import pyaudiowpatch as pa
            try:
                with pa.PyAudio() as host:
                    status["loopback"]=bool(host.get_default_wasapi_loopback().get("isLoopbackDevice"))
            except (OSError,LookupError):
                status["loopback"]=False
            practice.practice(path/"practice.wav")
            pcm=audio.decode(path/"practice.wav",path/"test.raw",lambda *a:None)
            for device in (["CPU","CUDA"] if status["device"]["cuda"] else ["CPU"]):
                d=analysis.analyze(pcm,"Balanced",lambda *a:None,device)
                status[device]=dict(engine=d["engine"],bpm=d["bpm"],names=[c["name"] for c in d["chords"]])
                notes,engine=transcribe.extract(pcm,"poly",lambda *a:None,device)
                groups=clip.select(d,{"poly":{"notes":notes}},"poly",[])
                clip.write(path/"notes.mid",d,groups)
                midi=mido.MidiFile(str(path/"notes.mid"))
                # Simultaneous notes are unordered. Compare the full on/off timeline in MIDI ticks.
                observed=[]
                tick=0
                for msg in midi.tracks[0]:
                    tick+=msg.time
                    if msg.type in ("note_on","note_off"):
                        observed.append((tick,msg.note,msg.velocity if msg.type=="note_on" else 0))
                tempo=mido.bpm2tempo(d["bpm"])
                expected=[(round(mido.second2tick(e[k],midi.ticks_per_beat,tempo)),e["note"],v)
                          for e in notes for k,v in (("start",e["velocity"]),("end",0))]
                assert midi.type==0 and sorted(observed)==sorted(expected) and len(notes)>0
                status[device].update(midiEngine=engine,midiNotes=len(notes))
                dest.write_text(json.dumps(status),encoding="utf8")
            import numpy as np
            phases=np.arange(22050)*(2*np.pi/44100)
            sample=np.concatenate([np.sin(freq*phases) for freq in (261.626,329.628,391.995)]).astype("f4")
            events,_=transcribe.extract(np.column_stack((sample,sample)),"hum",lambda *a:None)
            status["hum"]=[n["note"] for n in events]
            assert status["hum"]==[60,64,67]
            d["title"]="Harmonia"
            for k,ext in export.EXT.items():
                export.write(path/("test"+ext),d,k,list(export.TRACKS))
            status["tracks"]=len(mido.MidiFile(str(path/"test.mid")).tracks)
            if stems.installed():
                import numpy as np
                small=path/"short.raw"
                pcm[:44100*2].tofile(small)
                sample=np.memmap(small,mode="r",dtype="f4").reshape(-1,2)
                result=stems.demucs(sample,path,lambda *a:None)
                status["demucs"]=len(result)
                del sample,result
            del pcm
        studio=Studio()
        from .interface import page as render_page
        page=render_page()
        from .native import create_window
        w=create_window(studio,page,hidden=True)
        def inspect():
            try:
                for _ in range(50):
                    time.sleep(.1)
                    if w.evaluate_js("typeof version !== 'undefined' && version>=0"):
                        status["webview"]=w.evaluate_js("document.title")
                        status["uvrFormat"]=w.evaluate_js("""(()=>{
                            const box=document.createElement('div');
                            box.innerHTML=formatUV();
                            return box.querySelector('select').value;
                        })()""")
                        status["frame"]=w.evaluate_js("document.documentElement.dataset.desktop")
                        status["resizeEdges"]=w.evaluate_js("document.querySelectorAll('#edges div').length")
                        if status["resizeEdges"]!=8:
                            continue
                        break
            finally:
                w.destroy()
        webview.start(inspect,gui="edgechromium")
        studio.close()
        status["ok"]=status.get("uvrFormat")=="float" and status.get("webview")=="Harmonia" and status.get("resizeEdges")==8 and status["tracks"]==4 and "Basic Pitch" in status["CPU"]["engine"]
    except Exception as e:
        logging.exception("Self-check")
        status["error"]=str(e)
    finally:
        dest.write_text(json.dumps(status,ensure_ascii=False,indent=2),encoding="utf8")
