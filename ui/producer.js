Object.assign(paths,{pin:"M8 3h8l-1 7 4 4v1H5v-1l4-4-1-7M12 15v6",miniWin:"M3 5h18v14H3zM12 11h7v6h-7z",computer:"M4 5h16v10H4zM9 19h6M12 15v4M7 10h2l1-2 2 4 1-2h4",flag:"M5 21V4c5-4 9 4 15 0v10c-6 4-10-4-15 0",clickBeat:"M4 20h15L14 4h-5L4 20zm7-4 8-13M8 16h7",tidy:"M3 6h11M18 6h3M3 12h3m4 0h11M3 18h9m4 0h5M14 4v4h4V4zM6 10v4h4v-4zm6 6v4h4v-4z",package:"M3 7h7l2 2h9v11H3zM12 3v10m-3-3 3 3 3-3",dots:"M8 5h.1M8 12h.1M8 19h.1M16 5h.1M16 12h.1M16 19h.1"});
Object.assign(strings,{
 pinTop:["Luôn ở trên cùng","Always on top"],miniWin:["Trình phát thu gọn","Mini player"],recordOut:["Thu âm hệ thống","Record system audio"],
 half:["Giảm nửa BPM","Halve BPM"],double:["Nhân đôi BPM","Double BPM"],downbeat:["Đặt phách 1 tại con trỏ","Set beat 1 at playhead"],
 clickBeat:["Máy đếm nhịp · C","Metronome · C"],clickLevel:["Âm lượng máy đếm nhịp","Metronome volume"],
 flPack:["FL Pack","FL Pack"],pack:["Xuất gói FL Studio · Ctrl+E","Export FL Studio pack · Ctrl+E"],cleanMidi:["Chỉnh nhịp và lọc nốt MIDI","MIDI quantize and cleanup"],dragAudio:["Bấm để lưu, kéo WAV vào FL Studio","Click to save or drag WAV to FL Studio"],dragNote:["Bấm để lưu, kéo MIDI vào FL Studio","Click to save or drag MIDI to FL Studio"],chordMidi:["MIDI hợp âm","Chords only"],fullMidi:["MIDI toàn bài","Full mix MIDI"]
});
const pop=$("#producePop");
let focusedStem=0,dragPoint=null,preventNext=0,tidyTimer=0,cleanSerial=0;
function syncProducer(){
 pressed($("#clickBeat"),d.click);
 const fx=d.processing;
 $("#miniTitle").textContent=d.key+" "+d.scale+"   ·   "+d.bpm.toFixed(3)+" BPM";
 pressed($("#cleanMidi"),!!fx&&(fx.minimum>0||fx.grid!=="off"||fx.scale!=="off"));
 $("#miniWin").disabled=false;
 const count=d.stemKeys.length;
 const depth=d.transferFormat==="float"?"32-bit float":"24-bit";
 const contents=count
  ?t(`${count} WAV ${depth} · ${count+2} MIDI · Chords.txt\nƯu tiên bản đã làm sạch của từng stem.`,`${count} WAV (${depth}) · ${count+2} MIDI · Chords.txt\nUses cleaned stems when available.`)
  :t("Full Mix.mid · Chords.mid · Chords.txt\nTách stem trước nếu muốn thêm WAV và MIDI từng kênh.","Full Mix.mid · Chords.mid · Chords.txt\nSeparate stems first to include WAV and MIDI for each stem.");
 hint($("#pack"),tr("pack")+"\n"+contents+"\n"+(d.align_bar1?t("Căn WAV và MIDI về ô 1","WAV and MIDI aligned to bar 1"):t("Giữ phần đầu bài","Keep lead-in")));
 if(focusedStem>=d.stemKeys.length)focusedStem=0;
}
function showTools(anchor,html,target){
 if(target){target.innerHTML=html;return}
 if(pop.matches(":popover-open"))pop.hidePopover();
 pop.innerHTML=html;
 pop.showPopover();
 const box=anchor.getBoundingClientRect();
 pop.style.left=clamp(box.right-pop.offsetWidth,12,innerWidth-pop.offsetWidth-12)+"px";
 pop.style.top=clamp(box.bottom+6,12,innerHeight-pop.offsetHeight-12)+"px";
}
function beatTools(target){
 showTools($("#beatMenu"),`<div class="popTitle">${tr("clickLevel")}</div><input id="tickGain" aria-label="${tr("clickLevel")}" type="range" min="0" max="80" value="${Math.round(d.gain*100)}">
 <div class="deep"><button class="soft" data-tempo="half">÷2</button><button class="soft" data-tempo="double">×2</button><button class="soft" data-tempo="beat">${icon("flag",14)}${t("Đặt phách 1","Set beat 1")}</button></div>`,target);
 $("#tickGain").oninput=e=>toggleClick(d.click,+e.target.value/100);
}
async function toggleClick(enable=!d.click,gain=d.gain){
 d.click=enable;d.gain=gain;pressed($("#clickBeat"),enable);await api("click",{enabled:enable,gain});
}
function midiTools(target){
 const state=d.processing;
 const off=t("Tắt","Off");
 showTools($("#cleanMidi"),`<div class="popTitle">${tr("cleanMidi")}</div>
  <label>${t("Căn nhịp","Quantize")}<select id="quant">${optionList({off,"16":"1/16","8":"1/8","4":"1/4","8T":"1/8T"},state.grid)}</select></label>
  <label>${t("Khóa âm giai","Scale lock")} · ${esc(d.key)}<select id="scaleMode">${optionList({off,snap:t("Nắn nốt","Snap"),filter:t("Lọc nốt","Filter")},state.scale)}</select></label>
  <label>${t("Độ dài tối thiểu","Min note length")}<output id="lengthValue">${state.minimum} ms</output></label>
  <input aria-label="${t("Độ dài tối thiểu","Min note length")}" id="minLength" type="range" min="0" max="150" value="${state.minimum}">
  <div class="deep">${["chords","full"].map(k=>`<button class="soft" data-out="${k}" data-clip="${k}" title="${tr("dragNote")}">${icon("dots",16)}${tr(k==="full"?"fullMidi":"chordMidi")}</button>`).join("")}</div>`,target);
 const refresh=()=>{
  const minimum=+val("minLength"),rev=d.revision,bus=d.bus,serial=++cleanSerial;
  $("#lengthValue").textContent=minimum+" ms";
  const opt={grid:val("quant"),scale:val("scaleMode"),minimum,...sourceStamp()};
  clearTimeout(tidyTimer);
  tidyTimer=setTimeout(async()=>{
   if(d?.revision!==rev||bus!==d.bus)return;
   const playingNotes=monitoring;
   const view=await api("midiClean",opt);
   if(serial!==cleanSerial||d?.revision!==rev||bus!==d.bus)return;
   receive(view);
   if(playingNotes)await monitor(noteTotal>0,false);
  },65);
 };
 $("#quant").onchange=$("#scaleMode").onchange=$("#minLength").oninput=refresh;

}
async function exportPack(){
 if(!d||busy)return;
 await api("pack",sourceStamp());await poll();
}
async function voiceLoop(){
 if(busy)return;
 closeOverlay();
 let active=false,timer;
 const dlg=$("dialog");
 modal(tr("recordOut"),`<div class="sysIn">${icon("computer",26)}<b id="systemClock">0:00</b></div><p id="systemLabel">${t("Thu âm thanh đang phát qua thiết bị mặc định của Windows, tối đa 60 phút. Bản thu được lưu trên máy. Đóng để hủy.","Record the default Windows output for up to 60 minutes. Saved locally. Close to discard.")}</p>`,async()=>{
  if(active){
   clearInterval(timer);
   await api("systemStop");active=false;await poll();return true;
  }
  const name=await api("systemStart");
  if(!dlg.open){await api("systemCancel");return false}
  active=true;$("#systemLabel").textContent=name;$("#accept").textContent=t("Dừng và phân tích","Stop and analyze");
  timer=setInterval(async()=>{
   if(!active)return;
   const state=await api("systemTime");if(!active||!$("#systemClock"))return;
   $("#systemClock").textContent=clock(state.seconds);
   if(state.done){clearInterval(timer);$("#accept").click()}
  },300);
  return false;
 },t("Bắt đầu thu","Start recording"));
 dlg.addEventListener("close",()=>{clearInterval(timer);if(active){active=false;api("systemCancel")}}, {once:true});
}
$("#recordOut").onclick=voiceLoop;
$("#pinTop").onclick=async()=>{await window.pywebview.api.chrome("pin");pressed($("#pinTop"),$("#pinTop").getAttribute("aria-pressed")!=="true")};
$("#miniWin").onclick=async()=>{
 if(!d)return;
 closeOverlay();
 const mini=document.body.classList.toggle("mini");
 pressed($("#miniWin"),mini);await window.pywebview.api.chrome("mini");
 setTimeout(redraw,150);
};
$("#cleanMidi").onclick=()=>midiTools();
$("#beatMenu").onclick=()=>beatTools();
window.studioTools={beatTools,midiTools,exportDialog};
$("#clickBeat").onclick=()=>toggleClick();
$("#pack").onclick=exportPack;
document.addEventListener("click",async e=>{
 const b=e.target.closest("button");if(!b||b.disabled)return;
 if(b.id==="linkUVR"){
  modelsUV=await api("link","pick");
  if(modelsUV)$("#linkedUVR").textContent=modelsUV.folder||"—";
  if(tab==="uvr")renderUVR();
  return;
 }
 if(!d)return;
 if(b.dataset.tempo&&!busy){
  const v=await api("timing",{action:b.dataset.tempo,position:pos,snap:syncMode&&snapAttack,...sourceStamp()});
  receive(v);if(pop.matches(":popover-open"))pop.hidePopover();window.closeStudioTools?.();
 }
 if(b.dataset.clip){
  const path=await api("export",{...sourceStamp(),kind:"MIDI",project:b.dataset.clip});
  if(path)toast(t("Đã lưu MIDI","MIDI saved"));
 }
});
for(const ev of ["focusin","pointerdown"])$("#mixer").addEventListener(ev,e=>{
 const row=e.target.closest("[data-channel]");
 if(!row)return;
 focusedStem=+row.dataset.channel;$$(".focusedRow").forEach(x=>x.classList.remove("focusedRow"));row.classList.add("focusedRow");
});
function producerKeys(e){
 if(!d||(e.target.matches?.("input,select,textarea")&&!e.target.matches?.(".level"))||e.altKey||e.metaKey)return false;
 const k=e.code;
 const active=e.target.closest?.("[data-channel]")||document.activeElement?.closest?.("[data-channel]");
 if(active)focusedStem=+active.dataset.channel;
 let task;
 if(e.ctrlKey&&k==="KeyE")task=exportPack;
 else if(!e.ctrlKey&&k==="KeyT")task=tapTempo;
 else if(!e.ctrlKey&&k==="KeyC")task=()=>toggleClick();
 else if(!e.ctrlKey&&k==="KeyL")task=()=>loop(ab?null:[0,d.duration]);
 else if(!e.ctrlKey&&tab==="mixer"&&d.stems&&["KeyM","KeyS"].includes(k))task=()=>mix(k==="KeyM"?"mute":"solo",focusedStem);
 if(!task)return false;
 e.preventDefault();if(!e.repeat)task();return true;
}
document.addEventListener("pointerdown",e=>{
 preventNext=0;
 const b=e.target.closest("[data-out]");
 if(e.button||!b||busy||!d||b.disabled)return;
 dragPoint={x:e.clientX,y:e.clientY,b};
});
document.addEventListener("pointermove",async e=>{
 if(!dragPoint||!(e.buttons&1)||Math.hypot(e.clientX-dragPoint.x,e.clientY-dragPoint.y)<5)return;
 const b=dragPoint.b;dragPoint=null;
 const kind=b.dataset.out;
 if(pop.matches(":popover-open"))pop.hidePopover();
 window.closeStudioTools?.();
 const req={kind,index:+(b.dataset.id??-1),...sourceStamp(),...(kind==="roll"?clipArg():{})};
 preventNext=performance.now()+700;
 await api("dragOut",req);await poll();
});
for(const event of ["pointerup","pointercancel","blur"])window.addEventListener(event,()=>dragPoint=null);
document.addEventListener("click",e=>{
 if(performance.now()<preventNext&&e.target.closest("[data-out]")){e.preventDefault();e.stopImmediatePropagation();preventNext=0}
},true);
