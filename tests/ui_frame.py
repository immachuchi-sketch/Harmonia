"""Real WebView2 caption and tint smoke test. Run python -m tests.ui_frame <scratch dir>."""
import ctypes as c
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback


def run(base):
    base.mkdir(parents=True, exist_ok=True)
    if any(base.iterdir()):
        base = Path(tempfile.mkdtemp(dir=base, prefix="qa-frame-"))
    print(base, flush=True)
    home = base / "library"
    os.environ["HARMONIA_HOME"] = str(home)
    import webview
    import main
    from harmonia import HOME
    from harmonia.native import Monitor, user
    assert HOME == home
    report = base / "ui.txt"
    done = threading.Event()

    def log(msg):
        with report.open("a", encoding="utf8") as file:
            print(msg, file=file)

    def wait(condition, label, timeout=7):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if condition():
                return
            time.sleep(.07)
        raise AssertionError(label)

    def check():
        w = webview.windows[0]
        js = w.evaluate_js

        def expect(expr, timeout=7):
            wait(lambda: js("Boolean(" + expr + ")"), expr, timeout)

        def click(selector):
            el = "document.querySelector(" + json.dumps(selector) + ")"
            expect(el + " && !" + el + ".disabled")
            js(el + ".click()")

        def change(name, value):
            js(f"""{{const el=document.getElementById('{name}');
                el.value='{value}';el.dispatchEvent(new Event('change',{{bubbles:true}}))}}""")

        def check_prefs(language, tint):
            expect(f"document.documentElement.lang==='{language}' && "
                   f"document.documentElement.dataset.glass==='{tint}' && !$('dialog').open")
            saved = json.loads((home / "interface.json").read_text(encoding="utf8"))
            assert (saved["language"], saved["glass"]) == (language, tint), saved

        def settings(language, tint):
            click("[data-act=system]")
            expect(f"$('dialog').open && $('#glass')?.value==='{tint}' && "
                   f"$('#locale')?.value==='{language}'")
            assert js("$('#glass').labels.length>0 && $('#glass').options.length===2")

        def rect():
            box = wt.RECT()
            assert user.GetWindowRect(hwnd, c.byref(box))
            return box.left, box.top, box.right, box.bottom

        def caption(language, zoom=False):
            label = ("Restore" if zoom else "Maximize") if language == "en" else (
                "Khôi phục" if zoom else "Phóng to")
            expect(f"document.documentElement.classList.contains('maximized')==={str(zoom).lower()}"
                   f" && $('[data-win=max]').getAttribute('aria-label')==='{label}'")
            expect("""$$('[data-win]').length===3 && $$('[data-win]').every(el=>{
                const r=el.getBoundingClientRect();
                return el.title && el.title===el.getAttribute('aria-label') && !el.disabled
                  && r.width>0 && r.height>0 && r.left>=0 && r.top>=0
                  && r.right<=innerWidth+1 && r.bottom<=innerHeight+1
                  && el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))
            })""")
            state = bridge.chrome("state")
            assert state["zoom"] == zoom, state
            assert state["material"] == js("document.documentElement.dataset.desktop")
            log([state, rect(), js("[innerWidth,innerHeight,devicePixelRatio]"),
                 js("$$('[data-win]').map(el=>el.title)")])

        try:
            expect("typeof d!=='undefined' && d?.chords?.length && !busy && detail?.length", 45)
            expect("$('#edges').children.length===8 && lang==='vi' && !playing")
            hwnd = wt.HWND(w.native.Handle.ToInt64())
            assert user.IsWindow(hwnd)
            assert user.GetWindowLongW(hwnd, -16) & 0xF0000 == 0xF0000
            caption("vi")
            settings("vi", "clear")
            change("glass", "smoked")
            expect("document.documentElement.dataset.glass==='smoked'")
            change("locale", "en")
            click("#accept")
            check_prefs("en", "smoked")
            caption("en")
            settings("en", "smoked")
            change("glass", "clear")
            expect("document.documentElement.dataset.glass==='clear'")
            change("locale", "vi")
            click(".buttons [data-act=close]")
            check_prefs("en", "smoked")
            settings("en", "smoked")
            change("glass", "clear")
            change("locale", "vi")
            click("#accept")
            check_prefs("vi", "clear")
            log("Tint preview, save, reopen, cancel and language changes OK")

            w.resize(940, 650)
            small = "Math.abs(innerWidth-940)<=1 && Math.abs(innerHeight-650)<=1"
            expect(small)
            caption("vi")
            expect("""['body','header','footer','#roll','#inspector'].every(k=>{
                const e=$(k);return e.clientWidth>0 && e.scrollWidth<=e.clientWidth+1
                  && e.scrollHeight<=e.clientHeight+1
            })""")
            before = rect()
            monitor = Monitor(c.sizeof(Monitor))
            assert user.GetMonitorInfoW(user.MonitorFromWindow(hwnd, 2), c.byref(monitor))
            area = monitor.work
            target = (area.left, area.top, area.right, area.bottom)
            click("[data-win=max]")
            wait(lambda: user.IsZoomed(hwnd), "Native maximize")
            caption("vi", True)
            wait(lambda: rect() == target, f"Maximized work area {target}")
            click("[data-win=max]")
            wait(lambda: not user.IsZoomed(hwnd) and rect() == before, "Restore maximized window")
            expect(small)
            caption("vi")
            click("[data-win=min]")
            wait(lambda: user.IsIconic(hwnd), "Native minimize")
            # Mimic taskbar restoration with a command to this test window only.
            assert user.PostMessageW(hwnd, 0x112, 0xF120, 0)
            wait(lambda: not user.IsIconic(hwnd) and rect() == before, "Restore minimized window")
            expect(small)
            caption("vi")
            log("Minimum size, maximize to monitor work area, minimize and both restores OK")
            # Let evaluate_js return before the caption tears down WebView2.
            js("setTimeout(()=>$('[data-win=close]').click(), 60)")
            assert w.events.closed.wait(8), "Close button did not close the app"
            wait(lambda: not user.IsWindow(hwnd), "Test HWND remained open")
            log("Closed via caption")
            log("OK")
        except Exception:
            log(traceback.format_exc())
        finally:
            done.set()
            if not w.events.closed.is_set():
                w.destroy()

    create, start = webview.create_window, webview.start
    bridge = None

    def capture_bridge(*args, **kwargs):
        nonlocal bridge
        bridge = kwargs["js_api"]
        return create(*args, **kwargs)

    webview.create_window = capture_bridge
    webview.start = lambda **kw: start(check, **kw)
    main.main()
    if not done.wait(10) or not report.read_text(encoding="utf8").endswith("OK\n"):
        raise SystemExit(1)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
