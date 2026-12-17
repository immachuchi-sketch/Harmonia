function showTab(k){
 if(k!=="roll")expandRoll(false);
 $("#fullRoll").hidden=k!=="roll";
 tab=k;
 const sourceTools=k==="uvr"||k==="uvr6";
 css(document.body,"mixing",k==="mixer"||sourceTools);
 css(document.body,"uvrOpen",sourceTools);
 for(const el of $$("[data-tab]"))pressed(el,el.dataset.tab===(sourceTools?"uvr":k));
 $("#uvrEngine").hidden=!sourceTools;
 if(sourceTools)for(const el of $$("#uvrEngine [data-engine]"))pressed(el,el.dataset.engine===k);
 for(const id of ["bars","roll","mixer","uvr","uvr6"])$("#"+id).hidden=k!==id;
 syncInspector();if(d)timeline();
 if(k==="roll")pianoRoll();
 if(k==="mixer"){windowTracks?.();drawStems()}
 if(k==="uvr")openUVR();
 if(k==="uvr6")uvrSix.open();
 if(k==="bars"){previousBeat=-1;followBar($(".bar.now"));cursor(pos)}
}
function mixState(){
 const gains=d.stemKeys.map((_,k)=>(!solo.some(Boolean)||!!solo[k])&&!muted[k]?(levels[k]??100)/100:0);
 $$(".track").forEach(row=>{
  const i=+row.dataset.channel;
  pressed(row.querySelector("[data-solo]"),solo[i]);pressed(row.querySelector("[data-mute]"),muted[i]);css(row,"off",!gains[i]);
 });
 return gains;
}
function mix(type,i){
 if(monitoring)monitor(false);
 const flags=type==="solo"?solo:muted;flags[i]=!flags[i];
 control({gains:mixState()});
}
function modal(title,body,fn=null,save=t("Lưu","Save")){
 const dialog=$("dialog");
 $("#modalTitle").textContent=title;$("#fields").innerHTML=body;
 $("#accept").hidden=!fn;$("#accept").textContent=save;submit=fn;
 if(window.openStudioModal)return window.openStudioModal();
 if(!dialog.open){dialog.showModal();morphDialog(dialog)}
 dialog.scrollTop=0;
 $("#fields input:not(:disabled),#fields select:not(:disabled),#fields button:not(:disabled)")?.focus({preventScroll:true});
}
$("form").onsubmit=async e=>{
 e.preventDefault();if(!submit)return;
 const b=$("#accept");b.disabled=true;
 try{const done=await submit();if(done!==false)$("dialog").close()}catch(e){error(e)}finally{b.disabled=false}
};
const field=(text,id,initial,attrs="")=>`<label>${text}<input id="${id}" value="${esc(initial)}" ${attrs}></label>`;
const select=(text,id,opts,v)=>`<label>${text}<select id="${id}">${opts.map(x=>`<option value="${esc(x)}" ${x===v?"selected":""}>${esc(localized(x))}</option>`).join("")}</select></label>`;
const repeatBtn=(text,act,off=false)=>`<button type="button" class="soft" data-act="${act}" ${off?"disabled":""}>${text}</button>`;
async function edit(p){receive(await api("edit",p))}
function chordEditor(){
 const i=ci,c=cs(i);
 modal(t("Sửa hợp âm","Edit chord"),field(t("Tên hợp âm","Chord symbol"),"chord",c.name,'required maxlength="16"')+
 field(t("Nốt MIDI cách nhau bởi dấu cách","Voicing in MIDI notes, separated by spaces"),"voicing",c.notes.join(" "))+
 field(t("Bắt đầu (giây)","Start (seconds)"),"begin",c.start,'type="number" required step="any" min="0" '+(i===0?'disabled':''))+
 `<p>${t("Đổi tên để xếp lại nốt. Nhập N cho khoảng lặng.","Change the symbol to regenerate the voicing. Enter N for silence.")}</p>
 <div class="twocol">${repeatBtn(t("Chia tại con trỏ","Split at playhead"),"split",pos<=c.start+.049||pos>=c.end-.049)}${i<d.chords.length-1?repeatBtn(t("Gộp với ô sau","Merge next"),"merge"):""}</div>`,
 ()=>{
  const notes=val("voicing").trim().split(/[ ,]+/).filter(Boolean).map(Number);
  if(notes.some(n=>!Number.isInteger(n)))throw Error(t("Dùng số nguyên cho nốt MIDI.","MIDI notes must be integers."));
  return edit({op:"chord",i,name:val("chord"),notes,start:+val("begin")});
 });
 $("#chord").oninput=()=>{$("#voicing").value=""};
}
function keyInputs(s){return `<div class="twocol">${select(tr("key"),"key",names,s.key)}${select(t("Thang âm","Scale"),"scale",["Major","Minor"],s.scale)}</div>`}
function section(i){
 const s=d.sections[i];
 modal(tr("section"),select(t("Cấu trúc","Section name"),"label",["Intro","Verse","Chorus","Bridge","Drop","Outro","Đoạn chính"],s.label)+keyInputs(s)+
 `<p>${tr("confidence")}<br>${tr("section")} ${pct(s.confidence)} · ${tr("key")} ${pct(s.keyConfidence)}</p>`,
 ()=>edit({op:"section",i,label:val("label"),key:val("key"),scale:val("scale")}));
}
function metadata(){
 modal(t("Thông tin bản nhạc","Track details"),keyInputs(d)+`<div class="twocol">`+
 field("BPM","bpm",d.bpm.toFixed(3),'type="number" required min="25" max="300" step="any"')+
 select(tr("meter"),"meter",["2/4","3/4","4/4","5/4","6/8","7/8","12/8"],d.meter)+`</div>`+
 field(t("Vạch ô nhịp đầu tiên (giây)","First bar line (seconds)"),"offset",d.offset,'type="number" required min="-60" step="any"')+
 `<p>${tr("confidence")}<br>${tr("key")} ${pct(d.keyConfidence)} · BPM ${pct(d.beatConfidence)} · ${tr("meter")} ${pct(d.meterConfidence)}</p>`,
 ()=>edit({op:"meta",key:val("key"),scale:val("scale"),bpm:+val("bpm"),meter:val("meter"),offset:+val("offset")}));
}
function exportDialog(format="MIDI"){
 modal(t("Xuất bản nhạc","Export track"),select(t("Định dạng","Format"),"kind",["MIDI","MusicXML","Chord Sheet","JSON","CSV","TXT"],format)+
 [["chords",tr("bars")],["bass","Bass"],["melody",tr("melody")]].map(([k,l])=>`<label class="check">
 <input type="checkbox" name="track" value="${k}" ${d[k].length?"checked":"disabled"}>${l} <small>${d[k].length}</small></label>`).join("")+
 `<p>${d.mode==="Fast"?t("Chọn Cân bằng để lấy thêm bass và giai điệu. ","Use Balanced for bass and melody. "):""}${t("Xuất theo tông hiển thị và tempo của bài. Tốc độ và cao độ nghe thử chỉ dùng khi phát.","Exports use the displayed key and song tempo. Speed and pitch only affect listening.")}</p>`,
 async()=>{
  const tracks=$$("[name=track]:checked").map(el=>el.value);
  if(!tracks.length)throw Error(t("Chọn ít nhất một phần để xuất.","Select at least one track."));
  const path=await api("export",{kind:val("kind"),tracks});if(!path)return false;trackStatus(t("Đã lưu ","Saved ")+path.split(/[\\/]/).pop());
 },t("Chọn nơi lưu","Save as…"));
 $("#kind").onchange=()=>$$("[name=track]").forEach(el=>{
  const sheet=val("kind")==="Chord Sheet";el.disabled=sheet||!d[el.value].length;
  el.checked=sheet?el.value==="chords":!el.disabled;
 });
 if(format==="Chord Sheet")$("#kind").onchange();
}
async function language(next){
 if(lang===next)return;
 await prefs({language:next});applyLanguage(next);
}
function applyLanguage(next){
 if(lang===next)return;
 clearFeedback();lang=next;translate();renderList();fillTrack();
 if(ab)loopInfo();syncMute();updateJob();
}
async function system(){
 const s=await api("system"),root=document.documentElement;
 let savedGlass=root.dataset.glass||"smoked",savedWave=waveStyle;
 // The legacy diagnostic shell uses its native select. The desktop shell
 // mounts a single SDK switch and retains the same stored mode names.
 const solidLabel=t("Nền tối đặc","Solid Dark");
 const glassField=window.upgradeFields
  ? `<div class="appearance"><span>${t("Giao diện","Appearance")}</span>
     <label class="check"><input id="solidDark" type="checkbox" aria-label="${solidLabel}" ${savedGlass==="smoked"?"checked":""}>${solidLabel}<small id="glassStatus">Liquid Glass</small></label></div>`
  : `<label>${t("Chế độ kính","Glass mode")}<select id="glass"><option value="smoked">${t("Studio đơn sắc","Studio Monochrome")}</option><option value="clear">${t("Liquid Glass trong suốt","Clear Liquid Glass")}</option></select></label>`;
 modal(tr("settings"),`<div class="twocol"><label>${t("Ngôn ngữ","Language")}<select id="locale"><option value="vi" ${lang==="vi"?"selected":""}>Tiếng Việt</option><option value="en" ${lang==="en"?"selected":""}>English</option></select></label>
 ${glassField}</div>
 <div class="twocol"><label>${t("Kiểu sóng nhạc","Waveform style")}<select id="waveStyle"><option value="off">Off</option><option value="color">Color map</option><option value="multiband">Multiband</option></select></label>
 <label title="${t("Giữ bài đang mở và các stem đã lưu","Excludes the open song and saved stems")}">${t("Cache âm thanh và sóng","Audio and waveform cache")}<select id="cacheMB">${[512,1024,2048,4096,8192,16384].map(v=>`<option value="${v}" ${s.cacheMB===v?"selected":""}>${v<1024?v+" MB":v/1024+" GB"}</option>`).join("")}</select></label></div>
 ${d?'<canvas aria-hidden="true" id="stylePreview"></canvas>':""}
 <label class="check"><input type="checkbox" id="noteColors" ${root.classList.contains("pitch-colors")?"checked":""}>${t("Tô màu nốt theo lớp nhạc","Color notes by layer")}</label>
 <p>${esc(s.cpu)}<br>${s.cores} ${t("luồng","threads")} · RAM ${s.ram} GB<br>${esc(message(s.gpu))}<br>${s.cuda?t("Đã cài môi trường CUDA","CUDA runtime installed"):t("Chưa cài môi trường CUDA","CUDA runtime unavailable")}</p>`+
 '<div class="twocol">'+enginePicker()+select(t("Xử lý AI trong phiên này","AI processor for this session"),"device",s.cuda?["Auto","CPU","CUDA"]:["Auto","CPU"],s.device)+'</div>'+
 `<div class="uvSource"><button class="soft" type="button" id="linkUVR">${tr("linkModels")} UVR</button><span id="linkedUVR">${esc(s.folder||"—")}</span></div><p>${t("Auto dùng CUDA cho bài từ 3 phút nếu có. Thay đổi áp dụng cho lần phân tích mới. Chế độ Nhanh chỉ dùng DSP.","Auto uses CUDA for tracks over three minutes when available. Changes apply to new analyses. Fast mode uses DSP only.")}</p>
 <p>Harmonia ${s.version} · ${t("Xử lý cục bộ","Local processing")}<br>${t("Space để phát hoặc dừng. ← và → để chuyển hợp âm. Nhấn E để sửa, L để lặp.","Space to play or pause. ← and → to change chord. E to edit, L to loop.")}</p>`,
 async()=>{
  const language=val("locale"),glass=root.dataset.glass;
  await api("device",val("device"));
  engineKey=$("dialog .splitEngine").value;if(d)d.device=val("device");
  const saved=await prefs({language,glass,cacheMB:+val("cacheMB"),waveform:val("waveStyle"),engine:engineKey});
  const color=$("#noteColors").checked;
  try{localStorage.setItem("pitch-colors",String(color))}catch{}setNotePalette(color);
  savedWave=saved.waveform;
  root.dataset.glass=savedGlass=saved.glass;
  applyLanguage(saved.language);if(d){setupRoll();pianoRoll();mixer()}
 });
 const style=$("#waveStyle");style.value=savedWave;style.onchange=()=>{setWaves(style.value);stylePreview()};
 requestAnimationFrame(stylePreview);
 const dark=$("#solidDark");
 if(dark){
  const indicator=$("#glassStatus");
  indicator.hidden=dark.checked;
  dark.onchange=()=>{
   root.dataset.glass=dark.checked?"smoked":"clear";
   indicator.hidden=dark.checked;
  };
 }else{
  const tint=$("#glass");
  tint.value=savedGlass;
  tint.onchange=()=>{root.dataset.glass=tint.value};
 }
 const restoreSettings=()=>{
  if($("dialog").open)return;
  $("dialog").removeEventListener("close",restoreSettings);
  root.dataset.glass=savedGlass;setWaves(savedWave);
 };
 $("dialog").addEventListener("close",restoreSettings);
}
async function history(){
 const rows=await api("history");
 modal(tr("history"),rows.map(r=>`<div class="log"><b>${esc(r.title)}</b><p>${modeName(r.mode)} · ${message(r.engine)} · ${r.elapsed} s<br>${r.created}</p></div>`).join("")||`<p>${t("Chưa có bản phân tích.","No analyses yet.")}</p>`);
}
function loopDialog(){
 const c=cs(ci),[a,b]=ab||[c.start,c.end];
 modal(t("Lặp đoạn A–B","Loop region A–B"),`<div class="twocol">${field(t("A (giây)","A (seconds)"),"from",a,'type="number" required step="any"')}${field(t("B (giây)","B (seconds)"),"to",b,'type="number" required step="any"')}</div>
 <p>${t("Kéo ngang trên dạng sóng để chọn vùng lặp mới.","Drag on the waveform to set a new loop.")}</p>`+(ab?repeatBtn(tr("loopOff"),"loopOff"):""),()=>loop([+val("from"),+val("to")]),t("Bật lặp","Set loop"));
}


