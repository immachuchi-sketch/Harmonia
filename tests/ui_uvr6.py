"""Run WebView2 against an installed UVR6 using the isolated practice track."""
import os
import time
from pathlib import Path


def exercise(base, w, js, click, change, expect, snap, record):
    def check_size():
        overflow=js("""['nav','.tabs','#uvrEngine','#uvr6','.sixFoot','.sixBrowser','.sixOptions','.sixMethods']
          .map(k=>document.querySelector(k)).map(e=>[e.className,e.scrollWidth-e.clientWidth])""")
        record(overflow)
        assert not any(extra>2 for _,extra in overflow)
    check = os.environ["STUDIO_UVR6"]
    expect("$$('[data-tab]').length===4 && !$('[data-tab=uvr6]')")
    click("[data-tab=uvr]")
    expect("!$('#uvrEngine').hidden && tab==='uvr'")
    click("#uvrEngine [data-engine=uvr6]")
    expect("$('[data-tab=uvr]').ariaPressed==='true' && $('[data-engine=uvr6]').ariaPressed==='true'")
    expect("tab==='uvr6' && $('#sixRows') && $$('[data-six-id]').length",35)
    record(js("[d.duration,document.querySelector('.sixMethods b').textContent,$$('[data-six-id]').length]"))
    expect("$$('[data-six-id]:checked').length===2 && $('#sixRun') && !$('#sixRun').disabled")
    expect("$$('[data-six-id]').slice(0,2).every(el=>el.checked)")
    check_size()
    snap("uvr6")
    click("[data-six-method=mdx]")
    change("#sixSearch","vocal","input")
    expect("$$('[data-six-id]').every(el=>el.dataset.sixId.toLowerCase().includes('vocal'))")
    snap("single")
    click("[data-six-method=ensemble]")
    change("[data-six-option=algorithm]","Max Spec/Min Spec")
    expect("!$('[data-weight]')")
    change("[data-six-option=algorithm]","Average/Average")
    change("[data-weight]","2")
    click("[data-act=language]")
    expect("lang==='en' && $('[data-weight]')?.value==='2'")
    w.resize(940,650)
    time.sleep(.35)
    check_size()
    snap("compact")
    w.resize(1360,870)
    click("[data-act=language]")
    expect("lang==='vi'")
    click("[data-tab=roll]")
    expect("$('#uvrEngine').hidden")
    time.sleep(.4)
    snap("normal")
    click("[data-tab=uvr]")
    expect("tab==='uvr6' && !$('#uvr6').hidden && $('#uvr').hidden")
    click("#uvrEngine [data-engine=uvr]")
    expect("$('#uvr [data-field=format]')")
    click("#uvrEngine [data-engine=uvr6]")
    if check=="layout":
        return
    click("#sixRun")
    expect("busy&&job.task==='uvr6Run' && job.progress===10")
    click("[data-act=cancel]")
    expect("!busy && !d.stems && !$('#sixRun').disabled",20)
    record("Cancelled before import")
    click("#sixRun")
    expect("busy && job.task==='uvr6Run'")
    expect("!busy",180)
    record(js("[d.stems,d.stemKeys,d.outputFormat,job.trace]"))
    expect("tab==='mixer' && d.stems.startsWith('UVR6') && d.outputFormat==='float' && "
           "d.stemKeys.join(',')==='vocals,instrumental' && $$('.stemWave canvas').every(c=>c.dataset.rendered)")
    snap("mixer")
    click("[data-stem=resplit]")
    expect("tab==='uvr6' && $('[data-six=export]')")
    w.create_file_dialog=lambda *args,**kw:[str(base)]
    click("[data-six=export]")
    expect("!busy && !!job.output",20)
    import numpy as np
    import soundfile as sf
    exported=Path(js("job.output"))
    waves=[exported/(name+".wav") for name in ("Vocals","Instrumental")]
    assert all(sf.info(p).subtype=="FLOAT" for p in waves)
    y=sum(sf.read(p,dtype="float32")[0] for p in waves)
    mix=np.memmap(next((base/"library"/"projects-v1").glob("*/mix.raw")),mode="r",dtype="f4").reshape(-1,2)
    assert mix.shape==y.shape
    err=float(np.max(np.abs(y-mix)))
    record(["frames",len(mix),"max error",err])
    assert err<1.e-4
    click("[data-six=mixer]")
    expect("tab==='mixer'")
    js("api('practice');void 0")
    expect("d.revision>1 && !busy && d.stems.startsWith('UVR6') && d.stemKeys.length===2",40)
    record("Restored cached UVR6 stems")
