import os
import sys
import logging
from logging.handlers import RotatingFileHandler
import multiprocessing
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="2"

def main():
    from harmonia import HOME,ROOT
    HOME.mkdir(parents=True,exist_ok=True)
    logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(message)s",
        handlers=[RotatingFileHandler(HOME/"harmonia.log",maxBytes=1_000_000,backupCount=3,encoding="utf8")])
    import webview
    webview.settings["ALLOW_FILE_URLS"]=False
    if "--self-check" in sys.argv:
        from harmonia.selfcheck import run
        return run()
    from webview.dom import DOMEventHandler
    from concurrent.futures import ThreadPoolExecutor
    def initialize():
        from harmonia.service import Studio
        return Studio()
    pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix="startup")
    studio=pool.submit(initialize)
    from harmonia.interface import page as render_page
    page=render_page()
    from harmonia.native import create_window
    window=create_window(studio,page)
    def drop(event):
        try:
            files=event["dataTransfer"]["files"]
            if files:
                studio.result().start(files[0]["pywebviewFullPath"])
        except Exception:
            logging.exception("Drop")
            studio.result().message="Không đọc được đường dẫn kéo thả. Dùng nút Mở tệp."
    def loaded():
        window.dom.document.events.drop+=DOMEventHandler(drop,prevent_default=True)
    window.events.loaded+=loaded
    try:
        webview.start(gui="edgechromium",private_mode=True,debug=False)
    finally:
        pool.shutdown()
        studio.result().close()

if __name__=="__main__":
    multiprocessing.freeze_support()
    try:
        if len(sys.argv) == 3 and sys.argv[1] == "--studio-check":
            # Keep UI diagnostics isolated from the user's library, input and speakers.
            from pathlib import Path
            target = Path(sys.argv[2]).resolve()
            target.mkdir(parents=True, exist_ok=False)
            from tests.ui_studio import run
            run(target)
        else:
            main()
    except Exception as e:
        logging.exception("Startup")
        if "--studio-check" in sys.argv:
            raise SystemExit(1)
        import ctypes
        ctypes.windll.user32.MessageBoxW(0,str(e)+"\nKiểm tra WebView2 và %LOCALAPPDATA%\\Harmonia\\harmonia.log","Harmonia",16)
        raise
