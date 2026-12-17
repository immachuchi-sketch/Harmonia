Object.assign(paths,{
 mic:"M9 5a3 3 0 0 1 6 0v7a3 3 0 0 1-6 0zM5 10v2a7 7 0 0 0 14 0v-2M12 19v3M9 22h6",
 more:"M5 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2M12 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2M19 11a1 1 0 1 0 0 2 1 1 0 0 0 0-2",
 expand:"M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5",
 shrink:"M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5",
 phones:"M3 14v-2a9 9 0 0 1 18 0v2M5 12h2v8H5q-2 0-2-2v-4q0-2 2-2M19 12h-2v8h2q2 0 2-2v-4q0-2-2-2",
 stop:"M6 6h12v12H6z"
});
Object.assign(strings,{
 mic:["Thu giọng","Record voice"],micTrack:["Bản thu tạm","Temporary take"],
 micHint:["Thu tiếng ngân thành MIDI","Record a tune as MIDI"],
 saveMidi:["Lưu MIDI","Save MIDI"],saveHint:["Lưu nốt trong Piano roll (.mid) · Ctrl+S","Save the piano roll as .mid · Ctrl+S"],
 otherExport:["Xuất MIDI nhiều kênh, MusicXML và các định dạng khác","Export multitrack MIDI, MusicXML and other formats"],
 source:["Nguồn nốt để nghe và lưu MIDI","Note source for playback and MIDI export"],
 drums:["Nhịp trống","Drum hits"],poly:["Audio → MIDI","Audio → MIDI"],hum:["Ngân nga → MIDI","Hum → MIDI"],arrangement:["Bản phối","Arrangement"],
 fullRoll:["Mở rộng Piano roll","Expand piano roll"],compact:["Thu gọn Piano roll","Collapse piano roll"],
 monitorShort:["Nghe MIDI","MIDI preview"],monitor:["Chuyển giữa âm gốc và nốt MIDI khi phát","Switch playback between the original audio and MIDI"],
 toAudio:["Nghe âm gốc","Hear original"],noNotes:["Chưa có nốt. Chọn nguồn khác hoặc thu lại rõ hơn.","No notes. Try another source or record a clearer take."],
 transcribing:["Đang nhận dạng nốt…","Detecting notes…"],midiBusy:["Đang chuẩn bị…","Preparing…"],
});
Object.assign(translations,{
 "Nhận dạng nhịp trống":"Detecting drum hits","Ghép nốt MIDI":"Assembling MIDI notes","Chế độ chuyển MIDI không hợp lệ.":"Invalid transcription mode.",
 "Chưa tìm thấy nốt. Thử bản thu rõ hơn hoặc chọn nguồn khác.":"No notes found. Try a clearer recording or another source.",
 "Nốt vượt giới hạn MIDI. Giảm mức dịch tông.":"Note out of MIDI range. Reduce transposition.",
 "Không chuyển được MIDI. Hãy chọn lại nguồn trong Piano roll.":"Could not convert to MIDI. Select the source again in the piano roll.",
 "Không mở được mic. Kiểm tra thiết bị và quyền truy cập mic.":"Cannot open the microphone. Check your device and microphone permissions.",
 "Mic bị ngắt. Hãy thu lại.":"Microphone disconnected. Record again.",
 "Mất dữ liệu âm thanh. Hãy thu lại.":"Audio dropped out. Record again.",
 "Mic đang thu.":"The microphone is recording.","Chưa có bản thu.":"No recording available.",
 "Hãy thu ít nhất nửa giây.":"Record for at least half a second.",
 "Không lưu được bản thu. Kiểm tra dung lượng trống.":"Cannot save this take. Check free disk space."
});
const layerKeys=["chords","bass","melody"];
// The legend, canvas and playback overlay all use the same layer identity.
const notePalette={};
function setNotePalette(color){
 document.documentElement.classList.toggle("pitch-colors",color);
 Object.assign(notePalette,Object.fromEntries(layerKeys.map(key=>{
 const base=getComputedStyle(document.documentElement).getPropertyValue("--note-"+key).trim();
 const lit=base.replace(/[0-9a-f]{2}/gi,hex=>Math.round(parseInt(hex,16)*.63+255*.37).toString(16));
  return [key,{base,lit}];
 })));
}
try{setNotePalette(localStorage.getItem("pitch-colors")==="true")}catch{setNotePalette(false)}
function rollTone(index){
 if(midiSource==="arrangement")return layerKeys[index];
 const bus=d.stemKeys[d.bus];
 if(bus==="bass")return "bass";
 if(midiSource==="hum"||["vocals","lead","backing"].includes(bus))return "melody";
 return "pitch";
}
function noteTone(tone,n){
 if(tone!=="pitch")return notePalette[tone];
 // Unlabelled transcription has no instrument roles. Color by register only.
 return n<48?notePalette.bass:n<65?notePalette.chords:notePalette.melody;
}
let midiSource="arrangement",trackFlags=[true,true,true],monitoring=false,loadingSource="",midiSaving=false;
let rollParts=[],noteTotal=0,activeGroups=[];
function sourceOptions(){
 $("#source").innerHTML=(d?.midi.drums?["drums","poly","hum","arrangement"]:["poly","hum","arrangement"]).map(k=>`<option value="${k}">${tr(k)}</option>`).join("");
 $("#source").value=midiSource;
}
function setupRoll(){
 if(!d)return;
 if(d.midi[loadingSource])loadingSource="";
 monitoring=d.monitor;
 const part=d.midi[midiSource],arranged=midiSource==="arrangement";
 sourceOptions();
 const legend=$("#legend");
 if(arranged){
  delete legend.dataset.tone;legend.removeAttribute("title");legend.style.removeProperty("--note-color");
  const titles=[tr("bars"),"Bass",tr("melody")];
  legend.innerHTML=layerKeys.map((k,i)=>`<button type="button" data-layer="${i}" style="--note-color:${notePalette[k].base}" ${i===0?'data-out="chords"':""} ${d[k].length?"":"disabled"} aria-pressed="${trackFlags[i]&&d[k].length>0}">${titles[i]}</button>`).join("");
  rollParts=layerKeys.map((k,i)=>trackFlags[i]?(d.preview||d)[k]:[]);
  activeGroups=layerKeys.filter((k,i)=>trackFlags[i]&&d[k].length);
 }else{
  const tone=rollTone(0);
  legend.dataset.tone=tone;
  legend.style.setProperty("--note-color",notePalette[tone]?.base||"transparent");
  legend.title=tone==="pitch"?t("Màu theo cao độ · đỏ trầm, vàng trung, xanh cao","By pitch · red low, gold mid, blue high"):tone==="bass"?"Bass":tr("melody");
  const raw=part?.notes||[];
  let latest=0;
  rollParts=[raw.map(([start,end,note,velocity])=>({start,end,note,velocity,latest:latest=Math.max(latest,end)}))];
  activeGroups=[];
  legend.textContent=part?`${raw.length.toLocaleString(lang)} ${t("nốt",raw.length===1?"note":"notes")}  ·  ${message(part.engine)}`:tr("transcribing");
 }
 noteTotal=rollParts.reduce((a,items)=>a+items.reduce((b,n)=>b+(n.notes?n.notes.length:1),0),0);
 refreshMidi();syncInspector();
}
function refreshMidi(){
 if(!d)return;
 const blocked=busy||loadingSource||!noteTotal;
 $("#saveMidi").disabled=!!blocked||midiSaving;
 $("#monitor").disabled=!!blocked;
 $("#source").disabled=busy||!!loadingSource;
 pressed($("#monitor"),monitoring);
 $("#monitor").innerHTML=icon("phones",16)+`<span>${tr(monitoring?"toAudio":"monitorShort")}</span>`;
 hint($("#saveMidi"),`${tr("saveHint")} · ${tr(midiSource)} · ${noteTotal}`);
 const empty=$("#noteStatus");
 empty.hidden=!!noteTotal&&!loadingSource;
 empty.textContent=loadingSource?tr("transcribing"):tr("noNotes");
}
const clipArg=()=>({revision:d.revision,bus:d.bus,source:midiSource,tracks:activeGroups});
async function monitor(on,playNow=true){
 if(!d)return;
 const rev=d.revision;
 const state=await api("monitor",on?clipArg():null);
 if(d?.revision===rev){monitoring=d.monitor=state;refreshMidi();if(on&&playNow&&!playing)await control({playing:true})}
}
async function saveMidi(){
 if(!d||$("#saveMidi").disabled)return;
 midiSaving=true;refreshMidi();
 try{
  const path=await api("export",{kind:"MIDI",...clipArg()});
  if(path)trackStatus(t("Đã lưu ","Saved ")+path.split(/[\\/]/).pop());
 }finally{midiSaving=false;refreshMidi()}
}
$("#source").onchange=async()=>{
 const value=val("source"),prev=midiSource;
 if(monitoring)await monitor(false);
 midiSource=value;
 if(value!=="arrangement"&&!d.midi[value]){
  loadingSource=value;
  try{await api("transcribe",value)}
  catch(e){loadingSource="";midiSource=prev;error(e)}
 }
 setupRoll();redraw();
};
$("#legend").onclick=async e=>{
 const btn=e.target.closest("[data-layer]");if(!btn||btn.disabled)return;
 const i=+btn.dataset.layer;
 if(trackFlags[i]&&activeGroups.length===1){trackStatus(t("Giữ lại ít nhất một lớp nốt.","Keep at least one note layer."));return}
 trackFlags[i]=!trackFlags[i];
 setupRoll();pianoRoll();
 if(monitoring)await monitor(noteTotal>0,false);
};
function expandRoll(on){
 css(document.body,"expanded",on);
 const btn=$("#fullRoll");pressed(btn,on);
 btn.innerHTML=icon(on?"shrink":"expand");hint(btn,tr(on?"compact":"fullRoll"));
 requestAnimationFrame(redraw);
}
let micTimer=0,micSession=0,recording=false;
async function openMic(){
 if(busy||$("dialog").open)return;
 if(d)await control({playing:false});
 const devices=await api("devices");
 const serial=++micSession;
 const list=devices.map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join("");
 const dlg=$("dialog");
 const caption=t("Ngân nga một giai điệu, mỗi lần một nốt. Thu tối đa 5 phút. Hãy lưu MIDI trước khi đổi bài hoặc thoát vì bản thu chỉ dùng tạm.","Hum one note at a time, for up to five minutes. Save the MIDI before switching tracks or quitting. This take is temporary.");
 const startLabel=t("Bắt đầu thu","Start recording"),stopLabel=t("Dừng và tạo MIDI","Stop and convert");
 modal(t("Thu giọng thành MIDI","Record voice to MIDI"),`<label>${t("Micrô","Microphone")}
  <select id="micDevice"><option value="">${t("Mic mặc định của Windows","Windows default input")}</option>${list}</select></label>
  <div class="micPanel"><div class="micTop"><span id="micStatus">${t("Chưa thu","Ready")}</span><output id="micTime">0:00</output></div>
  <div id="meter" role="meter" aria-label="${t("Mức âm","Mic level")}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><i></i></div></div>
  <p>${caption}</p>`,async()=>{
   $("#formError")?.remove();
   if(recording){
    clearTimeout(micTimer);recording=false;
    try{await api("micStop");return true}
    catch(e){await api("micCancel");reset();throw e}
   }
   const state=await api("micStart",val("micDevice")===""?null:+val("micDevice"));
   if(serial!==micSession||!dlg.open){await api("micCancel");return false}
   recording=true;
   $("#micDevice").disabled=true;
   $(".micPanel").classList.add("recording");
   $("#accept").textContent=stopLabel;
   $(".buttons [data-act=close]").textContent=t("Hủy bản thu","Discard");
   watch(state);
   return false;
  },startLabel);
 function reset(){
  $("#micDevice").disabled=false;
  $(".micPanel").classList.remove("recording");
  $("#micStatus").textContent=t("Chưa thu","Ready");$("#micTime").textContent="0:00";
  $("#meter i").style.transform="scaleX(0)";
  $("#accept").textContent=startLabel;$(".buttons [data-act=close]").textContent=tr("close");
 }
 function watch(state){
  if(!recording||serial!==micSession)return;
  if(state.error){recording=false;api("micCancel");reset();error(state.error);return}
  $("#micTime").textContent=clock(state.seconds);
  $("#micStatus").textContent=state.limit?t("Đã đủ 5 phút","Five-minute limit"):t("Đang thu","Recording");
  $("#meter i").style.transform=`scaleX(${state.level})`;
  $("#meter").setAttribute("aria-valuenow",Math.round(state.level*100));
  if(!state.limit)micTimer=setTimeout(async()=>{
   try{watch(await api("micState"))}
   catch(e){if(recording){recording=false;await api("micCancel");reset();error(e)}}
  },65);
 }
 dlg.addEventListener("close",()=>{
  ++micSession;clearTimeout(micTimer);
  if(recording){recording=false;api("micCancel")}
 },{once:true});
}
let vocalIndex=-1,vocalKey="";
function voiceMode(){return tab==="roll"&&midiSource==="hum"&&!!rollParts[0]?.length}
function vocalAt(time){
 const list=rollParts[0],n=firstAt(list,time);
 return list[n].end<=time&&n<list.length-1?n+1:n;
}
function vocalInfo(time){
 if(!voiceMode())return;
 const list=rollParts[0],n=vocalAt(time),v=list[n],active=time>=v.start&&time<v.end;
 if(vocalKey===`${n}-${active}`)return;
 vocalIndex=n;vocalKey=`${n}-${active}`;
 const pitch=note(v.note);
 $("#voiceName").textContent=pitch;
 $("#voiceTitle").textContent=active?t("Nốt hiện tại","Current note"):time<v.start?t("Nốt tiếp theo","Next note"):t("Nốt cuối","Last note");
 $("#voiceWhen").textContent=`${precise(v.start)} – ${precise(v.end)}`;
 $("#voiceNumber").textContent=`${n+1} / ${list.length}`;
 $("#voiceVelocity").textContent=`MIDI ${v.note}   ·   ${(440*2**((v.note-69)/12)).toFixed(1)} Hz`;
 $("#voiceValue").textContent=v.velocity;
 $("#velocity i").style.transform=`scaleX(${v.velocity/127})`;
 drawKeys($("#voiceKeys"),[v.note]);
 const key=$("#voiceKeys .root");if(key)css(key,"sounding",active);
}
function syncInspector(){
 const vocal=voiceMode();
 if(d){
  const p=$("#phrase");
  const lead=vocal?rollParts[0].slice(0,6).map(x=>note(x.note)):d.progression;
  const title=vocal?t("Giai điệu","Melody"):tr(d.progressionConfidence?"progression":"opening");
  p.innerHTML=lead.length?icon("progression")+`<span>${title}</span>`+lead.map((v,i)=>(i?icon("right",13):"")+`<b>${esc(v)}</b>`).join(""):"";
  p.title=lead.join(" → ")+(vocal?"":" · "+tr("repeat")+" "+pct(d.progressionConfidence));
  css(p,"overflow",p.scrollWidth>p.clientWidth);
  hint($('[data-act=prev]'),vocal?t("Nốt trước (←)","Previous note (←)"):tr("prev"));
  hint($('[data-act=next]'),vocal?t("Nốt sau (→)","Next note (→)"):tr("next"));
 }
 $("#inspector").hidden=vocal;
 $("#voiceInspector").hidden=!vocal;
 vocalKey="";
 if(vocal){
  $("#voiceLabel").textContent=t("Lực nhấn","Velocity");
  hint($("#voiceHear"),t("Nghe nốt này","Listen to note"));
  vocalInfo(pos);
 }
}
$("#voiceHear").onclick=()=>api("listen",{instrument:"Piano",notes:[rollParts[0][vocalIndex].note]});

