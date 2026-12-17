"""Benchmark a fresh private library on Windows. Never capture or play user audio."""
from pathlib import Path
import sys,os,json,time,statistics,traceback,subprocess
import psutil

def memory():
    time.sleep(2)
    p=psutil.Process()
    group=[p,*p.children(recursive=True)]
    rss=private=0
    for child in group:
        try:
            snapshot=child.memory_info()
            rss+=snapshot.rss
            private+=snapshot.private
        except psutil.Error:
            pass
    ids="|".join(str(child.pid) for child in group)
    cmd=r"""$rows=(Get-Counter '\GPU Process Memory(*)\Dedicated Usage').CounterSamples
    $rows|Where-Object {$_.Path -match 'pid_(PIDLIST)_'}|ForEach-Object {"$($_.InstanceName) $($_.CookedValue)"}""".replace("PIDLIST",ids)
    rows=subprocess.check_output(["powershell","-NoProfile","-Command",cmd],creationflags=subprocess.CREATE_NO_WINDOW).decode().splitlines()
    gpu={int(r.split("_")[1]):int(r.split()[-1]) for r in rows if r.startswith("pid_")}
    return dict(private=round(private/2**20,1),rss=round(rss/2**20,1),
                parent=round(p.memory_info().rss/2**20,1),vram=round(sum(gpu.values())/2**20,1),
                mainVRAM=round(gpu.get(p.pid,0)/2**20,1),counters=len(gpu))

def waves(base,log):
    import numpy as np
    from harmonia import SR,spectrum,audio,project_cache
    import soundfile as sf
    path=base/"benchmark.wav"
    rng=np.random.default_rng(45)
    with sf.SoundFile(path,"w",samplerate=SR,channels=2,subtype="PCM_16") as f:
        for i in range(270):
            x=np.arange(SR)/SR
            y=.35*np.sin(2*np.pi*(110+i%11*25)*x)*np.exp(-3*(x%.25))
            f.write(np.column_stack([y,y*.88])+rng.normal(0,.08,(SR,2)))
    t=time.perf_counter()
    pcm=audio.decode(path,base/"bench.raw",lambda *a:None)
    log("decode_ms",round((time.perf_counter()-t)*1000,3))
    p=project_cache.Project("a"*64,base)
    def col(s,a,b):
        params=[a,b,1600,s]
        if hasattr(p,"columns"):
            return p.columns("mix",pcm,*params)
        return p.wave("mix",params,lambda:spectrum.columns(pcm,*params))
    for s in ["off","color","multiband"]:
        def timed(a,b):
            now=time.perf_counter()
            result=col(s,a,b)
            assert len(result)==1600
            return (time.perf_counter()-now)*1000
        full=timed(0,270)
        pan=[timed(i*.09,i*.09+6) for i in range(1,51)]
        cached=[timed(i*.09,i*.09+6) for i in range(1,51)]
        log(s,dict(first_ms=round(full,3),pan_ms=round(statistics.median(pan),4),cached_ms=round(statistics.median(cached),4)))

def run(base):
    base.mkdir(exist_ok=False,parents=True)
    os.environ["HARMONIA_HOME"]=str(base/"library")
    def log(key,val):
        with (base/"stats.jsonl").open("a",encoding="utf8") as f:
            print(json.dumps({key:val}),file=f)
    stress=len(sys.argv)>2 and sys.argv[2]=="stress"
    if len(sys.argv)>2 and not stress:
        return waves(base,log)
    import main,webview
    def check():
        w=webview.windows[0]
        js=w.evaluate_js
        def wait(test,timeout=120):
            until=time.monotonic()+timeout
            while time.monotonic()<until:
                if js("Boolean("+test+")"):return
                time.sleep(.07)
            raise RuntimeError(test+" "+js("document.body.innerText.slice(-250)"))
        def cpu():
            root=psutil.Process()
            value=0
            for p in [root,*root.children(recursive=True)]:
                try:
                    t=p.cpu_times()
                    value+=t.user+t.system
                except psutil.Error:pass
            return value
        try:
            wait("typeof d!=='undefined' && d?.chords?.length && !busy && detail?.length")
            if not stress:
                log("idle",memory())
            js("control({volume:0,playing:true});void 0")
            wait("playing&&pos>.1")
            if stress:
                # Count completed redraws with a 120 Hz input, independently of
                # refresh callbacks, which can be much faster on gaming panels.
                start=cpu()
                t=time.monotonic()
                js("""(()=>{
                    const original=redraw;
                    let first, draws=0, requested=0, next=0;
                    redraw=function(){original();draws++};
                    function step(now){
                        first??=now;
                        const ms=now-first;
                        if(ms>=next){
                            next=Math.floor(ms*.12+1)*1000/120;
                            requested++;
                            displayView([4+2*Math.sin(ms/500),12+5*Math.cos(ms/650)]);
                        }
                        if(ms<6000)requestAnimationFrame(step);
                        else{redraw=original;window.zoomResult={draws:draws*1000/ms,input:requested*1000/ms}}
                    }
                    requestAnimationFrame(step);
                })()""")
                wait("window.zoomResult",15)
                usage=(cpu()-start)*100/(time.monotonic()-t)/psutil.cpu_count()
                log("zoom120",dict(cpu=round(usage,2),**js("window.zoomResult")))
                js("control({playing:false});void 0")
                wait("!playing")
                return
            for label in ("play","zoom_pan"):
                start=cpu()
                t=time.monotonic()
                js("""(()=>{let first,count=0,moves=0,views=0,prev='',last=0;
                window.perfResult=null;
                function paint(now){
                 first??=now;
                 const ms=now-first;
                 if(MOVING&&ms-last>=16){
                  last=ms;views++;
                  displayView([4+2*Math.sin(ms/500),12+5*Math.cos(ms/650)]);
                 }
                 const x=$('#cursor').style.transform;
                 if(prev!==x){prev=x;moves++}
                 if(ms<4000){count++;requestAnimationFrame(paint)}
                 else window.perfResult={raf:count*1000/ms,views:views*1000/ms,needle:moves*1000/ms};
                }
                requestAnimationFrame(paint)})()""".replace("MOVING",str(label=="zoom_pan").lower()))
                wait("window.perfResult",15)
                usage=(cpu()-start)*100/(time.monotonic()-t)/psutil.cpu_count()
                log(label,dict(cpu=round(usage,2),**js("window.perfResult")))
            if js("typeof api!=='undefined'"):
                from harmonia import APP_VERSION
                if APP_VERSION!="2.6.0":
                    js("api('audioStats').then(x=>window.streamInfo=x);void 0")
                    wait("window.streamInfo!==undefined",3)
                    log("audio",js("window.streamInfo"))
            js("control({playing:false});void 0")
            wait("!playing")
            js("api('device','CUDA').then(()=>api('transcribe','poly'));void 0")
            wait("d.midi.poly?.notes.length&&!busy",180)
            log("transcribe",js("d.midi.poly.engine"))
            js("api('uvrStudio',{...sourceStamp(),view:'single',model:'scnet',format:'flac'});void 0")
            wait("!busy&&d.stemKeys?.length===4",240)
            log("split",js("d.stems"))
            log("after",memory())
        except Exception:
            log("error",traceback.format_exc())
        finally:
            w.destroy()
    start=webview.start
    webview.start=lambda **kw:start(check,**kw)
    main.main()

if __name__=="__main__":
    run(Path(sys.argv[1]).resolve())
