"""Exercise the EXE on an isolated project. Silence only after the audio callback."""
import time
import os
import mido
import sounddevice as sd
import numpy as np

samples=[]
def muted_device(**kw):
    callback=kw.pop("callback")
    def mute(out,frames,info,status):
        callback(out,frames,info,status)
        samples.append((frames,float(np.max(abs(out))),bool(status.output_underflow),info.outputBufferDacTime))
        out.fill(0)
    return sd.OutputStream(**kw,callback=mute)

def exercise(base,w,js,click,change,expect,snap,record):
    click("#gridMode")
    js("""(()=>{let ts=0;const real=performance.now.bind(performance);
      try{
        performance.now=()=>ts;
        for(let i=0;i<4;i++){ts+=500;document.body.dispatchEvent(new KeyboardEvent('keydown',{bubbles:true,code:'KeyT'}))}
      }finally{performance.now=real}
    })()""")
    expect("d.bpm===120")
    click("#undo")
    expect("d.bpm===96")
    expect("syncMode&&$('#alignBar').checked")
    js("""window.dragGrid=(from,to,opt={})=>{
      const c=$('#timeline'),b=c.getBoundingClientRect();c.setPointerCapture=()=>{};
      for(const type of ['pointerdown','pointermove','pointerup']){
        c.dispatchEvent(new PointerEvent(type,{bubbles:true,pointerId:4,
         clientY:b.top+9,clientX:b.left+b.width*(type==='pointerdown'?from:to)/d.duration,...opt}))
      }
    };dragGrid(1.25,1.25)""")
    expect("Math.abs(pos-1.25)<.03")
    click("#anchorOne")
    expect("Math.abs(d.offset-1.25)<.03")
    before=js("d.offset")
    click('[data-ms="-10"]')
    expect(f"Math.abs(d.offset-({before}-.01))<.000001")
    click('[data-ms="1"]')
    expect(f"Math.abs(d.offset-({before}-.009))<.000001")
    js("dragGrid(1,1.3,{shiftKey:true})")
    expect("Math.abs(d.offset-1.54)<.06")
    js("dragGrid(beatToTime(16),d.offset+9.5,{altKey:true})")
    expect("Math.abs(d.bpm-101.053)<.4")
    js("bpmLabel().dispatchEvent(new MouseEvent('dblclick',{bubbles:true}))")
    expect("$('#manualBpm')&&$('dialog').open")
    change("#manualBpm",127.985)
    click("#accept")
    expect("d.bpm===127.985")
    js("bpmLabel().dispatchEvent(new WheelEvent('wheel',{deltaY:-1,shiftKey:true,bubbles:true}))")
    expect("d.bpm===127.995")
    change("#syncMeter","6/8")
    expect("d.meter==='6/8'")
    change("#syncMeter","4/4")
    expect("d.meter==='4/4'")
    js("seek(beatToTime(16));void 0")
    expect("Math.abs(timeToBeat(pos)-16)<.01")
    click("#addAnchor")
    expect("d.grid.length===2&&activeMarker===16")
    js("dragGrid(beatToTime(16),beatToTime(16)+.3)")
    expect("Math.abs(d.grid[1].bpm-d.bpm)>1")
    click("#removeAnchor")
    expect("d.grid.length===1")
    click("#undo")
    expect("d.grid.length===2")
    change("#markers","16")
    expect("activeMarker===16")
    click("#markerBpm")
    change("#manualBpm",119.876)
    click("#accept")
    expect("d.grid[1].bpm===119.876")
    expect("$('#score').textContent===tr('bar')+' 5'")
    assert js("Array.from({length:601},(_,k)=>k).every(x=>Math.abs(beatToTime(timeToBeat(x))-x)<1e-9)")
    click("#alignBar")
    expect("!d.align_bar1")
    click("#alignBar")
    expect("d.align_bar1")
    saved=js("JSON.stringify(d.grid)")
    record(saved)
    snap("sync")
    w.resize(940,650)
    time.sleep(.4)
    click("[data-act=language]")
    expect("lang==='en'")
    snap("compact")
    assert js("['#arrange','#calibrate','header','footer','.waveBar'].every(k=>$(k).scrollWidth<=$(k).clientWidth+1)")
    w.resize(1344,830)
    click("[data-act=language]")
    change("#gridSnap","bar")
    js("loop([beatToTime(16),beatToTime(20)]);void 0")
    expect("ab&&pos>=d.grid[1].time-.001")
    click("#clickBeat")
    click("#play")
    expect("d.click&&playing&&pos>ab[0]+.1")
    js("""(()=>{
      let first,last,before='',moves=0,count=0,wraps=0,prev=pos,err=0;
      const el=$('#cursor'),roll=$('#rollCursor');
      window.syncMetrics=null;
      function sample(now){
       if(first===undefined)first=now;
       if(el.style.transform!==before){
        before=el.style.transform;moves++;
        const x=new DOMMatrix(before).m41;
        const y=new DOMMatrix(roll.style.transform).m41;
        err=Math.max(err,Math.abs(x/waveW-(y-34)/(rollW-35)));
        if(pos<prev)wraps++;
        prev=pos;
       }
       if(last!==undefined)count++;
       last=now;
       if(now-first<4200)requestAnimationFrame(sample);
       else window.syncMetrics={display:1000*count/(now-first),cursor:1000*(moves-1)/(now-first),wraps,err};
      }
      requestAnimationFrame(sample);
    })()""")
    expect("window.syncMetrics!==null",10)
    metrics=js("window.syncMetrics")
    record(metrics)
    if os.getenv("STUDIO_SYNC")=="device":
        from harmonia import core
        if core:
            js("api('audioStats').then(v=>window.deviceStats=v);void 0")
            expect("window.deviceStats")
            callbacks,underflows,peak,frames=js("window.deviceStats")
        else:
            callbacks,underflows,peak,frames=len(samples),sum(x[2] for x in samples),max(x[1] for x in samples),max(x[0] for x in samples)
        record(dict(callbacks=callbacks,buffer=frames,peak=peak,underflows=underflows))
        assert peak>0 and callbacks>25
    assert metrics["wraps"]>=1 and metrics["err"]<.0001
    assert js("$('#score').textContent===tr('bar')+' 5'")
    snap("playing")
    click("#monitor")
    expect("monitoring&&playing")
    time.sleep(.4)
    click("#monitor")
    expect("!monitoring&&playing")
    click("#play")
    expect("!playing")
    click("#loopInfo")
    expect("!ab")
    click("#gridMode")
    click("[data-tab=mixer]")
    click("[data-act=stems]")
    expect("d.stems==='DSP'&&!busy",50)
    assert js("JSON.stringify(d.grid)")==saved
    js("control({seek:4.25,speed:1.25,pitch:2,gains:[1,0,0,0],playing:true});void 0")
    expect("playing&&pos>4.45")
    js("control({gains:[0,0,1,0]});void 0")
    expect("playing&&pos>5.15")
    js("control({playing:false});void 0")
    expect("!playing")
    js("api('practice');void 0")
    expect("!busy&&d.revision>1&&d.stemKeys.length===4",45)
    assert js("JSON.stringify(d.grid)")==saved
    assert js("d.align_bar1&&d.calibrated")
    path=base/"map.mid"
    w.create_file_dialog=lambda *a,**kw:str(path)
    click("#saveMidi")
    for _ in range(100):
        if path.exists():break
        time.sleep(.05)
    mid=mido.MidiFile(path)
    tick=0
    tempos=[]
    for m in mid.tracks[0]:
        tick+=m.time
        if m.type=="set_tempo":
            tempos.append((tick,m.tempo))
    assert len(tempos)==2 and tempos[1]==(16*mid.ticks_per_beat,mido.bpm2tempo(119.876))
    record(tempos)
