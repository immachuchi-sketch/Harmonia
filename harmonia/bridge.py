"""Keep the desktop bridge light while the engine is imported on another thread."""
import logging
from concurrent.futures import Future
from enum import IntEnum


class FileDialog(IntEnum):
    # Compatible with the legacy pywebview host and the Tauri sidecar.
    OPEN = 10
    FOLDER = 20
    SAVE = 30


class Bridge:
    def __init__(self,studio):
        self._backend=studio

    @property
    def _studio(self):
        return self._backend.result() if isinstance(self._backend,Future) else self._backend

    def _bind(self,window):
        if isinstance(self._backend,Future):
            self._backend.add_done_callback(lambda future:setattr(future.result(),"window",window))
        else:
            self._backend.window=window

    def call(self,cmd,arg=None):
        try:
            return {"ok":True,"value":self._studio.dispatch(cmd,arg)}
        except Exception as e:
            logging.exception("Command %s",cmd)
            return {"ok":False,"error":str(e) or "Không thể thực hiện thao tác."}
