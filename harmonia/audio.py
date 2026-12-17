from pathlib import Path
import hashlib
import shutil
import logging
import numpy as np
from . import SR
from . import core, media_io

EXTS=(".wav",".flac",".ogg",".mp3",".m4a")+media_io.VIDEO

def digest(path,report):
    if not path.is_file():
        raise ValueError("Không tìm thấy tệp gốc. Hãy mở lại tệp ở vị trí mới.")
    if path.suffix.lower() not in EXTS:
        raise ValueError("Chọn tệp MP3, WAV, FLAC, M4A, OGG, MP4, MKV hoặc WebM.")
    h=hashlib.sha256()
    with path.open("rb") as f:
        while buf:=f.read(2**20):
            h.update(buf)
            report(1,"Kiểm tra tệp")
    return h.hexdigest()

def blocks(path):
    if path.suffix.lower() in media_io.VIDEO:
        yield from media_io.extract(path)
    elif path.suffix.lower()==".m4a":
        from . import mf
        yield from mf.read(path)
    else:
        import miniaudio as ma
        for data in ma.stream_file(str(path),ma.SampleFormat.FLOAT32,2,SR,SR):
            yield np.frombuffer(data,dtype=np.float32).reshape(-1,2)

def decode(path,target,report):
    """Bound RAM by using an on-disk stereo cache for the current session."""
    if core and path.suffix.lower() not in media_io.VIDEO:
        def update(t):
            if t>3600:
                raise ValueError("Mỗi tệp tối đa 60 phút. Hãy chia tệp dài thành các phần.")
            if int(t)%30==0 and shutil.disk_usage(target.parent).free<200*2**20:
                raise OSError("Cần thêm dung lượng cho âm thanh tạm.")
            report(min(10,2+int(t/25)),f"Đọc âm thanh · {t:.0f} s")
        try:
            frames=core.decode(path,target,update)
            if frames<SR*.45:
                raise ValueError("Cần ít nhất 0,45 giây âm thanh.")
            return np.memmap(target,mode="r",dtype="<f4",shape=(frames,2))
        except RuntimeError:
            logging.info("Using alternate decoder for %s",path.suffix)
    seconds=0
    with target.open("wb") as f:
        for x in blocks(path):
            if seconds%30<1 and shutil.disk_usage(target.parent).free < 200*2**20:
                raise OSError("Cần thêm dung lượng cho âm thanh tạm.")
            seconds+=len(x)/SR
            if seconds>3600:
                raise ValueError("Mỗi tệp tối đa 60 phút. Hãy chia tệp dài thành các phần.")
            f.write(np.nan_to_num(x.astype("<f4",copy=False)).clip(-1,1).tobytes())
            report(min(10,2+int(seconds/25)),f"Đọc âm thanh · {seconds:.0f} s")
    if seconds<0.45:
        raise ValueError("Cần ít nhất 0,45 giây âm thanh.")
    return np.memmap(target,mode="r",dtype="<f4").reshape(-1,2)

def peaks(pcm):
    if core and pcm.dtype==np.float32 and pcm.flags.c_contiguous and len(pcm):
        columns=core.Wave(len(pcm)).columns(pcm,0,len(pcm),4000,"off")
        a=np.asarray(columns,dtype="f4")
        peak=np.maximum(a[:,0],-a[:,1])
        return np.round(np.sqrt(peak.astype("f8")/max(1.,float(peak.max()))),3).tolist()
    width=max(1,(len(pcm)+3999)//4000)
    usable=len(pcm)//width*width
    # Fold channels over a bounded number of bins per batch.
    out=[]
    for start in range(0,usable,width*48):
        x=np.abs(pcm[start:min(start+width*48,usable)])
        out.extend(x.reshape(-1,width*2).max(axis=1).tolist())
    return np.round(np.sqrt(np.array(out)/(max(out)+1e-7)),3).tolist()
