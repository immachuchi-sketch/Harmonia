"""Single-writer job controller. No http server, account, or telemetry."""
import shutil,os,time,logging,json,platform,subprocess,tempfile,threading,uuid
from pathlib import Path
from copy import deepcopy
import psutil
from .bridge import FileDialog
from . import SR, beatgrid, HOME,APP_VERSION,ROOT,GPU, workstation, midi_tools, project_cache, producer, media_io
from . import offline,audio,analysis,stems,theory,export,interface,clip,transcribe,microphone,spectrum,cleanup,separation
from .practice import practice
from .database import Library
from .playback import Player
from .bridge import Bridge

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

class Studio(workstation.Workstation):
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
        self.monitor_request=None
        self.original=None
        self.task=""
        self.bus=-1
        self.separated={}
        self.stem_version=0
        self.stem_jobs=set()
        self.init_producer()
        self.reset_tracks()

    def reset_tracks(self):
        self.uvr_studio=False
        self.stem_keys=[]
        self.raw_tracks=[]
        self.cleaned={}
        self.enabled=set()
        self.alt={}
        self.separated.clear()
        self.skipped=[]

    def prune_jobs(self):
        # Keep both sides of every A/B switch. Other neural outputs (including
        # intermediate passes and previous versions) can be large on long songs.
        with self.lock:
            active={Path(x.filename) for x in (*self.raw_tracks,*self.cleaned.values())
                    if getattr(x,"filename",None)}
        for folder in self.stem_jobs.copy():
            if folder.parent!=self.tmp:
                continue
            if not any(folder in path.parents for path in active):
                self.discard(folder)
                if not folder.exists():
                    self.stem_jobs.discard(folder)
                continue
            for mapping in folder.rglob("*.raw"):
                if mapping not in active:
                    try:
                        mapping.unlink(missing_ok=True)
                    except OSError:
                        # A waveform or WAV export can still have the mapping open.
                        pass

    def monitor_stems(self):
        # A UVR job can return a single channel. Unity faders must still play
        # that result, independent of the format selected for saving files.
        self.player.remixed=self.uvr_studio or bool(self.enabled) or self.bus>=0

    def mount_tracks(self, tracks, name, skipped=(), fmt="float", restore=False, studio=False):
        if not tracks:
            raise ValueError("Không có tín hiệu âm thanh")
        drums=beatgrid.percussion(tracks)
        main=producer.main_data(self)
        if not restore and drums is not None and main and not main.get("calibrated"):
            beatgrid.refine(main,drums,"drums")
            if self.cache:
                project_cache.save(self.cache.path/"grid.json",beatgrid.settings(main))
            self.sync_click()
        with self.lock, self.player.lock:
            self.choose_bus(-1)
            self.reset_tracks()
            self.stem_version+=1
            self.stem_keys=list(tracks)
            self.raw_tracks=list(tracks.values())
            self.player.stems=self.raw_tracks.copy()
            self.player.gains=[1.]*len(tracks)
            self.uvr_studio=studio
            self.monitor_stems()
            self.player.rev+=1
            self.player.sync_native()
            self.out_format=fmt
            self.stem_name=name
            self.skipped=list(skipped)
            if self.cache and not restore:
                self.cache.publish(tracks,name,skipped,fmt,studio=studio)
            self.version+=1

    def toggle_clean(self,index,state):
        if index not in self.cleaned:
            raise ValueError("Chưa làm sạch stem.")
        if (index in self.enabled)==state:
            return
        with self.lock, self.player.lock:
            prev=self.player.gains
            active=self.bus==index
            if active:
                self.choose_bus(-1)
            alternate=self.alt.pop(index,None)
            if index in self.separated:
                self.alt[index]=self.separated.pop(index)
            if alternate:
                self.separated[index]=alternate
            if state:
                self.enabled.add(index)
            else:
                self.enabled.discard(index)
            tracks=self.player.stems.copy()
            tracks[index]=self.cleaned[index] if state else self.raw_tracks[index]
            self.player.stems=tracks
            self.monitor_stems()
            if active and alternate:
                self.choose_bus(index)
            self.player.gains=prev
            self.player.rev+=1
            self.player.sync_native()
            self.stem_version+=1
            self.version+=1

    def cleanup_tracks(self,request,folder):
        ids=request["ids"]
        inputs={self.stem_keys[i]:self.raw_tracks[i] for i in ids}
        engine=separation.Engine(folder,self.device,self.report)
        ready=cleanup.clean(inputs,request["steps"],engine)
        self.report(99,"Làm sạch")
        with self.lock, self.player.lock:
            for i in ids:
                if i in self.enabled:
                    self.toggle_clean(i,False)
                self.alt.pop(i,None)
                self.cleaned[i]=ready[self.stem_keys[i]]
                self.toggle_clean(i,True)
            if self.cache:
                self.cache.update({i:self.cleaned[i] for i in ids},self.enabled)

    def wav(self,index):
        with self.lock:
            source=self.pcm_for(index)
            grid=producer.main_data(self)
            kind=separation.NAMES.get(self.stem_keys[index],self.stem_keys[index])
            fmt=self.out_format
            ext=".flac" if fmt=="flac" else ".wav"
            title=self.data["title"]+" - "+kind+(" - Clean" if index in self.enabled else "")
        choice=self.window.create_file_dialog(FileDialog.SAVE,directory=str(Path.home()/"Downloads"),
            save_filename=title+ext,file_types=(f"{ext[1:].upper()} (*{ext})",))
        if not choice:
            return ""
        dest=Path(choice if isinstance(choice,str) else choice[0])
        if dest.suffix.lower()!=ext:
            dest=Path(str(dest)+ext)
            if dest.exists():
                raise ValueError("Tên đã tồn tại. Chọn tên khác.")
        if dest.resolve()==self.path.resolve():
            raise ValueError("Tên đã tồn tại. Chọn tên khác.")
        media_io.write(dest,source,fmt,grid=grid)
        return str(dest)

    def pcm_for(self,index):
        if index == -1:
            return self.player.pcm
        if not 0 <= index < len(self.stem_keys) or not self.player.stems:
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
        self.monitor_stems()
        self.player.control({"gains":[index < 0 or i == index for i in range(len(self.stem_keys))]})
        self.version+=1

    def isolate(self,index):
        pcm=self.pcm_for(index)
        mix=self.data if self.bus==-1 else self.separated[-1][0]
        def segment(a,b):
            return lambda p,s,wait=True:self.report(round(a+(b-a)*p/100),s,wait)
        mode=mix["mode"] if mix["mode"]!="Fast" else "Balanced"
        cached=self.cache.notes(index,index in self.enabled) if self.cache else None
        data=(cached or {}).get("data") or offline.analyze(pcm,mode,segment(0,53),self.device)
        # Retain the project's timing for MIDI alignment in the DAW.
        data.update(beatgrid.settings(mix))
        for key in ("beatConfidence","meterConfidence"):
            data[key]=mix[key]
        data["title"]=mix["title"]
        percussion=self.stem_keys[index] in producer.KIT
        parts=(cached or {}).get("parts",{})
        if "poly" not in parts:
            parts["poly"]=self.convert("poly",pcm,self.key,True,segment(54,89 if percussion else 98))
        if percussion and "drums" not in parts:
            hits=spectrum.percussion(pcm,self.report)
            if hits:
                pitch={"kick":36,"snare":38,"hh":42,"ride":51,"crash":49,"toms":45}.get(self.stem_keys[index])
                if pitch:
                    for hit in hits:
                        hit["note"]=pitch
                parts["drums"]=dict(notes=hits,engine="DSP · GM")
        self.report(99,"Ghép nốt MIDI")
        with self.lock:
            if self.cache:
                self.cache.notes(index,index in self.enabled,dict(data=data,parts=parts))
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
        notes,engine=offline.notes(pcm,source,progress,self.device)
        return dict(engine=engine,notes=notes)

    def remember(self,d):
        if not self.voice and self.bus==-1:
            self.db.put(self.key,self.path,d)

    def selection(self,arg):
        if not self.data or arg.get("revision")!=self.revision or arg.get("bus",-1)!=self.bus:
            raise ValueError("Chọn bài nhạc trước.")
        data,parts=midi_tools.prepare(self.data,self.parts,self.midi_options)
        groups=clip.select(data,parts,arg["source"],arg.get("tracks",[]),self.delta)
        if self.bus>=0:
            groups=[(separation.NAMES.get(self.stem_keys[self.bus],self.stem_keys[self.bus])+" - "+name,notes) for name,notes in groups]
        return groups

    def report(self,p,stage,wait=True):
        self.progress=p
        if stage!=self.stage:
            self.trace.append(stage)
            self.trace=self.trace[-40:]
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
            self.trace=[]
            self.started=time.monotonic()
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
            if task in workstation.TASKS:
                self.produce(task,path,tmp)
                return
            if task=="cleanup":
                self.cleanup_tracks(path,tmp)
                return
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
                self.mount_tracks(dict(zip(("vocals","bass","drums","other"),result)),
                                  "Hybrid Demucs" if task=="demucs" else "DSP")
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
            project=None if voice else project_cache.Project(key)
            pcm=project.mix(d["duration"]) if project and d else None
            if pcm is None:
                try:
                    pcm=audio.decode(path,tmp/"mix.raw",self.report)
                except (Cancelled,ValueError,OSError):
                    raise
                except Exception as exc:
                    raise ValueError("Tệp hỏng hoặc không giải mã được âm thanh.") from exc
                if project:
                    project.save_mix(pcm)
            stored=project.restore(len(pcm)) if project else None
            hit=d is not None
            source="hum" if voice else ("poly" if not practice_file and mode!="Fast" else None)
            def progress(a,z):
                return lambda p,s,wait=True:self.report(a+round((z-a)*p/100),s,wait)
            if not hit:
                d=offline.analyze(pcm,mode,progress(9,54 if source else 98),self.device)
            saved=project_cache.read(project.path/"grid.json") if project else None
            if isinstance(saved,dict) and saved:
                try:
                    beatgrid.Grid({**d,**saved})
                    d.update(beatgrid.settings(saved))
                except (KeyError,ValueError,TypeError):
                    logging.warning("Invalid grid, restoring analysis")
            elif hit and not d.get("edited") and not d.get("grid_source"):
                beatgrid.refine(d,pcm)
            d.setdefault("calibrated",bool(d.get("edited")))
            d.setdefault("align_bar1",True)
            d.setdefault("tempo_markers",[])
            if stored and not d["calibrated"] and d.get("grid_source")!="drums":
                drums=beatgrid.percussion(stored[0])
                if drums is not None:
                    beatgrid.refine(d,drums,"drums")
            if project:
                project_cache.save(project.path/"grid.json",beatgrid.settings(d))
            parts={}
            notice=""
            if source:
                try:
                    parts[source]=self.convert(source,pcm,key,voice,progress(10 if hit else 54,98))
                    # A free-tempo take often begins with pickup notes. Never discard
                    # them just because a later accent was identified as bar one.
                    if voice and parts[source]["notes"] and parts[source]["notes"][0]["start"]<d["offset"]:
                        d["align_bar1"]=False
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
                self.reset_tracks()
                self.cache=project
                self.midi_options=midi_tools.DEFAULT.copy()
                self.voice=voice
                self.parts=parts
                self.original=deepcopy(d) if voice else None
                self.key,self.path,self.data=key,path,d
                self.mode=mode
                self.player.load(pcm)
                self.sync_click()
                if stored:
                    tracks,clean,enabled=stored
                    meta=project.index
                    # Earlier versions only offered integer formats in UVR Studio.
                    self.mount_tracks(tracks,meta["name"],meta["skipped"],meta["fmt"],restore=True,
                                      studio=meta.get("studio",meta["fmt"]!="float"))
                    self.cleaned=clean
                    for i in enabled:
                        self.toggle_clean(i,True)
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
            if task in ("uvr","uvr6Run","uvrStudio","cleanup","stems","demucs"):
                self.stem_jobs.add(tmp)
                try:
                    self.prune_jobs()
                except OSError:
                    logging.warning("Temporary stem files still in use")
            elif task in ("refine","poly","hum","isolate","pack","outputs","download","drag") or self.abort.is_set():
                self.discard(tmp)
            self.trim_cache()
            self.busy=False
            self.stage=""

    def refine(self,tmp):
        import numpy as np
        pairs=[(key,pcm) for key,pcm in zip(self.stem_keys,self.player.stems)
               if key not in ("vocals","lead","backing","drums","percussion")]
        if not pairs:
            raise ValueError("Không có tín hiệu âm thanh")
        mix=np.memmap(tmp/"refine.raw","f4","w+",shape=self.player.pcm.shape)
        for a in range(0,len(mix),441000):
            self.report(1,"Ghép bass và nhạc cụ")
            piece=slice(a,a+441000)
            mix[piece]=sum((.85 if key=="bass" else 1.)*pcm[piece] for key,pcm in pairs)
        mix.flush()
        result=offline.analyze(mix,"High Accuracy",self.report,self.device)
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

    def trim_cache(self):
        try:
            limit=interface.preferences().get("cacheMB",4096)*2**20
            project=getattr(self,"cache",None)
            project_cache.trim(HOME,limit,project.path if project else None)
        except OSError:
            logging.warning("Local cache busy")

    def discard(self,folder):
        if folder.parent==self.tmp:
            shutil.rmtree(folder,ignore_errors=True)

    def view(self):
        with self.lock:
            d=theory.transpose(self.data,self.delta) if self.data else None
            if d:
                d={**d,"id":self.key,"revision":self.revision,"shift":self.delta,"stems":self.stem_name if self.player.stems else "",
                   "demucs":stems.installed(),"canUndo":bool(self.undo)}
                # Retain the saved 4k envelope for the first paint while detailed layers load.
                d["voice"]=self.voice and self.bus==-1
                d["bus"]=self.bus
                d["stemVersion"]=self.stem_version
                d["stemKeys"]=self.stem_keys.copy()
                d["skipped"]=self.skipped.copy()
                d["cleaned"]=list(self.cleaned)
                d["enabled"]=sorted(self.enabled)
                d["uvr"]=separation.installed()
                d["device"]=self.device
                d["readyStems"]=sorted(i for i in [self.bus,*self.separated] if i>=0)
                d["outputFormat"]=self.out_format
                d["transferFormat"]=producer.transfer_format(self)
                d["processing"]=self.midi_options
                d["grid"]=beatgrid.Grid(d).parts
                d["sampleRate"]=SR
                d["click"]=self.click_on
                d["gain"]=self.click_level
                preview,parts=midi_tools.prepare(self.data,self.parts,self.midi_options)
                if preview is not self.data:
                    filtered=theory.transpose(preview,self.delta)
                    d["preview"]={k:filtered[k] for k in ("chords","bass","melody")}
                d["midi"]={kind:{"engine":part["engine"],"notes":[[n["start"],n["end"],n["note"]+(0 if kind=="drums" else self.delta),n["velocity"]] for n in part["notes"]]}
                           for kind,part in parts.items()}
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
                if d is None:
                    raise ValueError("Không đọc được bản phân tích gốc.")
                d["title"]=old["title"]
            else:
                d=deepcopy(old)
                if a["op"]=="chord":
                    a["name"]=theory.move(a["name"].strip(),-self.delta)
                    a["notes"]=[int(n)-self.delta for n in a.get("notes",[])]
                if a["op"] in ("meta","section"):
                    a["key"]=theory.move(a["key"],-self.delta)
                if a["op"]=="grid":
                    d.update(**a["values"],beats=[],edited=True,beatConfidence=None)
                else:
                    analysis.edit_chords(d,a)
            if a["op"]=="reset":
                d.update(beatgrid.settings(old))
            if beatgrid.settings(d)!=beatgrid.settings(old):
                beatgrid.Grid(d)
                if self.cache:
                    project_cache.save(self.cache.path/"grid.json",beatgrid.settings(d))
                for cached in [*self.separated.values(),*self.alt.values()]:
                    for previous in [cached[0],*cached[3]]:
                        previous.update(beatgrid.settings(d))
                if self.bus!=-1 and not self.voice:
                    self.db.put(self.key,self.path,producer.main_data(self))
            self.remember(d)
            if a["op"]!="grid":
                self.player.listen_to(None)
            if a["op"]=="undo":
                self.undo.pop()
            else:
                self.undo.append(old)
                self.undo=self.undo[-12:]
            self.data=d
            if self.player.monitor and self.monitor_request and self.midi_options["grid"]!="off":
                self.player.listen_to(clip.Monitor(self.selection(self.monitor_request)))
            self.sync_click()
            self.version+=1
            return self.view()

    def save(self,a):
        kind=a["kind"]
        suffix=export.EXT[kind]
        with self.lock:
            direct=kind=="MIDI" and "source" in a
            groups=self.selection(a) if direct else None
            d=theory.transpose(self.data,self.delta)
            if kind=="MIDI" and "project" in a:
                direct=True
                groups=producer.arrangement(self,a["project"]=="chords")
                d=theory.transpose(producer.main_data(self),self.delta)
            if self.bus>=0 and not direct:
                d={**d,"title":d["title"]+" - "+separation.NAMES.get(self.stem_keys[self.bus],self.stem_keys[self.bus])}
        label=(" - "+(groups[0][0] if len(groups)==1 else "Stems")) if direct else ""
        answer=self.window.create_file_dialog(FileDialog.SAVE,directory=str(Path.home()/"Downloads"),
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
        if cmd=="audioStats":
            return self.player.output.stats() if self.player.output else None
        if cmd=="clock":
            return self.player.clock()
        if cmd in workstation.COMMANDS:
            return self.producer_command(cmd,a)
        if cmd=="devices":
            return microphone.devices()
        if cmd in ("micStart","micCancel","micStop"):
            return self.capture(cmd,a)
        if cmd=="micState":
            return self.mic.state()
        if cmd=="monitor":
            with self.lock:
                self.player.listen_to(clip.Monitor(self.selection(a)) if a else None)
                self.monitor_request=a
                return bool(self.player.monitor)
        if cmd=="transcribe":
            if a not in ("poly","hum"):
                raise ValueError("Chế độ chuyển MIDI không hợp lệ.")
            self.start(task=a)
            return
        if cmd=="preferences":
            with self.lock:
                saved=interface.preferences(a)
                if a and "cacheMB" in a and not self.busy:
                    self.trim_cache()
                return saved
        if cmd in ("uvr","cleanup","ab","wav"):
            with self.lock:
                if self.busy or self.capturing or not self.data or a.get("revision")!=self.revision or a.get("stemVersion")!=self.stem_version:
                    raise ValueError("Hãy đợi phân tích xong.")
                if cmd=="uvr":
                    self.start(a,task="uvr")
                    return
                if cmd=="cleanup":
                    if not a["ids"] or any(i not in range(len(self.stem_keys)) for i in a["ids"]):
                        raise ValueError("Chọn bài nhạc trước.")
                    self.start(a,task="cleanup")
                    return
                i=int(a["index"])
                if i not in range(len(self.stem_keys)):
                    raise ValueError("Chọn bài nhạc trước.")
                if cmd=="ab":
                    self.toggle_clean(i,bool(a["clean"]))
                    if self.cache:
                        self.cache.update({},self.enabled)
                    return self.view()
            return self.wav(i)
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
                index=int(a.get("bus",self.bus))
                source=self.pcm_for(index)
                cache=self.cache
                key=cache.source(index,index in self.enabled) if cache else None
            params=[a["start"],a["end"],a["bins"],a.get("style","off")]
            return cache.columns(key,source,*params) if cache else spectrum.columns(source,*params)
        if cmd=="state":
            with self.lock:
                msg,self.message=self.message,""
                return dict(**self.player.state(),msg=msg,version=self.version,busy=self.busy,
                            task=self.task,**self.job_meta(),pause=not self.go.is_set(),stage=self.stage,progress=self.progress)
        if cmd=="view":
            return self.view()
        if cmd=="mode":
            if a in analysis.MODES:
                self.mode=a
        elif cmd=="file":
            choice=self.window.create_file_dialog(FileDialog.OPEN,
                file_types=("Audio / Video (*.mp3;*.wav;*.flac;*.m4a;*.ogg;*.mp4;*.mkv;*.webm)",))
            if choice:
                self.start(choice[0])
        elif cmd=="practice":
            self.start(task="practice")
        elif cmd=="open":
            row=next((s for s in self.db.songs() if s["id"]==a),None)
            if row is None:
                raise ValueError("Bài hát không còn trong thư viện.")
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
                    self.reset_tracks()
                    self.parts={}
                    self.undo=[]
                    self.player.load(None)
                    self.cache=None
                if len(a)==64 and all(c in "0123456789abcdef" for c in a):
                    shutil.rmtree(HOME/"projects-v1"/a,ignore_errors=True)
                self.version+=1
                return self.view()
        elif cmd=="history":
            return self.db.history()
        elif cmd=="system":
            return {**hardware(),"cacheMB":interface.preferences().get("cacheMB",4096),"device":self.device,"uvr":separation.installed(),"folder":str(separation.catalog.default_folder() or "")}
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
            if "gains" in a:
                self.monitor_stems()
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
        self.abort.set()
        self.go.set()
        for recorder in (self.mic,getattr(self,"system_in",None)):
            if recorder is not None:
                try:
                    recorder.close() if recorder is self.mic else recorder.finish()
                except Exception:
                    logging.exception("Recorder shutdown")
        if self.worker:
            self.worker.join(timeout=4)
        self.player.close()
        # Windows cannot delete a mapped file while either A/B version is held.
        self.reset_tracks()
        self.session.cleanup()
