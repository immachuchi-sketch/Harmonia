"""WinForms interoperability for dialogs and drag-out only. No WebView in the worker."""
import ctypes
import clr
from .bridge import FileDialog
from .native import file_drop

clr.AddReference("System.Windows.Forms")
from System import IntPtr
from System.Windows.Forms import (
    Control, DialogResult, DragDropEffects, FolderBrowserDialog, IWin32Window,
    OpenFileDialog, SaveFileDialog,
)


class Owner(IWin32Window):
    __namespace__ = "Harmonia"

    def __init__(self, hwnd):
        self.hwnd = hwnd

    def get_Handle(self):
        return IntPtr(self.hwnd)


def dialog(hwnd, kind, directory, save_filename, file_types):
    picker = {FileDialog.OPEN: OpenFileDialog, FileDialog.SAVE: SaveFileDialog,
              FileDialog.FOLDER: FolderBrowserDialog}[kind]()
    try:
        if kind != FileDialog.FOLDER:
            picker.RestoreDirectory = True
            if directory:
                picker.InitialDirectory = directory
            if file_types:
                picker.Filter = "|".join(f"{name}|{name.rsplit('(', 1)[-1][:-1]}" for name in file_types)
            if kind == FileDialog.SAVE:
                picker.FileName = save_filename
                picker.OverwritePrompt = True
        if picker.ShowDialog(Owner(hwnd)) != DialogResult.OK:
            return None
        return [picker.SelectedPath if kind == FileDialog.FOLDER else picker.FileName]
    finally:
        picker.Dispose()


def drag(path):
    # CF_HDROP points to an already-rendered WAV/MIDI in HOME/Transfers.
    if not ctypes.windll.user32.GetAsyncKeyState(1) & 0x8000:
        return False
    source = Control()
    try:
        return source.DoDragDrop(file_drop(path), DragDropEffects.Copy) == DragDropEffects.Copy
    finally:
        source.Dispose()
