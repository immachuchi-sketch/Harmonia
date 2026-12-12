"""Basic Pitch ONNX adapter shared by the host and the optional CUDA environment."""
import numpy as np

def predict(session,pcm,high,report,downmix,batch):
    # Window is 2 s minus one hop. Overlap reduces edge artefacts.
    width,hop=43844,256
    stride=(84 if high else 140)*hop
    trim=(width-stride)//2
    n=(len(pcm)+1)//2
    count=int(np.ceil(len(pcm)/2205))
    data=np.zeros((count,88),np.float32)
    weight=np.zeros(count,np.float32)
    taper=np.minimum(1,np.minimum(np.arange(172),np.arange(172)[::-1])/16).astype("f")
    for k in range(0,n,stride*batch):
        report(min(99,int(k*100/n)),"Basic Pitch")
        left=k-trim
        right=left+stride*(batch-1)+width
        buf=downmix(pcm[max(0,left*2):right*2])
        buf=np.pad(buf,(max(0,-left),max(0,right-n)))
        x=np.stack([buf[i:i+width] for i in range(0,stride*batch,stride)])[:,:,None].astype("f")
        pred=session.run(["StatefulPartitionedCall:1"],{session.get_inputs()[0].name:x})[0]
        for i,row in enumerate(pred):
            sample=left+i*stride+np.arange(172)*hop
            idx=(sample*20//22050)
            valid=(idx>=0)&(idx<count)
            np.add.at(data,idx[valid],row[valid]*taper[valid,None])
            np.add.at(weight,idx[valid],taper[valid])
    return data/np.maximum(weight[:,None],1e-6)

if __name__=="__main__":
    import sys,time
    from pathlib import Path
    import onnxruntime as ort
    from scipy.signal import resample_poly
    model,file,out,accuracy=sys.argv[1:]
    folder=Path(out).parent
    def report(p,_):
        while (folder/"pause").exists():
            time.sleep(.1)
        (folder/"progress").write_text(str(p))
    def downmix(x):
        a=x.mean(axis=1)
        if np.mean(a*a)<.001*np.mean(x[:,0]**2):
            a=x[:,0]
        return resample_poly(a,1,2).astype("f")
    import os
    dlls=list((Path(sys.prefix)/"Lib"/"site-packages"/"nvidia").glob("*/bin"))
    handles=[os.add_dll_directory(str(f)) for f in dlls]
    os.environ["PATH"]=os.pathsep.join(map(str,dlls))+os.pathsep+os.environ["PATH"]
    ort.preload_dlls(directory="")
    providers=[("CUDAExecutionProvider",{"gpu_mem_limit": 1536*1024*1024,
               "cudnn_conv_algo_search":"HEURISTIC","arena_extend_strategy":"kSameAsRequested"}),
               "CPUExecutionProvider"]
    session=ort.InferenceSession(model,providers=providers)
    if "CUDAExecutionProvider" not in session.get_providers():
        raise RuntimeError("Missing CUDA provider")
    pcm=np.memmap(file,mode="r",dtype="<f4").reshape(-1,2)
    result=predict(session,pcm,int(accuracy),report,downmix,8)
    if "CUDAExecutionProvider" not in session.get_providers():
        raise RuntimeError("CUDA provider disabled")
    np.save(out,result)
