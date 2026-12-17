let lastPaint=-Infinity;
let latest=0,reading=false,frame=0,scrubbing=false,ready=false,job=null,refreshTimer;
let commands=Promise.resolve(),pending=0,queued=null;
function syncClock(time,explicitSeek=false){
 if(!d||scrubbing)return;
 time=clamp(time,0,d.duration);
 if((playing||explicitSeek)&&follow&&!panDrag&&performance.now()>frozenUntil&&(time<left||time>=left+span)){
  const next=clamp(time-span*.10,0,Math.max(0,d.duration-span));
  if(Math.abs(next-left)>.0001){left=next;redraw()}
 }
 if(ci!==chordAt(time)||lastBar!==barAt(time))highlight(time);
 cursor(time);
}
function animate(now){
 frame=0;
 if(!d||!playing||document.hidden)return;
 const elapsed=now-lastPaint;
 if(elapsed<1000/60-.8){frame=requestAnimationFrame(animate);return}
 lastPaint=elapsed>80?now:Math.max(now-5,lastPaint+1000/60);
 if(!reading&&!pending&&!scrubbing){
  reading=true;
  const stamp=latest,song=d.revision;
  api("clock").then(time=>{
   if(stamp!==latest||song!==d?.revision||!playing||pending||scrubbing)return;
   if(pos!==time){pos=time;syncClock(time)}
  }).catch(error).finally(()=>reading=false);
 }
 frame=requestAnimationFrame(animate);
}
function applyState(s,explicitSeek=false){
 if(!playing||!s.playing||explicitSeek||!frame)pos=s.pos;
 playing=s.playing;rate=s.speed;
 if(s.error)toast(s.error);
 syncPlay();
 if(d){
  // Polls carry transport status only while the audio clock is running.
  if(!playing||!frame||explicitSeek)syncClock(pos,explicitSeek);
  for(const el of [$("#timeline"),$("#notes"),...document.querySelectorAll(".stemWave canvas")]){
   el.setAttribute("aria-valuenow",pos.toFixed(3));el.setAttribute("aria-valuetext",precise(pos));
  }
  if(playing&&!frame&&!document.hidden)frame=requestAnimationFrame(animate);
 }
}
function control(change){
 // Keep the bridge in input order. Coalesce high-rate pointer moves.
 const stamp=++latest;pending++;
 if(queued&&Object.keys(change).every(k=>["seek","volume","gains"].includes(k))){
  Object.assign(queued.change,change);queued.stamp=stamp;pending--;return commands;
 }
 const task={change,stamp};
 queued=Object.keys(change).every(k=>["seek","volume","gains"].includes(k))?task:null;
 commands=commands.catch(()=>{}).then(async()=>{
  if(queued===task)queued=null;
  try{
   const s=await api("play",task.change);
   if(latest===task.stamp)applyState(s,"seek" in task.change);
  }finally{pending--}
 });
 return commands;
}
function loopInfo(){
 pressed($("#loop"),ab);$("#loopInfo").hidden=!ab;$("#help").hidden=!!ab;
 if(ab)$("#loopInfo").innerHTML=`A ${precise(ab[0])} – B ${precise(ab[1])} ${icon("close",14)}`;
 drawSelection();
}
async function loop(v){
 if(v&&!(v[0]>=0&&v[1]<=d.duration&&v[1]-v[0]>.08))throw Error(t("Kiểm tra mốc A và B. Vùng lặp cần dài hơn 80 ms.","Check A and B. The loop must be longer than 80 ms."));
 await control({loop:v,...(v?{seek:v[0]}:{})});
 ab=v;loopInfo();
}
function seekChord(index){
 // The chord table suppresses tiny fragments straddling a bar. Jump to the
 // first visible occurrence there, while keeping exact onsets on the timeline.
 const cell=tab==="bars"&&document.querySelector('#bars [data-chord="'+index+'"]');
 return seek(cell?+cell.dataset.at:cs(index).start);
}
function seek(time){
 frozenUntil=0;
 let change={seek:clamp(time,0,d.duration)};
 if(ab&&(time<ab[0]||time>=ab[1])){ab=null;change.loop=null;loopInfo()}
 return control(change);
}
function zoom(mult){
 [left,span]=playlist.zoom(left,span,d.duration,mult,clamp((pos-left)/span,0,1));
 frozenUntil=performance.now()+1150;hideTip();redraw();
}
const listen=notes=>api("listen",{notes,instrument:inst});
function syncMute(){
 const el=$("[data-act=mute]"),off=+val("vol")===0;
 el.innerHTML=icon(off?"mute":"speaker",18);pressed(el,off);
 $("#vol").style.setProperty("--volume",val("vol")+"%");
 window.syncGlassRanges?.();
}
async function action(key){
 const i=ci;
 switch(key){
  case "mic":return openMic();
  case "saveMidi":return saveMidi();
  case "monitor":return monitor(!monitoring);
  case "fullRoll":return expandRoll(!document.body.classList.contains("expanded"));
  case "rail":
   if(slim.matches)setRail(!document.body.classList.contains("railOpen"));
   else{rail=!rail;setRail(rail);await prefs({rail})}
   break;
  case "language":return language(lang==="vi"?"en":"vi");
  case "file":case "practice":case "stems":case "demucs":case "pause":case "cancel":case "switch":
   await api(key);if(key==="file"||key==="practice"||key==="switch")closeOverlay();return;
  case "refine":return modal(t("Phân tích lại","Reanalyze recording"),`<p>${t("Dùng bass và nhạc cụ để thay chuỗi hợp âm. Giữ lại tempo, giai điệu và cấu trúc. Có thể hoàn tác.","Replace chords and bass using the instrumental stems. Keep tempo, melody and song sections. This can be undone.")}</p>`,()=>api("refine"),t("Phân tích","Analyze"));
  case "history":return history();
  case "appearance":{
   const root=document.documentElement;
   const next=root.dataset.glass==="clear"?"smoked":"clear";
   root.dataset.glass=(await prefs({glass:next})).glass;
   break;
  }
  case "system":return system();
  case "close":if(!$("#accept").disabled)$("dialog").close();return;
  case "play":return control({playing:!playing});
  case "prev":if(voiceMode())return seek(rollParts[0][Math.max(0,vocalIndex-1)].start);return seekChord(Math.max(0,i-1));
  case "next":if(voiceMode())return seek(rollParts[0][Math.min(rollParts[0].length-1,vocalIndex+1)].start);return seekChord(Math.min(d.chords.length-1,i+1));
  case "loop":return loopDialog();
  case "loopOff":await loop(null);$("dialog").close();break;
  case "mute":{
   let v=$("#vol");if(+v.value){lastvol=+v.value;v.value=0}else v.value=lastvol;
   return v.oninput();
  }
  case "zoomout":return zoom(1.6);
  case "zoomin":return zoom(.625);
  case "fit":return zoom(Infinity);
  case "roman":roman=!roman;pressed($("#roman"),roman);buildGrid();ci=-1;highlight(pos);break;
  case "meta":return metadata();
  case "edit":await control({playing:false});return chordEditor();
  case "preview":return listen(cs(i).notes);
  case "export":return exportDialog();
  case "undo":return edit({op:"undo"});
  case "tools":
   await control({playing:false});
   return modal(tr("tools"),repeatBtn(t("Căn theo phách","Quantize to beats"),"beat")+repeatBtn(t("Căn theo ô nhịp","Quantize to bars"),"bar")+
    repeatBtn(t("Sửa đoạn và giọng tại con trỏ","Edit section and local key"),"section")+repeatBtn(t("Khôi phục nhận diện ban đầu","Restore original analysis"),"reset")+
    `<p>${t("Các thay đổi được lưu cục bộ. Nhấn Ctrl+Z để hoàn tác.","Changes are saved locally. Press Ctrl+Z to undo.")}</p>`);
  case "section":return section(firstAt(d.sections,pos));
  case "split":case "merge":case "reset":case "beat":case "bar":
   await edit({op:["beat","bar"].includes(key)?"quantize":key,unit:key,i,time:pos});$("dialog").close();break;
 }
}
document.addEventListener("click",async e=>{
 const el=e.target.closest("button,[data-at]");if(!el||el.disabled)return;
 const p=el.dataset;
 if(p.stem)return trackAction(el);
 if($("dialog").open&&["demucs","stems"].includes(p.act))$("dialog").close();
 if(p.act)return action(p.act);
 // Keep the last separator selected, including a return from the stem mixer.
 if(p.tab==="uvr")return showTab($("#uvrEngine [data-engine][aria-pressed=true]").dataset.engine);
 if(p.tab)return showTab(p.tab);
 if(p.engine&&el.closest("#uvrEngine"))return showTab(p.engine);
 if(p.analyze!==undefined)return selectBus(+p.analyze).catch(error);
 if(p.inst){inst=p.inst;return diagram()}
 if(p.note)return listen([+p.note]);
 if(p.at!==undefined)return seek(+p.at);
 if(p.open){
  closeOverlay();
  if(p.open!==d?.id)return api("open",p.open);
  return seek(0);
 }
 if(p.del)return modal(t("Gỡ bài khỏi thư viện","Remove track from library"),`<p>${t("Xóa bản phân tích và lịch sử của bài này. Tệp gốc vẫn được giữ.","Remove local analysis and history for this track? The source file stays on your computer.")}</p>`,async()=>{
  const current=p.del===d?.id;receive(await api("remove",p.del));if(current)await prefs({last:"",first:false});
 },t("Gỡ bài","Remove"));
 if(p.solo!==undefined||p.mute!==undefined)return mix(p.solo!==undefined?"solo":"mute",+(p.solo??p.mute));
 if(p.suggest){
  await control({playing:false});
  const info=await api("describe",p.suggest),i=ci;
  await listen(info.notes);
  modal(t("Thử ","Try ")+p.suggest,`<p>${info.notes.map(note).join(" · ")}</p><p>${t(`Thay ${cs(i).name} bằng ${p.suggest} tại ${precise(cs(i).start)}?`,`Replace ${cs(i).name} with ${p.suggest} at ${precise(cs(i).start)}?`)}</p>`,()=>edit({i,op:"chord",name:p.suggest}),t("Áp dụng","Apply"));
 }
});
$("#search").oninput=()=>{renderList();if(busy)updateJob()};
$("#mode").onchange=async()=>{const m=val("mode");await api("mode",m);$("#switch").hidden=!d||m===d.mode};
$("#speed").onchange=e=>control({speed:+e.target.value});
$("#pitch").onchange=e=>control({pitch:+e.target.value});
$("#shift").onchange=async e=>{try{await edit({op:"transpose",value:+e.target.value})}finally{e.target.value=d.shift}};
$("#vol").oninput=()=>{syncMute();return control({volume:+val("vol")/100})};
$("#scrub").onpointerdown=()=>{scrubbing=true};
$("#scrub").oninput=()=>{const time=+val("scrub")*d.duration/100000;cursor(time);seek(time)};
for(const name of ["pointerup","pointercancel","lostpointercapture"])$("#scrub").addEventListener(name,()=>{scrubbing=false;syncClock(pos)});
$("#bars").onwheel=()=>manualScroll=performance.now()+2800;
$("#notes").onclick=e=>seek(pinned(left+clamp((e.offsetX-34)/($("#notes").clientWidth-34),0,1)*span));
$("#bars").ondblclick=async e=>{
 let el=e.target.closest("[data-chord]");if(!el)return;
 await seek(+el.dataset.at);await action("edit");
};
const wave=$("#timeline");
const timeAt=e=>clamp(left+e.offsetX/waveW*span,0,d.duration);
function hideTip(){$("#tip").hidden=$("#hoverLine").hidden=true}
connectLane(wave,true);
wave.onpointerleave=hideTip;
function showTip(e){
 if(!d)return;
 const time=timeAt(e),c=cs(chordAt(time)),s=d.sections[firstAt(d.sections,time)],tip=$("#tip");
 const section=e.offsetY>=23&&e.offsetY<46;
 let info=section?`${localized(s.label)}   ${s.key} ${s.scale}   ${pct(s.confidence)}`:voiceMode()?`${precise(time)}   ${note(rollParts[0][vocalAt(time)].note)}`:`${c.name}   ${c.roman}   ·   ${precise(c.start)} – ${precise(c.end)}   ·   ${pct(c.confidence)}`;
 if(syncMode){
  const beat=timeToBeat(time),n=parseInt(d.meter);
  const ix=Math.floor(beat);
  info=(ix>=0?(1+Math.floor(ix/n))+" · "+(1+ix%n)+"   ":"")+time.toFixed(4)+" s   ·   "+segment(time,"time").bpm.toFixed(3)+" BPM";
 }
 const target=tip.querySelector("[data-readout]")||tip;
 if(target.textContent!==info)target.textContent=info;
 tip.hidden=false;$("#hoverLine").hidden=false;
 tip.style.left=clamp(e.offsetX+11,3,waveW-tip.offsetWidth-3)+"px";
 tip.style.top=Math.max(8,Math.min(50,wave.clientHeight-76))+"px";$("#hoverLine").style.transform=`translateX(${e.offsetX}px)`;
};
wave.ondblclick=async e=>{
 if(e.offsetY<23)return loop(null);
 if(syncMode)return;
 const time=timeAt(e);await control({playing:false});await seek(time);
 if(e.offsetY<46)section(firstAt(d.sections,time));else if(voiceMode())$("#voiceHear").click();else chordEditor();
};
document.ondragover=e=>{e.preventDefault();$("#drop").hidden=false};
document.ondragleave=e=>{if(!e.relatedTarget)$("#drop").hidden=true};
document.addEventListener("drop",e=>{e.preventDefault();$("#drop").hidden=true});
document.addEventListener("keydown",e=>{
 if($("dialog").open)return;
 if(e.defaultPrevented||!e.ctrlKey&&e.target.closest?.("[data-glass-popup],[role=menu],[role=listbox],.lg-ui")&&["Space","ArrowRight","ArrowLeft","ArrowDown","ArrowUp","Home","End","Escape","Enter"].includes(e.code))return;
 if(producerKeys(e))return;
 if(e.key==="Escape"){expandRoll(false);closeOverlay();return}
 if(e.ctrlKey&&e.code==="KeyS"&&d){e.preventDefault();if(!$("#saveMidi").disabled)action("saveMidi");return}
 if(e.ctrlKey&&e.code==="KeyO"){e.preventDefault();if(!busy)action("file");return}
 if(e.target.matches?.("input,select")||!d||slim.matches&&document.body.classList.contains("railOpen"))return;
 if(e.target.matches("canvas")&&["ArrowLeft","ArrowRight","Home","End"].includes(e.key)){
  e.preventDefault();return seek(e.key==="Home"?0:e.key==="End"?d.duration:pos+(e.key==="ArrowLeft"?-1:1)*(e.shiftKey?1:.1));
 }
 let key=e.ctrlKey?e.code==="KeyZ"&&d.canUndo?"undo":null:({Space:"play",ArrowLeft:"prev",ArrowRight:"next",KeyE:"edit",KeyL:"loop",Equal:"zoomin",Minus:"zoomout"})[e.code];
 if(key){e.preventDefault();if(!e.repeat||key!=="play")action(key)}
});
let resizeTimer;
new ResizeObserver(()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(redraw,34)}).observe($("main"));
function updateJob(){
 if(!job)return;
 const s=job;
 $("#pack").disabled=busy;
 $("#recordOut").disabled=busy;
 $("#cleanMidi").disabled=busy;
 $("#job").hidden=!busy;
 if(busy){
  $("#stage").textContent=message(s.stage||tr("hold"));$("#percent").textContent=s.progress+"%"+(s.eta?" · ~"+clock(s.eta):"");
  const cli=s.task==="uvr6Run";
  $("#pause").hidden=cli;
  if(cli&&s.progress===10){
   $("progress").removeAttribute("value");$("#percent").textContent=clock(s.elapsed||0);
  }else $("progress").value=s.progress;
  $("#pause").textContent=tr(s.pause?"resume":"pause");
 }
 for(const el of $$('[data-stem]:not([data-stem="start"]),[data-act="switch"],[data-act="stems"],[data-act="demucs"],[data-act="refine"],[data-act="practice"],[data-act="file"],#mode,#shift,#bus,[data-analyze],[data-open],[data-del],[data-act=mic],#source'))el.disabled=busy;
 for(const el of document.querySelectorAll('[data-stem="start"]'))el.disabled=busy||!d?.uvr;
 refreshMidi();
}
async function poll(){
 try{
  const stamp=latest;
  const s=await api("state"),changed=s.busy!==busy||s.progress!==job?.progress||s.stage!==job?.stage||s.pause!==job?.pause;
  const done=busy&&!s.busy;
  busy=s.busy;job=s;
  if(done&&!s.msg&&!s.error)window.lgJobDone?.(s.task);
  if(done&&s.task==="download")openUVR(true);
  if(s.version>version){
   receive(await api("view"));
   if($("dialog").open&&busy===false&&$("#fields #chord"))$("dialog").close();
  }
  if(s.msg&&s.version===version){
   if(s.msg==="Đã mở từ bộ nhớ đệm"){if(d)trackStatus(message(s.msg))}
   else toast(s.msg);
  }
  if(!busy&&loadingSource&&s.task===loadingSource&&s.msg){loadingSource="";midiSource="arrangement";setupRoll();redraw()}
  if(changed){updateJob();syncUVRJob(s);uvrSix.sync()}
  if(s.busy&&s.task==="uvr6Run"&&s.progress===10)$("#percent").textContent=clock(s.elapsed||0);
  if(!busy&&s.output)lastOutput=s.output;
  if(!busy&&exportQueue&&!pickingBus&&(!s.msg||d.bus===exportQueue.i))await finishExport();
  if(!busy&&s.msg&&exportQueue)exportQueue=null;
  if(stamp===latest&&!pending)applyState(s);
 }catch(e){error(e)}
 finally{clearTimeout(refreshTimer);refreshTimer=setTimeout(poll,document.hidden?650:playing?66:busy?100:230)}
}
function frameState(zoom,material){
 const root=document.documentElement;
 root.dataset.desktop=material;
 css(root,"maximized",zoom);
 const el=$('[data-win="max"]');
 hint(el,zoom?t("Khôi phục","Restore"):t("Phóng to","Maximize"));
 hint($('[data-win="min"]'),t("Thu nhỏ","Minimize"));
 hint($('[data-win="close"]'),t("Đóng cửa sổ","Close window"));
}
async function setupFrame(){
 const chrome=window.pywebview?.api?.chrome;
 if(!chrome)return;
 const state=await chrome("state");
 frameState(state.zoom,state.material);
 const root=document.documentElement;
 const syncSurface=()=>chrome(root.dataset.glass==="smoked"?"studio":"glass");
 new MutationObserver(syncSurface).observe(root,{attributes:true,attributeFilter:["data-glass"]});
 syncSurface();
 for(const btn of $$("[data-win]"))btn.onclick=()=>{
  if(btn.dataset.win==="close")clearTimeout(refreshTimer);
  return chrome(btn.dataset.win);
 };
 for(const side of ["n","e","s","w","ne","nw","se","sw"]){
  const edge=document.createElement("div");
  edge.className=side;edge.style.cursor=side+"-resize";
  edge.onpointerdown=e=>{if(e.button===0){e.preventDefault();chrome(side)}};
  $("#edges").append(edge);
 }
 if(state.regions)root.classList.add("nativeDrag");
 // Draggable regions consume their own events. Also handle padding and
 // runtimes that have not applied the region setting on first navigation.
 for(const el of $$("header,#chrome")){
  const canDrag=e=>!e.target.closest("button,input,select,.lg-ui")&&e.button===0;
  el.onpointerdown=e=>{if(canDrag(e))chrome("drag")};
  el.ondblclick=e=>{if(canDrag(e))chrome("max")};
 }
}
async function boot(){
 if(ready)return;ready=true;
 setupFrame().catch(error);
 window.mountOptics?.();

 $$("[data-icon]").forEach(el=>el.innerHTML=icon(el.dataset.icon));
 for(const el of [$("#shift"),$("#pitch")])el.innerHTML=Array.from({length:25},(_,i)=>i-12).map(n=>`<option value="${n}">${n>0?"+":""}${n}</option>`).join("");
 $("#speed").innerHTML=[.5,.65,.75,.85,1,1.1,1.25,1.5].map(n=>`<option value="${n}">${n}×</option>`).join("");
 $("#shift").value=$("#pitch").value=0;
 const settings=await prefs(null);
 // New desktop libraries start on Acrylic. Retain saved choices on upgrades.
 if(window.upgradeFields&&settings.first&&!settings.last)settings.glass="clear";
 document.documentElement.dataset.glass=settings.glass;
 engineKey=settings.engine||"ht";splitType=settings.split||"quick";
 units=settings.ruler||"bars";snapGrid=settings.snap||"none";follow=settings.follow!==false;
 setWaves(settings.waveform);
 lang=settings.language==="en"?"en":"vi";rail=settings.rail;
 setRail(!slim.matches&&rail);translate();syncMute();receive(await api("view"));
 document.body.classList.add("ready");
 window.mountControls();
 try{
  const prior=songs.find(x=>x.id===settings.last);
  if(prior)await api("open",prior.id);
  else if(settings.first&&songs.length===0){
   await prefs({first:false,glass:settings.glass});await api("practice");
  }
 }finally{poll()}
}
window.addEventListener("pywebviewready",boot);
if(window.pywebview?.api?.call)boot();


