"""Cancel only processes belonging to one long-running audio job."""
import psutil


def stop_job(proc):
    """The Windows venv launcher and its interpreter have different PIDs."""
    children = []
    try:
        if proc.poll() is None:
            try:
                children = psutil.Process(proc.pid).children(recursive=True)
            except psutil.NoSuchProcess:
                pass
            for child in reversed(children):
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait()
        psutil.wait_procs(children, timeout=3)
    return {proc.pid, *(p.pid for p in children)}

