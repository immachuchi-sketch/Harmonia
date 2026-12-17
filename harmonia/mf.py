"""Decode unprotected M4A using the Windows Media Foundation Source Reader."""
import ctypes as c
from uuid import UUID
import numpy as np
from . import SR

P, U, L = c.c_void_p, c.c_uint32, c.c_long
ref = c.byref

def check(status):
    if status < 0:
        raise OSError(f"Windows Media Foundation 0x{status&0xffffffff:08X}. Kiểm tra codec và DRM.")

def guid(value):
    return c.create_string_buffer(UUID(value).bytes_le)

def call(ptr,slot,types,*params):
    table = c.cast(ptr,c.POINTER(c.POINTER(P))).contents
    method = c.WINFUNCTYPE(L,P,*types)(table[slot])
    check(method(ptr,*params))

def release(ptr):
    if ptr.value:
        call(ptr,2,[])
        ptr.value=None

def read(path):
    from scipy.signal import resample_poly
    mf=c.WinDLL("mfplat")
    rw=c.WinDLL("mfreadwrite")
    ole=c.OleDLL("ole32")
    ole.CoInitializeEx(None,0)
    check(mf.MFStartup(0x20070,0))
    reader,mt,output,sample,buf = [P() for _ in range(5)]
    audio=0xFFFFFFFD
    try:
        check(rw.MFCreateSourceReaderFromURL(c.c_wchar_p(str(path)),None,ref(reader)))
        check(mf.MFCreateMediaType(ref(mt)))
        for attr,val in [
            ("48eba18e-f8c9-4687-bf11-0a74c9f96a8f","73647561-0000-0010-8000-00aa00389b71"),
            ("f7e34c9a-42e8-4714-b74b-cb29d72c35e5","00000001-0000-0010-8000-00aa00389b71")]:
            call(mt,24,[P,P],guid(attr),guid(val))
        call(reader,7,[U,P,P],audio,None,mt)
        call(reader,6,[U,P],audio,ref(output))
        def get(attr):
            val=U()
            call(output,7,[P,P],guid(attr),ref(val))
            return val.value
        rate=get("5faeeae7-0290-4c31-9e8a-c534f68d9dba")
        channels=get("37e48bf5-645e-4c5b-89de-ada9e29b696a")
        bits=get("f2deb57f-40fa-4764-aa33-ed4f2d1ff669")
        if bits not in (16,32) or channels<1 or not 8000<=rate<=384000:
            raise ValueError("M4A cần giải mã được sang PCM 16 hoặc 32 bit.")
        block=rate*channels*(bits//8)
        data=bytearray()
        while True:
            flags=U()
            call(reader,9,[U,U,P,P,P,P],audio,0,None,ref(flags),None,ref(sample))
            if sample.value:
                call(sample,41,[P],ref(buf))
                length,addr=U(),P()
                call(buf,3,[P,P,P],ref(addr),None,ref(length))
                try:
                    data.extend(c.string_at(addr,length.value))
                finally:
                    call(buf,4,[])
                    release(buf)
                    release(sample)
            if flags.value & 1:
                raise ValueError("Không thể giải mã M4A.")
            if len(data)>=block or (flags.value & 2 and data):
                pcm=np.frombuffer(data[:block],dtype="<i"+str(bits//8)).reshape(-1,channels)
                del data[:block]
                x=pcm[:,[0,min(channels-1,1)]].astype("f")/(2.0**(bits-1))
                yield x if rate==SR else resample_poly(x,SR,rate,axis=0)
            if flags.value & 2:
                break
    finally:
        for p in [buf,sample,output,mt,reader]:
            release(p)
        mf.MFShutdown()
        ole.CoUninitialize()
