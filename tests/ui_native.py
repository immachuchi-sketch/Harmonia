"""Windows compositor test. Run python -m tests.ui_native <empty scratch dir>.

Measure an actual DWM frame over a separate, opaque test window. Switching
the two halves of that window must flip the colour transmitted by the app.
Only the rectangle covered by *both* test windows is eligible for capture.
"""
import ctypes as c
from ctypes import wintypes as wt
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace

import numpy as np

from tests.ui_midi import RATE, SilentOutput, VirtualMic


def scenery():
    """Synthetic low-frequency landscape for the test window alone."""
    y, x = np.mgrid[:300, :480] / np.array([300, 480])[:, None, None]
    sky = np.full((*x.shape, 3), [35., 44., 64.])
    for u, v, w, h, tint in [
        (.02, .05, .28, .44, (34, 87, 65)),
        (.53, .07, .21, .28, (38, 73, 125)),
        (.94, .16, .26, .36, (132, 68, 80)),
        (.75, .56, .21, .12, (85, 32, 36)),
    ]:
        sky += np.exp(-((x - u) / w)**2 - ((y - v) / h)**2)[..., None] * tint
    for crest, tilt, tint in [
        (.51, .16, (42, 59, 84)), (.67, -.20, (24, 52, 65)), (.87, .13, (15, 39, 53)),
    ]:
        line = crest + tilt * (x - .5) + .05 * np.sin(17 * x + crest * 16)
        weight = (.5 + .5 * np.tanh((y - line) / .035))[..., None]
        sky = sky * (1 - weight) + weight * tint
    sky += np.exp(-((x - .92) / .29)**2 - ((y - .82) / .27)**2)[..., None] * (112, 25, 30)
    return sky.clip(0, 255).astype('u1')


class Stage:
    """All Form and GDI+ operations are performed on the app's UI thread."""

    def __init__(self, form):
        from System.Drawing import Rectangle
        from System.Windows.Forms import Form, FormBorderStyle, FormStartPosition, ImageLayout, Screen
        self.app = form
        self.user = c.WinDLL('user32')
        self.dwm = c.WinDLL('dwmapi')
        self.user.GetWindow.restype = wt.HWND
        self.user.GetWindow.argtypes = [wt.HWND, wt.UINT]
        self.user.SetWindowPos.argtypes = [wt.HWND, wt.HWND, c.c_int, c.c_int, c.c_int, c.c_int, wt.UINT]
        area = Screen.FromControl(form).WorkingArea
        width, height = min(form.Width, area.Width), min(form.Height, area.Height)
        form.Bounds = Rectangle(area.Left + min(64, (area.Width - width) // 2),
                                area.Top + min(64, (area.Height - height) // 2), width, height)
        plate = self.plate = Form()
        plate.ShowInTaskbar = False
        plate.FormBorderStyle = getattr(FormBorderStyle, 'None')
        plate.StartPosition = FormStartPosition.Manual
        plate.BackgroundImageLayout = ImageLayout.Stretch
        plate.Bounds = Rectangle(form.Left - 128, form.Top - 128, form.Width + 256, form.Height + 256)
        plate.TopMost = True
        plate.Show()
        self.hwnd = form.Handle.ToInt64()
        self.back = plate.Handle.ToInt64()
        # HWND_TOPMOST, SWP_NOSIZE | SWP_NOMOVE. Both HWNDs belong to this test.
        if not self.user.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 3):
            raise RuntimeError('Could not raise test window')
        form.TopMost = True
        form.BringToFront()
        form.Activate()
        self.user.SetWindowPos(self.back, self.hwnd, 0, 0, 0, 0, 0x13)

    def backdrop(self, index):
        from System.Drawing import Bitmap, Color, Graphics, Rectangle, SolidBrush
        from System.Drawing.Imaging import PixelFormat, ImageLockMode
        plate = self.plate
        if index in (0, 1, 3):
            colors = [Color.FromArgb(238, 43, 32), Color.FromArgb(27, 46, 241)]
            if index == 3:
                colors = [Color.White, Color.White]
                index = 0
            bmp = Bitmap(plate.Width, plate.Height)
            g = Graphics.FromImage(bmp)
            brush = SolidBrush(colors[1 - index])
            g.Clear(colors[index])
            g.FillRectangle(brush, bmp.Width // 2, 0, bmp.Width, bmp.Height)
            brush.Dispose()
            g.Dispose()
        else:
            bgr = np.ascontiguousarray(scenery()[:, :, ::-1])
            h, w, _ = bgr.shape
            fmt = PixelFormat.Format24bppRgb
            bmp = Bitmap(w, h, fmt)
            data = bmp.LockBits(Rectangle(0, 0, w, h), ImageLockMode.WriteOnly, fmt)
            try:
                assert data.Stride == w * 3
                c.memmove(data.Scan0.ToInt64(), bgr.ctypes.data, bgr.nbytes)
            finally:
                bmp.UnlockBits(data)
        old = plate.BackgroundImage
        plate.BackgroundImage = bmp
        plate.Refresh()
        if old is not None:
            old.Dispose()

    def guard(self, bounds):
        """Fail closed if any other visible window intersects the capture area."""
        if not (self.app.Visible and self.plate.Visible and self.app.Bounds.Equals(bounds)
                and self.plate.Bounds.Contains(bounds)):
            raise RuntimeError('A test window moved or was hidden')
        self.user.WindowFromPoint.argtypes = [wt.POINT]
        self.user.WindowFromPoint.restype = wt.HWND
        self.user.GetAncestor.argtypes = [wt.HWND, wt.UINT]
        self.user.GetAncestor.restype = wt.HWND
        for y in range(bounds.Top+14, bounds.Bottom-9, 52):
            for x in range(bounds.Left+14, bounds.Right-9, 52):
                hit = self.user.WindowFromPoint(wt.POINT(x, y))
                if self.user.GetAncestor(hit, 2) != self.hwnd:
                    raise RuntimeError(f'Test pixels are covered by another surface at {x-bounds.Left}, {y-bounds.Top} (backdrop={self.user.GetAncestor(hit, 2) == self.back})')
        seen = False
        hwnd = self.back
        while hwnd := self.user.GetWindow(hwnd, 3):  # GW_HWNDPREV
            if hwnd == self.hwnd:
                seen = True
                continue
            handle = wt.HWND(hwnd)
            if not self.user.IsWindowVisible(handle) or self.user.IsIconic(handle):
                continue
            cloaked = wt.DWORD()
            self.dwm.DwmGetWindowAttribute(handle, 14, c.byref(cloaked), 4)
            if cloaked.value:
                continue
            rect = wt.RECT()
            if not self.user.GetWindowRect(handle, c.byref(rect)):
                raise RuntimeError('Unable to verify screenshot isolation')
            if (min(rect.right, bounds.Right) > max(rect.left, bounds.Left)
                    and min(rect.bottom, bounds.Bottom) > max(rect.top, bounds.Top)):
                raise RuntimeError('Test window is occluded. No screenshot saved.')
        if not seen:
            raise RuntimeError('Application is behind the backdrop')

    def grips(self):
        """Check real HWND ownership of the eight mouse targets."""
        b = self.app.Bounds
        self.guard(b)
        self.user.SendMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        actual = []
        for y in [b.Top+3, b.Top+b.Height//2, b.Bottom-4]:
            for x in [b.Left+3, b.Left+b.Width//2, b.Right-4]:
                if x == b.Left+b.Width//2 and y == b.Top+b.Height//2:
                    continue
                hit = self.user.WindowFromPoint(wt.POINT(x, y))
                assert hit == self.hwnd, 'WebView should leave the resize border to the form'
                point = (x & 65535) | ((y & 65535) << 16)
                actual.append(self.user.SendMessageW(hit, 0x84, 0, point))
        assert actual == [13, 12, 14, 10, 11, 16, 15, 17], actual
        return actual

    def capture(self, path):
        from System.Drawing import Bitmap, Graphics, Rectangle
        from System.Drawing.Imaging import ImageFormat, ImageLockMode, PixelFormat
        bounds = self.app.Bounds
        w, h = bounds.Width, bounds.Height
        fmt = PixelFormat.Format32bppRgb
        bmp = Bitmap(w, h, fmt)
        try:
            self.dwm.DwmFlush()
            self.guard(bounds)
            g = Graphics.FromImage(bmp)
            try:
                g.CopyFromScreen(bounds.X, bounds.Y, 0, 0, bounds.Size)
            finally:
                g.Dispose()
            self.guard(bounds)
            bmp.Save(str(path), ImageFormat.Png)
            data = bmp.LockBits(Rectangle(0, 0, w, h), ImageLockMode.ReadOnly, fmt)
            try:
                raw = c.string_at(data.Scan0.ToInt64(), data.Stride * h)
                return np.frombuffer(raw, 'u1').reshape(h, w, 4)[:, :, 2::-1]
            finally:
                bmp.UnlockBits(data)
        finally:
            bmp.Dispose()

    def close(self):
        self.app.TopMost = False
        self.plate.Close()
        self.plate.Dispose()


def transmitted(a, b, record):
    """Compare wide regions away from corners, focus outlines and edge shadows."""
    h, w, _ = a.shape
    delta = a.astype('f4') - b
    diff = delta[:, :, 0] - delta[:, :, 2]
    left = np.median(diff[h//8:-h//8, w//8:w*3//8])
    right = np.median(diff[h//8:-h//8, w*5//8:w*7//8])
    record(f'Composited red minus blue change, left {left:+.1f}, right {right:+.1f}')
    # Sample the empty top gutter across the abrupt split in the backing plate.
    profile = np.median(diff[8:10, :], axis=0)
    record('Top gutter across edge at 4 px intervals ' +
           str(profile[w//2-40:w//2+41:4].astype(int).tolist()))
    nominal = np.median(abs(profile[w//2-100:w//2-60]))
    intermediate = abs(profile[w//2-36:w//2+36]) < nominal * .75
    return left > 5 and right < -5 and nominal > 5 and intermediate.sum() >= 8


def run(base):
    base.mkdir(parents=True, exist_ok=True)
    if any(base.iterdir()):
        base = Path(tempfile.mkdtemp(dir=base, prefix='qa-native-'))
    print(base, flush=True)
    home = base / 'library'
    os.environ['HARMONIA_HOME'] = str(home)
    import webview
    import main
    from harmonia import HOME, microphone, playback
    assert HOME == home
    endpoint = dict(name='Studio Mic', index=0, hostapi=0, max_input_channels=1, default_samplerate=RATE)
    microphone.sd = SimpleNamespace(
        query_devices=lambda *a, **kw: endpoint if a or kw else [endpoint],
        query_hostapis=lambda: [{'name': 'Test'}], InputStream=VirtualMic, PortAudioError=RuntimeError)
    playback.sd = SimpleNamespace(OutputStream=SilentOutput)
    report = base / 'ui.txt'

    def record(value):
        with report.open('a', encoding='utf8') as log:
            print(value, file=log, flush=True)

    def check():
        w = webview.windows[0]
        js = w.evaluate_js

        def invoke(fn, *args):
            from System import Action
            results = []
            w.native.Invoke(Action(lambda: results.append(fn(*args))))
            return results[0]

        def expect(condition, timeout=8):
            end = time.monotonic() + timeout
            while time.monotonic() < end:
                if js("Boolean(" + condition + ")"):
                    return
                time.sleep(.08)
            raise AssertionError(condition + " / " + js("document.body.innerText.slice(-500)"))

        def click(selector):
            el = "document.querySelector(" + json.dumps(selector) + ")"
            expect(el + " && !" + el + ".disabled")
            js(el + ".click()")

        def seek(value):
            js(f"{{const e=document.querySelector('#scrub');e.value={value};"
               "e.dispatchEvent(new Event('input',{bubbles:true}))}")

        def snap(name):
            time.sleep(.55)
            frame = invoke(stage.capture, base / (name + '.png'))
            record([name, list(frame.shape), js("""[innerWidth,innerHeight,devicePixelRatio,
              ...['body','header','footer','#roll','#inspector','#voiceInspector']
              .map(k=>{const e=document.querySelector(k);return [e.scrollWidth-e.clientWidth,
              e.scrollHeight-e.clientHeight]})]""")])
            return frame

        stage = None
        try:
            expect("typeof d!=='undefined' && d?.chords?.length && !busy && detail?.length", 40)
            expect("lang==='vi' && tab==='roll' && midiSource==='arrangement' && !playing")
            stage = invoke(Stage, w.native)
            record(invoke(lambda: [w.native.webview.DefaultBackgroundColor.ToString(),w.native.BackColor.ToString(),
                   str(w.native.Bounds), str(w.native.ClientRectangle), stage.user.GetForegroundWindow() == stage.hwnd,
                   hex(stage.user.GetWindowLongW(stage.hwnd,-16)&0xffffffff),w._js_api.chrome('state')]))
            expect("document.documentElement.dataset.glass==='smoked'")
            snap("default")
            js("document.documentElement.dataset.glass='clear'")
            time.sleep(.3)
            invoke(stage.backdrop, 0)
            time.sleep(.4)
            a = snap('probe-a')
            record(['Win32 resize hits', invoke(stage.grips)])
            invoke(stage.backdrop, 1)
            b = snap('probe-b')
            live = transmitted(a, b, record)
            invoke(stage.backdrop, 3)
            snap('bright')
            invoke(stage.backdrop, 2)
            original = snap('first')
            js("document.documentElement.dataset.glass='smoked'")
            smoked = snap('smoked')
            assert np.mean(original) - np.mean(smoked) > 2, 'Tint must change the visible composite'
            js("document.documentElement.dataset.glass='clear'")
            # Silent output clock, real WebView2 requestAnimationFrame callbacks.
            click('#play')
            expect("playing && pos > .10")
            js("""(()=>{
              let first, last, count=0, moves=0, before='';
              const el=document.querySelector('#cursor');
              window.cadence=null;
              function sample(now){
                if(first===undefined)first=now;
                if(el.style.transform!==before){before=el.style.transform;moves++}
                if(last!==undefined)count++;
                last=now;
                if(now-first<2400)requestAnimationFrame(sample);
                else window.cadence=[Math.round(10000*count/(now-first))/10,moves,count];
              }
              requestAnimationFrame(sample);
            })()""")
            expect('window.cadence !== null', 12)
            cadence = js('window.cadence')
            record(['Playback callbacks/s, playhead updates, intervals', *cadence])
            assert cadence[1] > 10
            click('#play')
            expect('!playing')
            seek(38600)
            expect('Math.abs(pos-11.58)<.06')
            click('[data-act=language]')
            expect("lang==='en' && tab==='roll'")
            snap('arrangement')
            click('[data-act=language]')
            expect("lang==='vi'")
            click('[data-act=mic]')
            expect("document.querySelector('dialog').open && document.querySelector('#micDevice')")
            click('#accept')
            expect('recording')
            VirtualMic.opened[-1].feed()
            click('#accept')
            expect("d?.voice && d.midi.hum?.notes.length && !busy && midiSource==='hum'", 45)
            seek(6800)
            expect('pos>.3 && vocalIndex===0')
            snap('voice')
            if not live:
                raise AssertionError('Desktop tint did not follow the changing test backdrop')
            record('OK')
        except Exception:
            record(traceback.format_exc())
        finally:
            try:
                if stage is not None:
                    invoke(stage.close)
            finally:
                w.destroy()

    start = webview.start
    webview.start = lambda **kw: start(check, **kw)
    main.main()
    if not report.read_text(encoding='utf8').endswith('OK\n'):
        raise SystemExit(1)


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve())
