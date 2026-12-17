"""Run python -m tests.ui_optics <scratch dir> in the development environment.

Capture WebView2 itself, never the desktop. ui_native separately checks Windows
composition. Keep this harness out of the shipping WebView and its bridge.
"""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace

import numpy as np
from PIL import Image

from tests.ui_midi import SilentOutput, screenshot


def measure_lens(before, after, bounds):
    """Count actual light/dark reversals in a capsule's bevel and flat center."""
    x, y, width, height, viewport_w, viewport_h = bounds
    with Image.open(before) as image:
        a = np.asarray(image.convert("L"), dtype=np.float32)
    with Image.open(after) as image:
        b = np.asarray(image.convert("L"), dtype=np.float32)
    assert a.shape == b.shape
    # CapturePreviewAsync dimensions need not be CSS pixels on a HiDPI screen.
    sx, sy = a.shape[1] / viewport_w, a.shape[0] / viewport_h
    rows = slice(int(y * sy), int((y + height) * sy))
    cols = slice(int(x * sx), int((x + width) * sx))
    a, b = a[rows, cols], b[rows, cols]
    j, i = np.ogrid[rows, cols]
    radius = height / 2
    dx = abs((i + .5) / sx - x - width / 2)
    dy = abs((j + .5) / sy - y - radius)
    side = np.maximum(dx - width / 2 + radius, 0)
    depth = radius - np.hypot(side, dy)
    # Ignore the antialiased outermost pixels and any decorative 1px rim.
    bevel = (depth >= 2) & (depth < 12)
    cap = bevel & (side > 4)
    center = depth > 16
    assert np.ptp(a[center]) > 200
    light = (a < 65) & (b > 170)
    dark = (a > 190) & (b < 85)
    flip = light | dark
    delta = abs(a - b)
    return dict(bevel_flip=float(flip[bevel].mean()), cap_flip=float(flip[cap].mean()),
                center_flip=float(flip[center].mean()), brighter=float(light[bevel].mean()),
                darker=float(dark[bevel].mean()), bevel_delta=float(delta[bevel].mean()),
                center_delta=float(delta[center].mean()))


def run(base):
    base.mkdir(parents=True, exist_ok=True)
    if any(base.iterdir()):
        base = Path(tempfile.mkdtemp(dir=base, prefix="qa-optics-"))
    print(base, flush=True)
    home = base / "library"
    os.environ["HARMONIA_HOME"] = str(home)
    import webview
    import main
    from harmonia import HOME, playback
    assert HOME == home
    playback.sd = SimpleNamespace(OutputStream=SilentOutput)
    report = base / "ui.txt"

    def log(data):
        with report.open("a", encoding="utf8") as file:
            print(data, file=file)

    def check():
        window = webview.windows[0]
        js = window.evaluate_js

        def expect(expr, timeout=6):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if js("Boolean(" + expr + ")"):
                    return
                time.sleep(.06)
            raise AssertionError(expr)

        def snap(name):
            path = base / (name + ".png")
            screenshot(window, path)
            return path

        def layout():
            state = js("""(()=>{
              const bars=['body','#chrome','header','#arrange','footer','#workspace','#inspector','#roll'];
              const box=$('#chrome').getBoundingClientRect();
              return {size:[innerWidth,innerHeight],height:box.height,glass:document.documentElement.dataset.glass,
                regions:document.documentElement.dataset.desktop,
                buttons:$$('[data-win]').map(b=>b.title),
                overflow:bars.filter(k=>{const el=$(k);return !el||!el.clientWidth||!el.clientHeight||
                  el.scrollWidth-el.clientWidth>1||el.scrollHeight-el.clientHeight>1})};
            })()""")
            log(state)
            assert 36 <= state["height"] <= 40 and state["glass"] == "smoked"
            assert state["regions"] and len(state["buttons"]) == 3 and all(state["buttons"])
            assert not state["overflow"], state

        def displacement():
            # A real grid is behind a completely empty transparent pill. Pure
            # brightness changes cannot invert black and white in both directions.
            js("""(()=>{
              const scene=document.createElement('div');
              scene.id='qaGrid';
              scene.style.cssText='position:fixed;left:256px;top:176px;width:320px;height:112px;'+
                'z-index:9999;pointer-events:none;background-color:#fafafa;'+
                'background-image:repeating-linear-gradient(to bottom,#050505 0 4px,transparent 4px 11px),'+
                'repeating-linear-gradient(to right,#050505 0 4px,transparent 4px 11px)';
              const lens=document.createElement('div');
              lens.id='qaPill';
              lens.style.cssText='position:absolute;left:26px;top:30px;width:268px;height:52px;'+
                'border-radius:26px;background:transparent;pointer-events:none';
              scene.append(lens);document.body.append(scene);
            })()""")
            try:
                before = snap("grid")
                js("void window.liquidLens($('#qaPill'),{radius:26,bevel:12,scale:15,zoom:1})")
                after = snap("refracted")
                bounds = js("""(()=>{const r=$('#qaPill').getBoundingClientRect();
                    return [r.x,r.y,r.width,r.height,innerWidth,innerHeight]})()""")
                log(["Applied filter", js("getComputedStyle($('#qaPill')).backdropFilter")])
                evidence = measure_lens(before, after, bounds)
                log({k: round(v, 4) for k, v in evidence.items()})
                return evidence
            finally:
                js("$('#qaGrid')?.remove()")

        def glide(track, target):
            # Sample the very same DOM node throughout a real click transition.
            js("""((track,target)=>{
              const strip=$(track), lens=strip.querySelector('.droplet'), btn=$(target);
              if(!lens||!btn||strip.querySelectorAll('.droplet').length!==1)throw Error(track);
              const samples=[];
              const sample=()=>{const r=lens.getBoundingClientRect();samples.push([r.x+r.width/2,r.width])};
              window.qaGlide=null;
              sample();btn.click();
              const start=performance.now();
              function frame(){
                sample();
                if(performance.now()-start<600){requestAnimationFrame(frame);return}
                const end=btn.getBoundingClientRect();
                window.qaGlide={target:end.x+end.width/2,width:end.width,samples,
                  active:btn.classList.contains('active'),same:lens===strip.querySelector('.droplet')};
              }
              requestAnimationFrame(frame);
            })(""" + json.dumps(track) + "," + json.dumps(target) + ")")
            expect("window.qaGlide!=null")
            data = js("window.qaGlide")
            x, width = np.asarray(data.pop("samples")).T
            changes = len(set(np.round(x, 1)))
            log([target, data, "positions", changes, "start/end", float(x[0]), float(x[-1]),
                 "width range", float(min(width)), float(max(width))])
            assert data["active"] and data["same"]
            assert abs(x[-1] - data["target"]) < 3 and abs(x[0] - x[-1]) > 18
            assert .8 < width[-1] / data["width"] < 1.25
            assert reduced_motion or changes >= 3

        def drag(name):
            # Dispatch synthetic events inside the isolated page. Never move
            # the user's cursor, change system volume or play on real devices.
            def size():
                return js(f"""(()=>{{const r=$('#{name}Lens').getBoundingClientRect();
                      return [r.width,r.height]}})()""")

            def pointer(kind, buttons):
                js(f"""(()=>{{const el=$('#{name}'), r=el.getBoundingClientRect();
                  el.dispatchEvent(new PointerEvent('{kind}',{{bubbles:true,button:0,
                    buttons:{buttons},pointerId:13,pointerType:'mouse',isPrimary:true,
                    clientX:r.x+r.width*.52,clientY:r.y+r.height/2}}))}})()""")
            expect(f"$('#{name}Lens')")
            before = size()
            pointer("pointerdown", 1)
            try:
                snap(name)
                during = size()
            finally:
                pointer("pointerup", 0)
            time.sleep(.42)
            after = size()
            log([name, before, during, after])
            assert max(during[i] - before[i] for i in (0, 1)) > 2
            assert max(abs(after[i] - before[i]) for i in (0, 1)) < 2

        try:
            expect("typeof d!=='undefined' && d?.chords?.length && !busy && detail?.length", 45)
            expect("typeof window.liquidLens==='function' && $('#chrome') && lang==='vi' && !playing")
            reduced_motion = js("matchMedia('(prefers-reduced-motion:reduce)').matches")
            reduced_glass = js("matchMedia('(prefers-reduced-transparency:reduce)').matches")
            log(["reduced motion/transparency", reduced_motion, reduced_glass])
            snap("studio")
            layout()
            # Test lens refraction on live glass, then restore the default studio.
            if not reduced_glass:
                js("document.documentElement.dataset.glass='clear'")
                expect("document.documentElement.dataset.desktop!=='solid'")
            result = None if reduced_glass else displacement()
            js("document.documentElement.dataset.glass='smoked'")
            expect("document.documentElement.dataset.desktop==='solid'")
            glide(".tabs", "[data-tab=bars]")
            glide(".tabs", "[data-tab=roll]")
            glide(".seg", "[data-inst=Synth]")
            js("$('#scrub').value='50000';$('#scrub').dispatchEvent(new Event('input',{bubbles:true}))")
            expect("Math.abs(pos-d.duration/2)<.1")
            time.sleep(.35)
            drag("scrub")
            drag("vol")
            js("$('#speed').click()")
            expect("$('#dialPopover')?.matches(':popover-open') && $('#dialRange') && $('#dialLens')")
            snap("speed")
            js("$('#dialRange').dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true}))")
            expect("!$('#dialPopover').matches(':popover-open')")
            # Exercise the actual range-to-select bridge, including transposition.
            for key, value, condition in [
                ('speed', '.75', 'rate===.75'), ('pitch', '2', "val('pitch')==='2'"),
                ('shift', '-2', 'd.shift===-2'), ('shift', '0', 'd.shift===0')
            ]:
                js(f"$('#{key}').click()")
                expect("$('#dialPopover').matches(':popover-open')")
                js(f"""(()=>{{
                    const select=$('#{key}'), dial=$('#dialRange');
                    dial.value=[...select.options].findIndex(o=>Number(o.value)===Number('{value}'));
                    dial.dispatchEvent(new Event('input',{{bubbles:true}}));
                    $('#dialApply').click()
                }})()""")
                expect(condition + " && !pending && !$('#dialPopover').matches(':popover-open')")
            log("Speed, pitch, transpose and restore via glass slider OK")
            js("""(()=>{
              const el=$('#saveMidi'), r=el.getBoundingClientRect();
              el.dispatchEvent(new PointerEvent("pointermove",{bubbles:true,
                clientX:r.x+36,clientY:r.y+18}))
            })()""")
            if not (reduced_motion or reduced_glass):
                expect("$('#saveMidi').classList.contains('catchlight') && "
                       "$('#saveMidi').style.getPropertyValue('--mx')==='36px'")
            expect("""[...$('#edges').children].every(el=>{
              const r=el.getBoundingClientRect();
              return document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===el
            })""")
            if js("document.documentElement.classList.contains('nativeDrag')"):
                expect("getComputedStyle($('#chrome')).webkitAppRegion==='drag' && "
                       "getComputedStyle($('[data-win=max]')).webkitAppRegion==='no-drag'")
            log("Caption, resize targets and pointer sheen OK")
            window.resize(940, 650)
            expect("Math.abs(innerWidth-940)<=1 && Math.abs(innerHeight-650)<=1")
            snap("minimum")
            layout()
            if result is not None:
                assert result["cap_flip"] > .035 and min(result["brighter"], result["darker"]) > .015
                assert result["center_flip"] < .02
                assert result["bevel_delta"] > max(8, result["center_delta"] * 2)
            log("OK")
        except Exception:
            log(traceback.format_exc())
        finally:
            window.destroy()

    start = webview.start
    webview.start = lambda **kw: start(check, **kw)
    main.main()
    if not report.read_text(encoding="utf8").endswith("OK\n"):
        raise SystemExit(1)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
