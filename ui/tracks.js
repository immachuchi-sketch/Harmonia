"use strict";
Object.assign(paths,{
 vocals:paths.mic,lead:paths.mic,backing:"M6 12a3 3 0 1 0 0-6 3 3 0 0 0 0 6zm12 0a3 3 0 1 0 0-6 3 3 0 0 0 0 6zM1 20q5-12 10 0m2 0q5-12 10 0",
 drums:"M3 8a9 3 0 1 0 18 0 9 3 0 1 0-18 0v9a9 3 0 0 0 18 0V8M6 11l4 8 4-8 4 7M16 3l-6 5",
 percussion:"M3 10h18L14 7h-4zM12 3v16m-5 2 5-3 5 3",
 bass:"M4 7c6-8 15 1 9 7l-8 6M5 7a1.5 1.5 0 1 0 0 3 1.5 1.5 0 1 0 0-3M19 7h.5M19 12h.5",
 guitar:"m13 9 7-7 2 2-7 7c2 5-2 4-3 7-3 9-16 0-8-5 4-2 2-6 9-4zm-5 5a2 2 0 1 0 4 0 2 2 0 0 0-4 0M5 16l3 3",
 piano:"M2 5h20v14H2zM7 5v14m5-14v14m5-14v14M6 5v7h2V5m8 0v7h2V5",
 synth:"M1 12h3q4-17 8 0t8 0h3",
 brass:"M2 10h10l8-5v14l-8-5H6q-4 0 0 4h5M6 8V6m4 2V6",
 woodwinds:"m3 19 16-16 2 2L5 21zM9 11l4 4m1-9 4 4",
 strings:"m1 18 16-16m-6 14 9-10m-6 7c6-1 2 4 1 5-2 0-4 7-8 3s3-6 3-8q1-5 4-2",
 other:"M3 10v4m4-9v14m5-11v8m5-13v18m4-11v4",
 clean:"M10 3l2.2 6.8L19 12l-6.8 2.2L10 21l-2.2-6.8L1 12l6.8-2.2zM19 2v5m-2.5-2.5h5",
 splitTracks:"M3 6h18M3 12h10m-10 6h14"
});
Object.assign(translations,{
 "Tải model":"Downloading model","Nạp model":"Loading model","Khởi tạo":"Starting",
 "Làm sạch":"Cleaning","Thử lại trên CPU":"Retrying on CPU","Tách nhóm nhạc cụ":"Extracting instrument families",
 "Cài UVR bằng install.ps1 -UVR":"Install UVR via install.ps1 -UVR",
 "Không có tín hiệu âm thanh":"No audible signal","Không đủ dung lượng tạm":"Insufficient temporary storage",
 "Chọn ít nhất một bước làm sạch.":"Select at least one cleanup step.","Chưa làm sạch stem.":"Clean the stem first."
});
const engineNames={xl:"SCNet-XL",ft:"HTDemucs · ft",ht:"HTDemucs v4 · 6s",bs:"BS-Roformer",mel:"Mel-Band Roformer",mdx:"MDX23C",scnet:"SCNet",onnx:"MDX-Net · ONNX"};
let splitType="quick",engineKey="ht",bedKey="kim2",splitVocal="bs",levels=[],switchingAudio=false,exportQueue=null;
function trackName(key){
 const titles={vocals:["Giọng hát","Vocals"],lead:["Giọng chính","Lead Vocal"],backing:["Bè","Backing Vocals"],
  bass:["Bass","Bass"],drums:["Trống","Drums"],percussion:["Bộ gõ","Percussion"],guitar:["Guitar","Guitar"],
  piano:["Phím đàn","Keyboards"],strings:["Dây","Strings"],synth:["Synth","Synth"],brass:["Kèn đồng","Brass"],
  woodwinds:["Kèn gỗ","Woodwinds"],other:["Nhạc cụ","Instruments"]};
 if(key==="other"&&d?.stemKeys?.includes("guitar"))return t("Khác","Other");
 const names={instrumental:["Nhạc nền","Instrumental"],kick:["Kick","Kick"],snare:["Snare","Snare"],toms:["Toms","Toms"],hh:["Hi-Hat","Hi-Hat"],ride:["Ride","Ride"],crash:["Crash","Crash"],noreverb:["Khô","Dry"],reverb:["Vang","Reverb"],clean:["Đã sạch","Clean"],bleed:["Âm lẫn","Bleed"],nonoise:["Đã lọc","Denoised"],noise:["Tạp âm","Noise"],nodrums:["Bỏ trống","No drums"],nobass:["Bỏ bass","No bass"],noother:["Phần còn lại","Remainder"]};
 return t(...(titles[key]||names[key]||[key,key]));
}
function sourceStamp(){return {revision:d.revision,stemVersion:d.stemVersion}}
function optionList(items,current){
 return Object.entries(items).map(([key,label])=>`<option value="${key}" ${current===key?"selected":""}>${label}</option>`).join("");
}
function enginePicker(){
 return `<label>${t("Model tách stem","Separation model")}<select class="splitEngine">${optionList(engineNames,engineKey)}</select></label>`;
}
function splitUI(){
 const labels={quick:t("Nhanh · 4 stem","Quick · 4 stems"),standard:t("Tiêu chuẩn · 6 stem","Standard · 6 stems"),extended:t("Mở rộng · tối đa 12","Extended · up to 12")};
 const device=d.device==="Auto"?t("Tự động · CUDA / CPU","Auto · CUDA / CPU"):d.device;
 return `<div class="splitUI"><div class="splitHero"><b>${t("Tách nhạc cụ","Separate stems")}</b><small>${device}</small></div>
 <div class="splitOptions"><label>${t("Chế độ tách","Split mode")}<select class="splitType">${optionList(labels,splitType)}</select></label>
 <label>${t("Giọng hát","Vocals")}<select class="vocPick">${optionList({bs:"BS · 1297",mel:"Mel · 1143"},splitVocal)}</select></label>
 <label>${t("Nhạc nền","Instrumental")}<select class="bedPick">${optionList({kim2:"Kim Inst V2",kim1:"Kim Inst V1 (E)",bs:"BS · 1297",mel:"Mel · 1143"},bedKey)}</select></label>
 ${enginePicker()}<button class="primary" data-stem="start" ${d.uvr?"":"disabled"}>${icon("splitTracks")}${t("Tách stem","Separate")}</button></div>
 <div class="deep"><label><input class="addLead" type="checkbox" ${splitType==="extended"?"checked":""}>${t("Tách giọng chính và bè","Split lead and backing")}</label><label><input class="addKit" type="checkbox">DrumSep · ${t("6 phần","6 pieces")}</label></div>
 <p id="stageInfo"></p>
 <div class="fallback">${d.demucs?`<button class="soft" data-act="demucs">Hybrid Demucs · 4</button>`:""}
 <button class="soft" data-act="stems">${t("Tách nhanh DSP","Fast DSP")} · 4</button></div></div>`;
}
function wireSplit(box){
 const mode=box.querySelector(".splitType"),model=box.querySelector(".splitEngine"),info=box.querySelector("#stageInfo");
 const sync=()=>{
  mode.disabled=model.disabled=!d.uvr;
  if(!d.uvr){info.textContent=t("Cài UVR bằng install.ps1 -UVR. DSP có sẵn ngoại tuyến.","Install with install.ps1 -UVR. DSP works offline.");return}
  const extra=mode.value==="extended"?t("Thêm bè, bộ gõ, dây, synth và kèn nếu có tín hiệu. Tải lần đầu có thể hơn 3 GB.","Adds backing vocals, percussion, strings, synth and winds when audible. Initial downloads can exceed 3 GB."):
   mode.value==="standard"?t("Thêm guitar và phím đàn bằng HTDemucs 6s.","Adds guitar and keys with HTDemucs 6s."):t("Giọng hát, trống, bass và nhạc cụ.","Vocals, drums, bass and other instruments.");
  info.textContent=extra+" "+t("Model tải một lần và lưu trên máy.","Models are downloaded once and cached locally.");
 };
 const voc=box.querySelector(".vocPick");
 const revise=()=>{
  voc.disabled=["bs","mel","mdx","onnx"].includes(model.value)||!d.uvr;
  if(voc.disabled&&d.uvr)voc.innerHTML=optionList({[model.value]:engineNames[model.value]},model.value);
  else voc.innerHTML=optionList({bs:"BS · 1297",mel:"Mel · 1143"},splitVocal);
  sync();
 };
 mode.onchange=()=>{box.querySelector(".addLead").checked=mode.value==="extended";sync()};
 model.onchange=revise;revise();
}
let windowTracks=null;
function mixer(){
 windowTracks=null;
 const el=$("#mixer"),scroll=el.scrollTop;
 if(!d.stems){
  el.innerHTML=splitUI();wireSplit(el);return;
 }
 const skipped=d.skipped?.length?" · "+t("Đã bỏ qua ","Skipped ")+d.skipped.join(", "):"";
 el.innerHTML=`<div class="row mixerHead"><b title="${esc(d.stems+skipped)}">${esc(d.stems)} · ${d.stemKeys.length}${esc(skipped)}</b>
 <button data-uvr="outputs" class="soft">${t("Xuất tất cả","Export all")}</button>
 <button data-stem="resplit" class="soft">${t("Tách lại","Split again")}</button>
 <button data-stem="batch" class="soft">${icon("clean",14)}${t("Làm sạch tất cả","Clean all")}</button>
 <button data-act="refine" class="soft refine" ${busy?"disabled":""}>${t("Phân tích lại từ nhạc cụ","Reanalyze instruments")}</button></div>`;
 const rowHTML=(key,i)=>{
  const selected=d.bus===i,name=trackName(key);
  const title=d.readyStems.includes(i)?t("Mở nốt","Open notes"):t("Cảm âm","Analyze stem");
  const label=t("Dạng sóng","Waveform")+" · "+name;
  const cleaned=d.enabled.includes(i),has=d.cleaned.includes(i);
  const level=levels[i]??100;
  return `<div tabindex="0" data-channel="${i}" class="track ${selected?"currentSource":""}">
   <b title="${name}">${icon(paths[key]?key:'other',16)}<span>${name}</span></b>
   <button data-solo="${i}" aria-label="${t("Nghe riêng","Solo")} ${name}" title="${t("Nghe riêng","Solo")} ${name}">S</button>
   <button data-mute="${i}" aria-label="${t("Tắt","Mute")} ${name}" title="${t("Tắt","Mute")} ${name}">M</button>
   <input class="level" style="--gain:${level/1.5}%" type="range" min="0" max="150" value="${level}" data-level="${i}" title="${level}%" aria-label="${t("Âm lượng","Volume")} ${name}">
   <div class="stemWave"><canvas data-bus="${i}" role="slider" tabindex="0" aria-label="${label}" aria-valuemin="0" aria-valuemax="${d.duration}"></canvas><i class="stemLoop" hidden></i></div>
   <div class="comparison">${has?`<button class="abMode ${cleaned?"active":""}" data-stem="ab" data-id="${i}" aria-pressed="${cleaned}" title="${t("Chuyển giữa gốc và đã làm sạch","Switch original / cleaned")}">${cleaned?t("Đã sạch","Cleaned"):t("Gốc","Raw")}</button>`:""}</div>
   <button class="soft" data-analyze="${i}" aria-label="${title} · ${name}">${title}</button>
   <button data-stem="clean" data-id="${i}" title="${t("Làm sạch","Clean stem")} · ${name}">${icon("clean",15)}<span>${t("Làm sạch","Clean")}</span></button>
   <button data-stem="wav" data-out="wav" data-id="${i}" title="${tr('dragAudio')} · ${name}">${d.outputFormat==="flac"?"FLAC":"WAV"}</button>
   <button data-stem="midi" data-out="stem" data-id="${i}" title="${tr('dragNote')} · ${name}">MIDI</button>
  </div>`;
 };
 el.classList.toggle("hasAB",!!d.cleaned.length);
 const count=d.stemKeys.length;
 if(count<=4){
  el.insertAdjacentHTML("beforeend",d.stemKeys.map(rowHTML).join(""));
  el.scrollTop=scroll;mixState();stemControls();return;
 }
 const step=54,top=document.createElement("div"),bottom=document.createElement("div");
 el.append(top,bottom);
 let range="";
 windowTracks=(y=el.scrollTop)=>{
  const h=el.clientHeight||240,offset=clamp(y,0,Math.max(0,count*step+50-h));
  const a=Math.max(0,Math.floor(offset/step)-1),b=Math.min(count,Math.ceil((offset+h)/step)+1);
  if(range===a+"/"+b)return;
  range=a+"/"+b;
  top.style.flex="0 0 "+a*step+"px";bottom.style.flex="0 0 "+(count-b)*step+"px";
  for(const row of el.querySelectorAll(".track")){
   const i=+row.dataset.channel;
   if(i<a||i>=b)row.remove();
  }
  let anchor=bottom;
  for(let i=b-1;i>=a;i--){
   let row=el.querySelector('[data-channel="'+i+'"]');
   if(!row){
    anchor.insertAdjacentHTML("beforebegin",rowHTML(d.stemKeys[i],i));
    row=anchor.previousElementSibling;
    row.style.flex="0 0 "+step+"px";
    connectLane(row.querySelector(".stemWave canvas"));
    if(busy)for(const button of row.querySelectorAll("button"))button.disabled=true;
   }
   anchor=row;
  }
  mixState();drawStems();drawSelection();
 };
 windowTracks(scroll);el.scrollTop=scroll;
}
$("#mixer").addEventListener("scroll",()=>windowTracks?.(),{passive:true});
new ResizeObserver(()=>{if(tab==="mixer")windowTracks?.()}).observe($("#mixer"));
function cleanDialog(id){
 const all=id===undefined;
 const ids=all?d.stemKeys.map((_,i)=>i):[id];
 const settings=[
  ["dry",t("Khử vang và tiếng vọng","De-reverb and de-echo"),"UVR · VR Arch"],
  ["denoise",t("Lọc tạp âm","De-noise"),"UVR · VR Arch"],
  ["bleed",t("Giảm âm lẫn","Suppress bleed"),"Mel-Band Roformer"],
  ["highpass",t("Lọc âm siêu trầm","High-pass filter"),t("30 Hz · trừ bass và trống","30 Hz · skips bass and drums")],
  ["gate",t("Giảm nhiễu khoảng nghỉ","Adaptive noise gate"),t("Giữ nguyên thời gian","Preserve timing")],
  ["peak",t("Chuẩn hóa đỉnh thực","True peak normalization"),"−1 dBTP · 4×"]];
 const name=all?t("Tất cả","All stems"):trackName(d.stemKeys[id]);
 modal(t("Làm sạch","Clean")+" · "+name,`<div class="cleanup">${settings.map(([k,title,desc])=>
  `<label><input type="checkbox" value="${k}" ${k==="highpass"?"checked":!d.uvr&&["dry","denoise","bleed"].includes(k)?"disabled":""}><b>${title}</b><small>${desc}</small></label>`).join("")}</div>
  <p>${t("Mỗi lần bắt đầu từ bản gốc. Bấm Gốc / Đã sạch ở từng hàng để so sánh trước khi xuất.","Each pass starts from the original. Toggle Raw / Cleaned on a row to compare before export.")}</p>`+
  (!d.uvr?`<p>${t("Cài UVR bằng install.ps1 -UVR","Install UVR with install.ps1 -UVR")}</p>`:""),
  async()=>{
   const steps=$$(".cleanup input:checked:not(.lg-ui *)").map(x=>x.value);
   if(!steps.length)throw Error(t("Chọn ít nhất một bước làm sạch.","Select at least one cleanup step."));
   await api("cleanup",{...sourceStamp(),ids,steps});await poll();
  },t("Làm sạch","Clean"));
}
async function exportStem(i){
 exportQueue={...sourceStamp(),i};
 try{
  await selectBus(i);
  if(d?.bus===i&&!busy)await finishExport();
 }catch(e){exportQueue=null;throw e}
}
async function finishExport(){
 const request=exportQueue;exportQueue=null;
 if(!request||d?.revision!==request.revision||d?.stemVersion!==request.stemVersion||d?.bus!==request.i)return;
 midiSource=d.midi.drums?"drums":"poly";setupRoll();pianoRoll();
 if(!noteTotal)return toast(tr("noNotes"));
 await saveMidi();
}
async function trackAction(el){
 const {stem,id}=el.dataset,i=Number(id);
 if(busy||switchingAudio)return;
 if(stem==="resplit"){
  if(d.stems?.startsWith("UVR6 · "))return showTab("uvr6");
  modal(t("Tách lại","Split again"),splitUI()+`<p>${t("Kết quả mới sẽ thay các stem tạm. Hãy xuất trước nếu cần giữ bản cũ.","New stems replace session edits. Export any changes first.")}</p>`);
  wireSplit($("dialog"));return;
 }
 if(stem==="start"){
  const parent=el.closest(".splitUI");
  splitType=parent.querySelector(".splitType").value;engineKey=parent.querySelector(".splitEngine").value;
  await prefs({split:splitType,engine:engineKey});
  bedKey=parent.querySelector(".bedPick").value;
  if(!parent.querySelector(".vocPick").disabled)splitVocal=parent.querySelector(".vocPick").value;
  await api("uvr",{...sourceStamp(),mode:splitType,engine:engineKey,vocal:splitVocal,instrumental:bedKey,kit:parent.querySelector(".addKit").checked,lead:parent.querySelector(".addLead").checked});$("dialog").close();return poll();
 }
 if(stem==="clean"||stem==="batch")return cleanDialog(id===undefined?undefined:i);
 if(stem==="midi")return exportStem(i);
 if(stem==="wav"){
  const path=await api("wav",{...sourceStamp(),index:i});
  if(path)trackStatus(t("Đã lưu ","Saved ")+path.split(/[\\/]/).pop());
 }
 if(stem==="ab"){
  switchingAudio=true;
  try{
   const active=solo.slice(),silence=muted.slice();
   receive(await api("ab",{...sourceStamp(),index:i,clean:!d.enabled.includes(i)}));
   solo=active;muted=silence;showTab("mixer");mixState();
  }finally{switchingAudio=false}
 }
}
$("#mixer").addEventListener("input",e=>{
 const input=e.target;if(!input.matches("[data-level]"))return;
 levels[+input.dataset.level]=+input.value;input.title=input.value+"%";
 input.style.setProperty("--gain",input.value/1.5+"%");
 if(monitoring)monitor(false);
 control({gains:mixState()});
});

