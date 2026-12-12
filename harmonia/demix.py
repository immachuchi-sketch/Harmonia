"""Optional TorchAudio HDemucs worker. Only a local verified checkpoint is accepted."""
import sys,time,hashlib
from pathlib import Path
import numpy as np
import torch,torchaudio

def main(file,output):
    folder=Path(output)
    checkpoint=Path(sys.prefix)/"hdemucs.pt"
    with checkpoint.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!="a004b2790d73ffeaa535db458a1a79b539dfdbafbccc31f275d07e632ebd7816":
            raise ValueError("Invalid checkpoint")
    torch.set_num_threads(min(6,torch.get_num_threads()))
    model=torchaudio.models.hdemucs_high(sources=["drums","bass","other","vocals"])
    model.load_state_dict(torch.load(checkpoint,weights_only=True,map_location="cpu"))
    model.eval()
    device="cuda" if torch.cuda.is_available() else "cpu"
    model.to(device)
    x=np.memmap(file,mode="r",dtype="<f4").reshape(-1,2)
    dest=[np.memmap(folder/(str(i)+".raw"),"f4","w+",shape=x.shape) for i in range(4)]
    sr=44100
    fade=sr//2
    width=sr*6
    for start in range(0,len(x),width-fade):
        while (folder/"pause").exists():
            time.sleep(.15)
        (folder/"progress").write_text(str(round(100*start/len(x))))
        end=min(start+width,len(x))
        segment=torch.from_numpy(x[start:end].T.copy())
        scale=segment.mean(0).std().clamp_min(1e-6)
        mean=segment.mean()
        y=torch.nn.functional.pad((segment-mean)/scale,(0,width-len(segment[0])))
        with torch.inference_mode():
            out=model(y[None].to(device))[0,:,:,:end-start].cpu()*scale+mean/4
        for result,idx in zip(dest,(3,1,0,2)):
            arr=out[idx].numpy().T
            if start:
                overlap=min(fade,len(arr))
                w=np.linspace(0,1,overlap)[:,None]
                arr[:overlap]=result[start:start+overlap]*(1-w)+arr[:overlap]*w
            result[start:end]=arr
        if end==len(x):
            break
    for file in dest:
        file.flush()

if __name__=="__main__":
    main(*sys.argv[1:])
