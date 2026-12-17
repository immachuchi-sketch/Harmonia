"""Desktop commands shared between the UVR panel, mixer and piano roll."""
import logging
from pathlib import Path
import time
import uuid
from .bridge import FileDialog
from . import beatgrid, HOME, catalog, ensemble, loopback, media_io, midi_tools, producer, separation

COMMANDS={"uvr6Info","uvr6Run","catalog","link","download","pack","outputs","dragOut","uvrStudio","click","timing","grid",
          "midiClean","systemStart","systemStop","systemCancel","systemTime","reveal"}
TASKS={"uvr6Run","uvrStudio","download","pack","outputs","drag","uvr"}

class Workstation:
    def init_producer(self):
        self.system_in=loopback.SystemRecorder()
        self.midi_options=midi_tools.DEFAULT.copy()
        self.click_level=.22
        self.click_on=False
        self.out_format="float"
        self.cache=None
        self.trace=[]
        self.started=None
        self.uvr6_info=None
        self.last_export=""
        self.drag_ready={}

    def sync_click(self):
        with self.player.lock:
            d=producer.main_data(self)
            self.player.click=(beatgrid.Grid(d),self.click_level) if self.click_on and d else None
            self.player.sync_native()

    def job_meta(self):
        elapsed=time.monotonic()-self.started if self.started else 0
        return dict(elapsed=int(elapsed),eta=round(elapsed*(100-self.progress)/self.progress) if self.busy and 2<self.progress<100 else 0,
                    trace=self.trace[-6:],output=self.last_export)

    def pick_folder(self):
        result=self.window.create_file_dialog(FileDialog.FOLDER)
        if result:
            return Path(result if isinstance(result,str) else result[0])

    def producer_command(self,cmd,a):
        if cmd=="uvr6Info":
            from . import uvr6
            folder=None
            if a=="pick":
                folder=self.pick_folder()
                if folder is None:
                    return self.uvr6_info
            if self.uvr6_info is None or a in ("refresh","pick"):
                self.uvr6_info=uvr6.discover(folder)
            return self.uvr6_info
        if cmd in ("catalog","link"):
            if cmd=="link":
                if self.busy:
                    return
                folder=None if a=="reset" else self.pick_folder()
                if folder or a=="reset":
                    catalog.link(folder)
            return catalog.Library(separation.RUNTIME,separation.CACHE).info()
        if cmd=="reveal":
            import os
            if self.last_export and Path(self.last_export).is_dir():
                os.startfile(self.last_export)
            return
        if cmd=="systemTime":
            return dict(seconds=self.system_in.samples/self.system_in.rate,done=self.system_in.stop_event.is_set())
        if cmd in ("systemStop","systemCancel"):
            try:
                path=self.system_in.finish(cmd=="systemStop")
            finally:
                self.capturing=self.system_in.thread is not None
            if path:
                self.start(path)
            return
        if cmd=="click":
            self.click_on=bool(a["enabled"])
            self.click_level=max(0,min(.8,float(a["gain"])))
            self.sync_click()
            return
        if self.busy or self.capturing:
            raise ValueError("Hãy đợi phân tích xong.")
        if cmd=="systemStart":
            folder=HOME/"Recordings"
            folder.mkdir(exist_ok=True)
            self.player.control({"playing":False})
            name=self.system_in.start(folder)
            self.capturing=True
            return name
        if cmd=="download":
            self.start(a,task=cmd)
            return
        if not self.data or a.get("revision",self.revision)!=self.revision or a.get("stemVersion",self.stem_version)!=self.stem_version:
            raise ValueError("Chọn bài nhạc trước.")
        if cmd in ("timing","grid"):
            with self.lock:
                d=producer.main_data(self)
                if a.get("snap") and a["action"] in ("beat","stretch"):
                    pcm=beatgrid.percussion(dict(zip(self.stem_keys,self.player.stems)))
                    a["position"]=beatgrid.transient(self.player.pcm if pcm is None else pcm,a["position"])
                values=beatgrid.propose(d,a)
                if a.get("preview"):
                    return dict(**values,grid=beatgrid.Grid(values).parts)
                return self.edit(dict(op="grid",values=values))
        if cmd=="midiClean":
            with self.lock:
                self.midi_options=midi_tools.options(a)
                self.version+=1
                return self.view()
        if cmd=="uvr6Run":
            if not self.uvr6_info:
                from .uvr6 import NOT_FOUND
                raise ValueError(NOT_FOUND)
            self.start((self.uvr6_info,a),task=cmd)
        elif cmd=="uvrStudio":
            if a["format"] not in media_io.FORMATS:
                raise ValueError("Format")
            self.start(a,task=cmd)
        elif cmd in ("pack","outputs"):
            folder=self.pick_folder()
            if folder:
                self.start(folder,task=cmd)
        elif cmd=="dragOut":
            from .project_cache import token
            tag=token([self.revision,self.version,self.stem_version,self.bus,self.delta,self.midi_options,a])
            if tag in self.drag_ready and self.drag_ready[tag].is_file():
                from .native import drag_file
                return drag_file(self.window,self.drag_ready[tag])
            self.start((tag,a),task="drag")

    def produce(self,task,request,tmp):
        if task in ("pack","outputs"):
            self.last_export=producer.export_all(self,request,task=="pack")
            self.trace.append("✓ "+Path(self.last_export).name)
            self.message="Đã xuất · "+Path(self.last_export).name
            return
        if task=="drag":
            from .native import drag_file
            tag,a=request
            folder=HOME/"Transfers"/uuid.uuid4().hex
            folder.mkdir(exist_ok=True,parents=True)
            dest=folder/("audio.wav" if a["kind"]=="wav" else "notes.mid")
            path=producer.prepare_drag(self,a,dest)
            self.drag_ready[tag]=path
            self.last_export=str(folder)
            if not drag_file(self.window,path):
                self.message="Tệp đã sẵn sàng. Kéo lại vào FL Studio."
            return
        if task=="uvr6Run":
            from . import uvr6
            info,options=request
            tracks=uvr6.separate(info,options,self.player.pcm,tmp,self.report)
            name="Ensemble" if options["method"]=="ensemble" else options["models"][0].partition(": ")[2]
            self.mount_tracks(tracks,"UVR6 · "+name,fmt="float",studio=True)
            return
        engine=separation.Engine(tmp,self.device,self.report)
        fmt="float"
        if task=="download":
            engine.run(request["key"],[],0,100)
            self.message="Model đã sẵn sàng."
            return
        if task=="uvrStudio":
            tracks=ensemble.studio(engine,self.player.pcm,request)
            fmt=request["format"]
            label="UVR · "+(engine.library.specs[request["model"]][1] if request["view"]=="single" else "Ensemble")
        else:
            tracks=ensemble.split(engine,self.player.pcm,request)
            label=separation.PRO_NAMES[request["engine"]]
        self.report(99,"Ghép các kênh")
        self.mount_tracks(tracks,label+" · "+"/".join(engine.used),engine.skipped,fmt=fmt,studio=task=="uvrStudio")
