"""Harmonia local engine process. The Tauri host owns the other ends of both pipes."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
import logging
from logging.handlers import RotatingFileHandler
import multiprocessing
import os
import sys
import threading

from harmonia.bridge import Bridge


def dispatch(bridge, method, args):
    if not isinstance(args, list):
        raise ValueError("Invalid request arguments")
    if method == "call":
        return bridge.call(*args)
    if method == "drop" and len(args) == 1 and isinstance(args[0], str):
        try:
            bridge._studio.start(args[0])
        except ValueError as error:
            bridge._studio.message = str(error)
        return None
    raise ValueError("Unknown worker method")


def serve(studio, requests, replies):
    """Keep transport reads moving during I/O. Preserve order for edits and playback."""
    bridge = Bridge(studio)
    writing = threading.Lock()

    def reply(payload):
        line = json.dumps(payload, separators=(",", ":"), ensure_ascii=False,
                          allow_nan=False).encode("utf8") + b"\n"
        with writing:
            replies.write(line)
            replies.flush()

    def handle(ident, method, args):
        try:
            value = dispatch(bridge, method, args)
            reply(dict(id=ident, result=value))
        except BrokenPipeError:
            return
        except Exception as error:
            logging.exception("Worker request %s", ident)
            reply(dict(id=ident, error=str(error) or "Worker error"))

    # No socket, HTTP server or JS-supplied module names. Commands that generate
    # media use Studio's existing single job slot and cancellable worker.
    background = {"waveform", "system", "catalog", "view", "history", "devices",
                  "uvr6Info", "link", "file", "export", "wav", "outputs", "pack", "dragOut"}
    realtime = {"clock", "state", "micState", "systemTime", "audioStats"}
    with (ThreadPoolExecutor(1, "control") as control,
          ThreadPoolExecutor(1, "transport") as transport,
          ThreadPoolExecutor(4, "io") as io):
        for line in requests:
            try:
                packet = json.loads(line)
                if not isinstance(packet, dict) or type(packet.get("id")) is not int:
                    raise ValueError("Invalid request ID")
                method, args = packet.get("method"), packet.get("args")
                if method == "shutdown":
                    break
                cmd = args[0] if method == "call" and isinstance(args, list) and args else None
                channel = control
                if isinstance(cmd, str):
                    if cmd in background:
                        channel = io
                    elif cmd in realtime:
                        channel = transport
                channel.submit(handle, packet["id"], method, args)
            except (ValueError, TypeError):
                logging.exception("Malformed IPC input")
                reply(dict(id=None, error="Invalid worker request"))
    # A clean EOF and an explicit shutdown share the same Studio.close() path.


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hwnd", type=int, default=0)
    args = parser.parse_args()
    os.environ["OPENBLAS_NUM_THREADS"] = "1"
    os.environ["OMP_NUM_THREADS"] = "2"
    # Reserve stdout for protocol frames, even during lazy audio library imports.
    output = sys.stdout.buffer
    sys.stdout = sys.stderr
    from harmonia import HOME
    HOME.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[RotatingFileHandler(HOME / "worker.log", maxBytes=1_000_000,
                                                      backupCount=3, encoding="utf8")])
    try:
        from harmonia.service import Studio
        from harmonia.worker_window import WorkerWindow
        studio = Studio()
        studio.window = WorkerWindow(args.hwnd)
        try:
            serve(studio, sys.stdin.buffer, output)
        finally:
            studio.close()
    except Exception:
        logging.exception("Worker")
        raise


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
