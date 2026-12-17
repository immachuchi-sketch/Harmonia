"""Native frame and live desktop material for the WinForms WebView2 host."""
import ctypes as c
from ctypes import wintypes as w
import logging
import os
import sys
import winreg

from .bridge import Bridge

user = c.WinDLL("user32", use_last_error=True)
dwm = c.WinDLL("dwmapi")
common = c.WinDLL("comctl32")
LRESULT = c.c_ssize_t
UINT_PTR = c.c_size_t
SUBCLASS = c.WINFUNCTYPE(LRESULT, w.HWND, w.UINT, w.WPARAM, w.LPARAM, UINT_PTR, UINT_PTR)
common.SetWindowSubclass.argtypes = [w.HWND, SUBCLASS, UINT_PTR, UINT_PTR]
common.RemoveWindowSubclass.argtypes = [w.HWND, SUBCLASS, UINT_PTR]
common.DefSubclassProc.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
common.DefSubclassProc.restype = LRESULT
user.MonitorFromWindow.argtypes = [w.HWND, w.DWORD]
user.MonitorFromWindow.restype = w.HANDLE
user.GetMonitorInfoW.argtypes = [w.HANDLE, w.LPVOID]
user.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
user.GetWindowRect.argtypes = [w.HWND, c.POINTER(w.RECT)]
user.GetWindowLongW.argtypes = [w.HWND, c.c_int]
user.SetWindowLongW.argtypes = [w.HWND, c.c_int, w.LONG]
user.SetWindowPos.argtypes = [w.HWND, w.HWND, c.c_int, c.c_int, c.c_int, c.c_int, w.UINT]
dwm.DwmSetWindowAttribute.argtypes = [w.HWND, w.DWORD, w.LPVOID, w.DWORD]
dwm.DwmExtendFrameIntoClientArea.argtypes = [w.HWND, w.LPVOID]


class Monitor(c.Structure):
    _fields_ = [("size", w.DWORD), ("bounds", w.RECT), ("work", w.RECT), ("flags", w.DWORD)]


class Policy(c.Structure):
    _fields_ = [("state", w.DWORD), ("flags", w.DWORD), ("tint", w.DWORD), ("animation", w.DWORD)]


class Attribute(c.Structure):
    _fields_ = [("kind", w.DWORD), ("data", c.POINTER(Policy)), ("size", c.c_size_t)]


def can_blur():
    try:
        key = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as reader:
            if not winreg.QueryValueEx(reader, "EnableTransparency")[0]:
                return False
    except OSError:
        pass
    from System.Windows.Forms import SystemInformation
    return not SystemInformation.HighContrast


def material(hwnd, studio=False):
    def dwm_set(attr, value):
        return dwm.DwmSetWindowAttribute(hwnd, attr, c.byref(w.DWORD(value)), 4) == 0

    dwm_set(20, 1)  # DWMWA_USE_IMMERSIVE_DARK_MODE
    dwm_set(33, 2)  # round outside corners on Windows 11
    dwm_set(38, 1)  # clear WinForms' wallpaper-only main-window material
    dwm_set(2, 1)  # disable the nonclient border beneath the custom caption
    margins = (c.c_int * 4)(0, 0, 0, 0)
    dwm.DwmExtendFrameIntoClientArea(hwnd, margins)
    enabled = not studio and can_blur()
    # Desktop acrylic via the accent policy allows a more transparent tint than
    # the preset transient window. The tint is AABBGGRR, alpha must be nonzero.
    accent = getattr(user, "SetWindowCompositionAttribute", None)
    if accent:
        accent.argtypes = [w.HWND, c.POINTER(Attribute)]
        for effect in ([4, 3] if enabled else [0]):
            spec = Policy(effect, 0, 0x530C0A0A, 0)
            attr = Attribute(19, c.pointer(spec), c.sizeof(spec))
            if accent(hwnd, c.byref(attr)):
                return {4: "acrylic", 3: "blur", 0: "solid"}[effect]
    if enabled and sys.getwindowsversion().build >= 22621 and dwm_set(38, 3):
        return "transient"
    return "solid"


class DesktopBridge(Bridge):
    _hwnd = 0
    _material = "solid"
    _regions = False
    _maximized = False
    _border = 0
    _studio_mode = False

    def _frame(self, hwnd, msg, wp, lp, ident, ref):
        # Keep the Win32 sizing and snap styles while removing the native
        # caption, including the insets normally reserved for the border.
        # Let the OS start a resize directly on the outer grip. Waiting for
        # a round trip via JS and Python can lose the start of a quick drag.
        if msg == 0x84 and self._border and not user.IsZoomed(hwnd):  # WM_NCHITTEST
            rect = w.RECT()
            if user.GetWindowRect(hwnd, c.byref(rect)):
                x, y = c.c_short(lp).value, c.c_short(lp >> 16).value
                dx, dy = min(x - rect.left, rect.right - 1 - x), min(y - rect.top, rect.bottom - 1 - y)
                if 0 <= min(dx, dy) < self._border:
                    left, top = x < rect.left + self._border * 3, y < rect.top + self._border * 3
                    if max(dx, dy) < self._border * 3:
                        return (13 if left else 14) if top else (16 if left else 17)
                    return (10 if left else 11) if dx < dy else (12 if top else 15)
        if msg in (0x83, 0x85):  # WM_NCCALCSIZE, WM_NCPAINT
            return 0
        if msg == 0x86:  # WM_NCACTIVATE, suppress the legacy resize frame
            lp = -1
        if msg == 0x82:  # WM_NCDESTROY
            common.RemoveWindowSubclass(hwnd, self._callback, ident)
        result = common.DefSubclassProc(hwnd, msg, wp, lp)
        if msg == 0x24 and lp:  # WM_GETMINMAXINFO
            monitor = Monitor(c.sizeof(Monitor))
            if user.GetMonitorInfoW(user.MonitorFromWindow(hwnd, 2), c.byref(monitor)):
                limits = (w.POINT * 5).from_address(lp)
                area = monitor.work
                limits[1] = w.POINT(area.right-area.left, area.bottom-area.top)
                limits[2] = w.POINT(area.left-monitor.bounds.left, area.top-monitor.bounds.top)
        return result

    def _attach(self, window):
        from System.Drawing import Color
        from Microsoft.Win32 import SystemEvents
        form = window.native
        self._hwnd = hwnd = form.Handle.ToInt64()
        form.BackColor = Color.Black
        form.webview.DefaultBackgroundColor = Color.FromArgb(0, 0, 0, 0)
        self._callback = SUBCLASS(self._frame)
        if common.SetWindowSubclass(hwnd, self._callback, 1, 0):
            style = user.GetWindowLongW(hwnd, -16)
            # WS_THICKFRAME, WS_SYSMENU, WS_MINIMIZEBOX and WS_MAXIMIZEBOX.
            user.SetWindowLongW(hwnd, -16, style | 0x000F0000)
            user.SetWindowPos(hwnd, None, 0, 0, 0, 0, 0x37)
        else:
            logging.warning("Custom sizing unavailable")
        self._material = material(hwnd, self._studio_mode)
        logging.info("Desktop glass %s", self._material)

        def push():
            if form.IsDisposed or not form.webview.CoreWebView2:
                return
            state = str(self._maximized).lower()
            form.webview.CoreWebView2.ExecuteScriptAsync(
                f"window.frameState?.({state},'{self._material}')")

        def reapply():
            if not form.IsDisposed:
                self._material = material(hwnd, self._studio_mode)
                push()

        self._reapply = reapply

        def theme(sender, args):
            from System import Action
            if not form.IsDisposed:
                form.BeginInvoke(Action(reapply))

        def detach(sender, args):
            SystemEvents.UserPreferenceChanged -= theme

        def resize(sender, args):
            if user.IsIconic(hwnd):
                return
            zoom = bool(user.IsZoomed(hwnd))
            # Keep WebView2's layout viewport unchanged. Clip only the margin
            # outside the glass surfaces so the WinForms host receives hits.
            from System.Drawing import Rectangle, Region
            view = form.webview
            grip = 0 if zoom else max(4, round(form.DeviceDpi * 5 / 96))
            if view.Width > 2 * grip and view.Height > 2 * grip:
                view.Region = Region(Rectangle(grip, grip, view.Width - 2 * grip,
                                               view.Height - 2 * grip)) if grip else None
                self._border = grip
            if zoom != self._maximized and not user.IsIconic(hwnd):
                self._maximized = zoom
                push()

        def init(sender, args):
            try:
                sender.CoreWebView2.Settings.IsNonClientRegionSupportEnabled = True
                self._regions = True
            except Exception:
                logging.info("Using caption gesture fallback")
        # Apply nonclient support before pywebview starts its first navigation.
        page_ready = form.browser.on_webview_ready
        form.webview.CoreWebView2InitializationCompleted -= page_ready
        form.webview.CoreWebView2InitializationCompleted += init
        form.webview.CoreWebView2InitializationCompleted += page_ready
        form.webview.Resize += resize
        resize(None, None)
        form.FormClosed += detach
        SystemEvents.UserPreferenceChanged += theme

    def chrome(self, command):
        """Restrict JS to named window actions on the local top-level HWND."""
        hwnd = self._hwnd
        if command == "state":
            return dict(zoom=self._maximized, material=self._material, regions=self._regions)
        if command in ("studio", "glass"):
            from System import Action
            self._studio_mode = command == "studio"
            self._studio.window.native.BeginInvoke(Action(self._reapply))
            return
        if command in ("pin","mini"):
            from System import Action
            from System.Drawing import Size, Rectangle
            from System.Windows.Forms import FormWindowState, Screen
            form=self._studio.window.native
            def toggle():
                if command=="pin":
                    form.TopMost=not form.TopMost

                elif not getattr(self,"_compact",None):
                    state=form.WindowState
                    form.WindowState=FormWindowState.Normal
                    self._compact=(form.Bounds,form.MinimumSize,state)
                    form.MinimumSize=Size(440,170)
                    area=Screen.FromControl(form).WorkingArea
                    form.Bounds=Rectangle(min(area.Right-530,form.Left),min(area.Bottom-190,form.Top),530,190)
                else:
                    form.Bounds,form.MinimumSize,form.WindowState=self._compact
                    self._compact=None
            form.BeginInvoke(Action(toggle))
            return
        if command == "close":
            # Allow pywebview to dispatch its Promise result before disposing
            # the WebView. Keep the timer tied to this specific form.
            from System import Action
            from System.Windows.Forms import Timer
            form = self._studio.window.native
            def closing():
                if form.IsDisposed or hasattr(self, "_closing"):
                    return
                self._closing = Timer()
                def finish(sender, args):
                    sender.Stop()
                    sender.Dispose()
                    if not form.IsDisposed:
                        form.Close()
                self._closing.Interval = 100
                self._closing.Tick += finish
                self._closing.Start()
            form.BeginInvoke(Action(closing))
            return
        actions = {"min": 0xF020, "max": 0xF120 if user.IsZoomed(hwnd) else 0xF030}
        if command in actions:
            user.PostMessageW(hwnd, 0x112, actions[command], 0)
            return
        hits = {"drag": 2, "w": 10, "e": 11, "n": 12, "nw": 13, "ne": 14,
                "s": 15, "sw": 16, "se": 17}
        if command in hits:
            from System import Action
            def gesture():
                if not user.GetAsyncKeyState(1) & 0x8000:
                    return
                user.ReleaseCapture()
                pt = w.POINT()
                user.GetCursorPos(c.byref(pt))
                user.PostMessageW(hwnd, 0xA1, hits[command], (pt.x & 65535) | ((pt.y & 65535) << 16))
            self._studio.window.native.BeginInvoke(Action(gesture))


def file_drop(path):
    from System import Array, String
    from System.Windows.Forms import DataObject, DataFormats
    data=DataObject()
    data.SetData(DataFormats.FileDrop,True,Array[String]([str(path)]))
    return data


def drag_file(window,path):
    """WinForms produces a native OLE CF_HDROP data object on the STA thread."""
    if hasattr(window, "drag_file"):
        return window.drag_file(path)
    from System import Action
    from System.Windows.Forms import DragDropEffects
    form=window.native
    result=[]
    def perform():
        if form.IsDisposed or not user.GetAsyncKeyState(1)&0x8000:
            return
        data=file_drop(path)
        user.ReleaseCapture()
        result.append(form.DoDragDrop(data,DragDropEffects.Copy)!=getattr(DragDropEffects,"None"))
    form.Invoke(Action(perform))
    return bool(result and result[0])


def create_window(studio, page, hidden=False):
    import webview
    os.environ["WEBVIEW2_DEFAULT_BACKGROUND_COLOR"] = "00000000"
    bridge = DesktopBridge(studio)
    window = webview.create_window("Harmonia", html=page, js_api=bridge, width=1360, height=870,
        min_size=(940, 650), frameless=True, easy_drag=False, shadow=False,
        background_color="#000000", hidden=hidden)
    bridge._bind(window)
    window.events.before_show += bridge._attach
    return window
