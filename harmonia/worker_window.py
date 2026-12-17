"""Windows dialogs and FL Studio CF_HDROP from the Tauri sidecar.

Only the host supplies the owner HWND on startup. A fresh STA runs the native
modal loop and disposes its COM objects before it leaves the thread.
"""
from concurrent.futures import Future
import ctypes
import threading

from .bridge import FileDialog


class WorkerWindow:
    def __init__(self, hwnd):
        self.hwnd = hwnd
        self._lock = threading.Lock()

    def _invoke(self, fn):
        result = Future()

        def sta():
            ole = ctypes.OleDLL("ole32")
            try:
                ole.OleInitialize(None)
                try:
                    from . import worker_forms
                    result.set_result(fn(worker_forms))
                finally:
                    ole.OleUninitialize()
            except Exception as error:
                result.set_exception(error)

        with self._lock:
            thread = threading.Thread(target=sta, name="ole")
            thread.start()
            thread.join()
            return result.result()

    def create_file_dialog(self, kind, directory="", save_filename="", file_types=()):
        return self._invoke(lambda forms: forms.dialog(
            self.hwnd, FileDialog(kind), directory, save_filename, file_types))

    def drag_file(self, path):
        return self._invoke(lambda forms: forms.drag(path))
