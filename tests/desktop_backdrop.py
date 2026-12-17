"""Measure DWM composition for the isolated desktop-check child over a test plate."""
import ctypes as c
from ctypes import wintypes as wt
import sys
from pathlib import Path
import time

import clr
import numpy as np

from tests.ui_native import Stage, transmitted

clr.AddReference('System.Windows.Forms')
clr.AddReference('System.Drawing')
from System.Diagnostics import Process
from System.Drawing import Rectangle
from System.Windows.Forms import Application, Form, FormBorderStyle, FormStartPosition, ImageLayout


class DesktopStage(Stage):
    """Read only the rectangle guarded by tests.ui_native.Stage on both sides."""
    def __init__(self, pid):
        self.user = c.WinDLL('user32')
        self.dwm = c.WinDLL('dwmapi')
        self.user.GetWindow.restype = wt.HWND
        self.user.GetWindow.argtypes = [wt.HWND, wt.UINT]
        self.user.GetWindowRect.argtypes = [wt.HWND, c.POINTER(wt.RECT)]
        self.user.IsWindowVisible.argtypes = [wt.HWND]
        self.user.SetWindowPos.argtypes = [wt.HWND, wt.HWND, c.c_int, c.c_int, c.c_int, c.c_int, wt.UINT]
        self.proc = Process.GetProcessById(pid)
        if self.proc.ProcessName.lower() != 'harmonia' or not self.proc.MainWindowHandle.ToInt64():
            raise ValueError('The test process is not the Harmonia desktop host')
        self.hwnd = self.proc.MainWindowHandle.ToInt64()
        self.app = self
        b = self.Bounds
        plate = self.plate = Form()
        plate.ShowInTaskbar = False
        plate.FormBorderStyle = getattr(FormBorderStyle, 'None')
        plate.StartPosition = FormStartPosition.Manual
        plate.BackgroundImageLayout = ImageLayout.Stretch
        plate.Bounds = Rectangle(b.Left - 48, b.Top - 48, b.Width + 96, b.Height + 96)
        self.backdrop(0)
        plate.Show()
        self.back = plate.Handle.ToInt64()
        if not self.user.SetWindowPos(self.hwnd, -1, 0, 0, 0, 0, 3):
            raise RuntimeError('Test window could not be positioned')
        if not self.user.SetWindowPos(self.back, self.hwnd, 0, 0, 0, 0, 0x13):
            raise RuntimeError('Test plate could not be positioned')

    @property
    def Visible(self):
        return not self.proc.HasExited and bool(self.user.IsWindowVisible(self.hwnd))

    @property
    def Bounds(self):
        r = wt.RECT()
        if not self.user.GetWindowRect(self.hwnd, c.byref(r)):
            raise RuntimeError('Test window closed')
        return Rectangle(r.left, r.top, r.right - r.left, r.bottom - r.top)

    def close(self):
        self.user.SetWindowPos(self.hwnd, -2, 0, 0, 0, 0, 0x13)
        self.plate.Close()
        self.plate.Dispose()
        self.proc.Dispose()


def run(pid, destination, mode):
    user = c.WinDLL("user32")
    user.SetThreadDpiAwarenessContext(c.c_void_p(-4))
    stage = DesktopStage(pid)
    try:
        def plate(index, name):
            stage.backdrop(index)
            for _ in range(25):
                Application.DoEvents()
                time.sleep(.018)
            for attempt in range(8):
                try:
                    return stage.capture(destination / (mode + name + '.png'))
                except RuntimeError:
                    if attempt == 7:
                        raise
                    Application.DoEvents()
                    time.sleep(.25)
        a = plate(0, 'RedBlue')
        b = plate(1, 'BlueRed')
        if mode == 'clear':
            plate(2, 'Scenery')
            plate(3, 'White')
            assert transmitted(a, b, print), 'Acrylic did not transmit both colours'
        else:
            diff = np.abs(a.astype('f4') - b)
            print('Solid median change', np.median(diff))
            assert np.median(diff) < 2
    finally:
        stage.close()


if __name__ == '__main__':
    run(int(sys.argv[1]), Path(sys.argv[2]), sys.argv[3])

