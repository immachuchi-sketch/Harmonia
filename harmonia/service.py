"""Single-writer job controller. No http server, account, or telemetry."""
import os,time,logging,json,platform,subprocess,tempfile,threading,uuid
from pathlib import Path
from copy import deepcopy
import psutil
import webview
from . import HOME,APP_VERSION,ROOT,GPU
from . import audio,analysis,stems,theory,export,interface,clip,transcribe,microphone,spectrum
from .practice import practice
from .database import Library
from .playback import Player

class Cancelled(BaseException):
    pass

def hardware():
    info=dict(cpu=platform.processor(),cores=os.cpu_count(),ram=round(psutil.virtual_memory().total/2**30,1),
              gpu="Không phát hiện NVIDIA",cuda=GPU.is_file(),version=APP_VERSION)
    try:
        from winreg import OpenKey,QueryValueEx,HKEY_LOCAL_MACHINE
        with OpenKey(HKEY_LOCAL_MACHINE,r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            info["cpu"]=QueryValueEx(key,"ProcessorNameString")[0].strip()
        exe=Path(os.environ["SystemRoot"])/"System32"/"nvidia-smi.exe"
        res=subprocess.check_output([str(exe),"--query-gpu=name,memory.total","--format=csv,noheader"],
                                     creationflags=subprocess.CREATE_NO_WINDOW,timeout=4)
        info["gpu"]=res.decode().strip()
    except Exception:
        logging.info("No NVIDIA device information")
    return info

class Studio:
    def __init__(self):
        self.db=Library(HOME)
        self.session=tempfile.TemporaryDirectory(prefix="session-",dir=HOME,ignore_cleanup_errors=True)
        self.tmp=Path(self.session.name)
        self.player=Player()
        self.lock=threading.RLock()
        self.abort=threading.Event()
        self.go=threading.Event()
        self.go.set()
        self.worker=None
        self.busy=False
        self.stage=""
        self.progress=0
        self.message=""
        self.version=0
        self.mode="Balanced"
        self.device="Auto"
        self.data=None
        self.key=""
        self.path=None
        self.undo=[]
        self.revision=0
        self.delta=0
        self.window=None
        self.takes=self.tmp/"takes"
        self.takes.mkdir()
        self.mic=microphone.Recorder(self.takes)
        self.capturing=False
        self.voice=False
        self.parts={}
        self.original=None
        self.task=""
        self.bus=-1
        self.separated={}
        self.stem_version=0

    def pcm_for(self,index):
        if index == -1:
            return self.player.pcm
        if not 0 <= index < 4 or not self.player.stems:
            raise ValueError("Chọn bài nhạc trước.")
        return self.player.stems[index]

    def choose_bus(self,index):
        # Edits, MIDI, reset points and undo stacks belong to one source.
        # Store the active references before switching. No PCM is copied.
        if index == self.bus:
            return
        self.separated[self.bus] = (self.data,self.parts,self.original,self.undo)
        self.data,self.parts,self.original,self.undo = self.separated.pop(index)
        self.bus=index
        self.player.listen_to(None)
        self.player.control({"gains":[index < 0 or i == index for i in range(4)]})
        self.version+=1

    def isolate(self,index):
        pcm=self.pcm_for(index)
        mix=self.data if self.bus==-1 else self.separated[-1][0]
        def segment(a,b):
            return lambda p,s,wait=True:self.report(round(a+(b-a)*p/100),s,wait)
        mode=mix["mode"] if mix["mode"]!="Fast" else "Balanced"
        data=analysis.analyze(pcm,mode,segment(0,53),self.device)
        # Retain the project's timing for MIDI alignment in the DAW.
        for key in ("bpm","meter","offset","beatConfidence","meterConfidence"):
            data[key]=mix[key]
        data["title"]=mix["title"]
        parts={"poly":self.convert("poly",pcm,self.key,True,segment(54,89 if index==2 else 98))}
        if index==2:
            hits=spectrum.percussion(pcm,self.report)
            if hits:
                parts["drums"]=dict(notes=hits,engine="DSP · GM")
        self.report(99,"Ghép nốt MIDI")
        with self.lock:
            self.separated[index]=(data,parts,deepcopy(data),[])
            self.choose_bus(index)


    def capture(self,command,device):
        with self.lock:
            if command=="micCancel":
                self.mic.cancel()
                self.capturing=False
                return
            if command=="micStart":
                if self.busy or self.capturing:
                    raise ValueError("Đợi tác vụ hiện tại kết thúc hoặc nhấn Hủy.")
                self.player.control({"playing":False})
                result=self.mic.start(device)
                self.capturing=True
                return result
            if command=="micStop":
                try:
                    path=self.mic.stop()
                finally:
                    self.capturing=False
                self.start(path,task="voice")

    def convert(self,source,pcm,key,voice,progress):
        if not voice:
            cached=self.db.notes(key,source)
            if cached is not None:
                return cached
        notes,engine=transcribe.extract(pcm,source,progress,self.device)
        return dict(engine=engine,notes=notes)

    def remember(self,d):
        if not self.voice and self.bus==-1:
            self.db.put(self.key,self.path,d)

    def selection(self,arg):
        if not self.data or arg.get("revision")!=self.revision or arg.get("bus",-1)!=self.bus:
            raise ValueError("Chọn bài nhạc trước.")
        groups=clip.select(self.data,self.parts,arg["source"],arg.get("tracks",[]),self.delta)
        if self.bus>=0:
            groups=[(stems.NAMES[self.bus]+" - "+name,notes) for name,notes in groups]
        return groups

    def report(self,p,stage,wait=True):
        self.progress=p
        self.stage=stage
        if self.abort.is_set():
            raise Cancelled()
        if wait:
            self.go.wait()
            if self.abort.is_set():
                raise Cancelled()
        return not self.go.is_set()

    def start(self,path=None,mode=None,task="file"):
        with self.lock:
            if self.busy:
                raise ValueError("Đợi tác vụ hiện tại kết thúc hoặc nhấn Hủy.")
            if self.capturing:
                raise ValueError("Mic đang thu.")
            self.task=task
            self.busy=True
            self.stage="Chuẩn bị"
            self.progress=0
            self.abort.clear()
            self.go.set()
            self.worker=threading.Thread(target=self.run,args=(path,mode or self.mode,task),daemon=True)
            self.worker.start()

    def run(self,path,mode,task):
        tmp=self.tmp/uuid.uuid4().hex
        try:
            start=time.perf_counter()
            tmp.mkdir()
            if task=="isolate":
                self.isolate(path)
                return
            if task in ("poly","hum"):
                if not self.data:
                    raise ValueError("Chọn bài nhạc trước.")
                part=self.convert(task,self.pcm_for(self.bus),self.key,self.voice or self.bus>=0,self.report)
                self.report(99,"Ghép nốt MIDI")
                with self.lock:
                    if not self.voice and self.bus==-1:
                        self.db.notes(self.key,task,part)
                    self.parts[task]=part
                    self.player.listen_to(None)
                    self.version+=1
                    if not part["notes"]:
                        self.message=clip.NO_NOTES
                return
            if task=="refine" and self.player.stems:
                self.refine(tmp)
                return
            if task in ("stems","demucs"):
                if not self.data:
                    raise ValueError("Chọn bài nhạc trước.")
                if task=="demucs":
                    result=stems.demucs(self.player.pcm,tmp,self.report)
                else:
                    result=stems.separate(self.player.pcm,tmp,self.data["melody"],self.report)
                self.report(99,"Ghép các kênh")
                with self.lock, self.player.lock:
                    self.choose_bus(-1)
                    self.separated.clear()
                    self.stem_version+=1
                    self.player.stems=result
                    self.stem_name="Hybrid Demucs" if task=="demucs" else "DSP"
                    self.player.rev+=1
                self.version+=1
                return
            if task=="practice":
                path=HOME/"practice"/"Mưa qua hiên.wav"
                path.parent.mkdir(exist_ok=True)
                if not path.exists():
                    practice(path)
            path=Path(path).resolve()
            key=audio.digest(path,self.report)
            voice=path.parent==self.takes.resolve()
            practice_file=path.parent==(HOME/"practice").resolve()
            d=None if voice else self.db.get(key,mode)
            pcm=audio.decode(path,tmp/"mix.raw",self.report)
            hit=d is not None
            source="hum" if voice else ("poly" if not practice_file and mode!="Fast" else None)
            def progress(a,z):
                return lambda p,s,wait=True:self.report(a+round((z-a)*p/100),s,wait)
            if not hit:
                d=analysis.analyze(pcm,mode,progress(9,54 if source else 98),self.device)
            parts={}
            notice=""
            if source:
                try:
                    parts[source]=self.convert(source,pcm,key,voice,progress(10 if hit else 54,98))
                    if not parts[source]["notes"]:
                        notice=clip.NO_NOTES
                except Exception:
                    logging.exception("MIDI transcription")
                    notice="Không chuyển được MIDI. Hãy chọn lại nguồn trong Piano roll."
            self.report(99,"Ghép nốt MIDI" if voice else "Lưu thư viện")
            d["title"]=("Mic "+time.strftime("%H-%M-%S")) if voice else path.stem
            if not voice:
                self.db.put(key,path,d,None if hit else time.perf_counter()-start)
                for name,part in parts.items():
                    self.db.notes(key,name,part)
            with self.lock:
                if self.voice and self.path!=path:
                    self.path.unlink(missing_ok=True)
                self.bus=-1
                self.separated.clear()
                self.voice=voice
                self.parts=parts
                self.original=deepcopy(d) if voice else None
                self.key,self.path,self.data=key,path,d
                self.mode=mode
                self.player.load(pcm)
                self.revision+=1
                self.delta=0
                self.undo.clear()
                self.version+=1
                self.message=notice or ("Đã mở từ bộ nhớ đệm" if hit else "")
            for sub in self.tmp.iterdir():
                if sub not in (tmp,self.takes) and sub.is_dir():
                    self.discard(sub)
        except Cancelled:
            self.message="Đã hủy tác vụ"
        except Exception as e:
            logging.exception("Analysis")
            self.message="Không thể xử lý. "+str(e)
        finally:
            if task=="voice" and path and Path(path).resolve()!=self.path:
                Path(path).unlink(missing_ok=True)
            if task in ("refine","poly","hum","isolate") or self.abort.is_set():
                self.discard(tmp)
            self.busy=False
            self.stage=""

    def refine(self,tmp):
        import numpy as np
        _,bass,_,other=self.player.stems
        mix=np.memmap(tmp/"refine.raw","f4","w+",shape=bass.shape)
        for a in range(0,len(mix),441000):
            self.report(1,"Ghép bass và nhạc cụ")
            piece=slice(a,a+441000)
            mix[piece]=other[piece]+.85*bass[piece]
        mix.flush()
        result=analysis.analyze(mix,"High Accuracy",self.report,self.device)
        self.report(99,"Lưu bản chỉnh sửa")
        with self.lock:
            d=deepcopy(self.data)
            for key in ("chords","bass","progression","progressionConfidence"):
                d[key]=result[key]
            d["engine"]=self.stem_name+" + "+result["engine"]
            self.remember(d)
            self.player.listen_to(None)
            self.undo.append(self.data)
            self.undo=self.undo[-12:]
            self.data=d
            self.version+=1

    def discard(self,folder):
        if folder.parent==self.tmp:
            for file in folder.iterdir():
                if file.suffix==".raw":
                    try:
                        file.unlink()
                    except OSError:
                        pass
            try:
                folder.rmdir()
            except OSError:
                pass

    def view(self):
        with self.lock:
            d=theory.transpose(self.data,self.delta) if self.data else None
            if d:
                d={**d,"id":self.key,"revision":self.revision,"shift":self.delta,"stems":self.stem_name if self.player.stems else "",
                   "demucs":stems.installed(),"canUndo":bool(self.undo)}
                d["voice"]=self.voice and self.bus==-1
                d["bus"]=self.bus
                d["stemVersion"]=self.stem_version
                d["readyStems"]=sorted(i for i in [self.bus,*self.separated] if i>=0)
                d["midi"]={kind:{"engine":part["engine"],"notes":[[n["start"],n["end"],n["note"]+(0 if kind=="drums" else self.delta),n["velocity"]] for n in part["notes"]]}
                           for kind,part in self.parts.items()}
                d["monitor"]=self.player.monitor is not None
                for c in d["chords"]:
                    c["roman"],c["role"],c["options"]=theory.function(c["name"],d["key"],d["scale"])
            rows=self.db.songs()
            for row in rows:
                row["practice"]=Path(row["path"]).parent==HOME/"practice"
                row["format"]=Path(row.pop("path")).suffix[1:].upper()
            return dict(data=d,version=self.version,songs=rows)

    def edit(self,a):
        with self.lock:
            if self.busy or not self.data:
                raise ValueError("Hãy đợi phân tích xong.")
            if a["op"]=="transpose":
                self.player.listen_to(None)
                self.delta=max(-12,min(12,int(a["value"])))
                self.version+=1
                return self.view()
            old=self.data
            if a["op"]=="undo":
                if not self.undo:
                    raise ValueError("Không còn bước hoàn tác.")
                d=self.undo[-1]
            elif a["op"]=="reset":
                d=deepcopy(self.original) if self.voice or self.bus>=0 else self.db.get(self.key,old["mode"],True)
                d["title"]=old["title"]
            else:
                d=deepcopy(old)
                if a["op"]=="chord":
                    a["name"]=theory.move(a["name"].strip(),-self.delta)
                    a["notes"]=[int(n)-self.delta for n in a.get("notes",[])]
                if a["op"] in ("meta","section"):
                    a["key"]=theory.move(a["key"],-self.delta)
                analysis.edit_chords(d,a)
            self.remember(d)
            self.player.listen_to(None)
            if a["op"]=="undo":
                self.undo.pop()
            else:
                self.undo.append(old)
                self.undo=self.undo[-12:]
            self.data=d
            self.version+=1
            return self.view()

    def save(self,a):
        kind=a["kind"]
        suffix=export.EXT[kind]
        with self.lock:
            direct=kind=="MIDI" and "source" in a
            groups=self.selection(a) if direct else None
            d=theory.transpose(self.data,self.delta)
            if self.bus>=0 and not direct:
                d={**d,"title":d["title"]+" - "+stems.NAMES[self.bus]}
        label=(" - "+(groups[0][0] if len(groups)==1 else "Stems")) if direct else ""
        answer=self.window.create_file_dialog(webview.FileDialog.SAVE,directory=str(Path.home()/"Downloads"),
            save_filename=d["title"]+label+suffix,file_types=(f"{kind} (*{suffix})",))
        if not answer:
            return ""
        dest=Path(answer if isinstance(answer,str) else answer[0])
        if dest.suffix.lower()!=suffix:
            dest=Path(str(dest)+suffix)
            if dest.exists():
                raise ValueError("Tên đã tồn tại. Chọn tên khác.")
        tmp=dest.with_name("."+uuid.uuid4().hex+suffix)
        try:
            if direct:
                clip.write(tmp,d,groups)
            else:
                export.write(tmp,d,kind,a["tracks"])
            os.replace(tmp,dest)
        except OSError as e:
            raise ValueError("Không ghi được vào thư mục này. Hãy chọn Downloads. "+str(e)) from e
        finally:
            tmp.unlink(missing_ok=True)
        return str(dest)

    def dispatch(self,cmd,a):
        if cmd=="devices":
            return microphone.devices()
        if cmd in ("micStart","micCancel","micStop"):
            return self.capture(cmd,a)
        if cmd=="micState":
            return self.mic.state()
        if cmd=="monitor":
            with self.lock:
                self.player.listen_to(clip.Monitor(self.selection(a)) if a else None)
                return bool(self.player.monitor)
        if cmd=="transcribe":
            if a not in ("poly","hum"):
                raise ValueError("Chế độ chuyển MIDI không hợp lệ.")
            self.start(task=a)
            return
        if cmd=="preferences":
            with self.lock:
                return interface.preferences(a)
        if cmd=="bus":
            with self.lock:
                if self.busy or self.capturing or a.get("revision")!=self.revision or not self.player.stems:
                    raise ValueError("Hãy đợi phân tích xong.")
                index=int(a["index"])
                self.pcm_for(index)
                if index==self.bus or index in self.separated:
                    self.choose_bus(index)
                    return self.view()
                self.start(index,task="isolate")
                return None
        if cmd=="waveform":
            with self.lock:
                if self.revision!=a["revision"]:
                    return []
                if a.get("stemVersion",self.stem_version)!=self.stem_version:
                    return []
                source=self.pcm_for(int(a.get("bus",self.bus)))
            return spectrum.columns(source,a["start"],a["end"],a["bins"],a.get("style","off"))
        if cmd=="state":
            with self.lock:
                msg,self.message=self.message,""
                return dict(**self.player.state(),msg=msg,version=self.version,busy=self.busy,
                            task=self.task,pause=not self.go.is_set(),stage=self.stage,progress=self.progress)
        if cmd=="view":
            return self.view()
        if cmd=="mode":
            if a in analysis.MODES:
                self.mode=a
        elif cmd=="file":
            choice=self.window.create_file_dialog(webview.FileDialog.OPEN,
                file_types=("Audio (*.mp3;*.wav;*.flac;*.m4a;*.ogg)",))
            if choice:
                self.start(choice[0])
        elif cmd=="practice":
            self.start(task="practice")
        elif cmd=="open":
            row=next(s for s in self.db.songs() if s["id"]==a)
            self.start(row["path"],row["mode"])
        elif cmd=="switch":
            self.start(self.path,self.mode)
        elif cmd=="remove":
            with self.lock:
                if self.busy:
                    raise ValueError("Đang xử lý bài hát.")
                self.db.remove(a)
                if self.key==a:
                    self.data=None
                    self.key=""
                    self.bus=-1
                    self.separated.clear()
                    self.parts={}
                    self.undo=[]
                    self.player.load(None)
                self.version+=1
                return self.view()
        elif cmd=="history":
            return self.db.history()
        elif cmd=="system":
            return {**hardware(),"device":self.device}
        elif cmd=="device":
            if a in ("Auto","CUDA","CPU"):
                self.device=a
        elif cmd in ("stems","demucs","refine"):
            with self.lock:
                if not self.busy and self.bus>=0:
                    self.choose_bus(-1)
                self.start(task=cmd)
        elif cmd=="pause":
            self.go.set() if not self.go.is_set() else self.go.clear()
        elif cmd=="cancel":
            self.abort.set()
            self.go.set()
        elif cmd=="play":
            return self.player.control(a)
        elif cmd=="listen":
            self.player.listen(a["notes"],a["instrument"])
        elif cmd=="describe":
            return theory.describe(a,self.data["key"],self.data["scale"])
        elif cmd=="edit":
            return self.edit(a)
        elif cmd=="export":
            return self.save(a)
        elif cmd=="log":
            logging.warning("UI %s",str(a)[:800])
        else:
            raise ValueError("Không hỗ trợ yêu cầu này.")

    def close(self):
        self.mic.close()
        self.abort.set()
        self.go.set()
        if self.worker:
            self.worker.join(timeout=4)
        self.player.close()
        self.session.cleanup()

class Bridge:
    def __init__(self,studio):
        self._studio=studio
    def call(self,cmd,arg=None):
        try:
            return {"ok":True,"value":self._studio.dispatch(cmd,arg)}
        except Exception as e:
            logging.exception("Command %s",cmd)
            return {"ok":False,"error":str(e) or "Không thể thực hiện thao tác."}
