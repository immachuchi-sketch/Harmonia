Object.assign(paths,{
 uvr:"M2 6c4 0 5 12 10 12S18 6 22 6M2 18C6 18 7 6 12 6s6 12 10 12",folder:"M2 6V4h8l2 3h10v13H2V6zm0 4h20",download:"M12 2v13m-5-5 5 5 5-5M3 15v6h18v-6",list:"M8 5h13M8 12h13M8 19h13M3 5h.5M3 12h.5M3 19h.5"
});
Object.assign(strings,{uvr:["UVR","UVR"],uvrTitle:["Phòng tách âm UVR","UVR Studio"],single:["Tách âm","Separation"],ensemble:["Phối model","Ensemble"],catalog:["Kho model","Model manager"],linkModels:["Liên kết thư mục","Link models folder"],unlink:["Bỏ liên kết","Unlink folder"],startUVR:["Tách âm","Separate"],outputs:["Xuất tất cả","Export all"],results:["Mở kết quả","View results"],installed:["Đã cài","Installed"],linked:["Đã liên kết","Linked"],fetchUVR:["Tải","Download"],preset:["Công thức","Preset"],audioType:["Định dạng","Format"],outNames:["Kênh đầu ra","Outputs"],mainPair:["Cặp âm thanh","Main stem pair"],alg:["Thuật toán","Algorithm"],custom:["Tùy chỉnh","Custom"],all:["Tất cả","All"],model:["Model","Model"]});
Object.assign(translations,{"Cần ít nhất hai model tương thích.":"Choose two or more compatible models.","Không có kênh đầu ra phù hợp.":"No matching outputs.","Model đã sẵn sàng.":"Model ready.","Đã xuất · ":"Exported · ","Ghép các kênh":"Assembling stems","Tệp đã sẵn sàng. Kéo lại vào FL Studio.":"File ready. Drag again to FL Studio.","Video không có âm thanh.":"Video has no audio."});
Object.assign(strings,{
 uvrEngineTitle:["Bộ tách âm","Separation engine"],
 uvrBuiltIn:["Bộ tách âm tích hợp của Harmonia","Harmonia built-in separator"]
});
const uv={view:"single",model:"bs",category:"all",format:"float",pair:"vocals",preset:"vocals",models:["bs","mel"],outputs:["vocals"],algorithm:"avg",fft:4096,div:4,search:"",singleOutputs:null};
const choicesUV=()=>({vocals:t("Giọng hát","Vocals"),instrumental:t("Nhạc nền","Instrumental"),multi:t("Nhiều nhạc cụ","Multi-stem"),drums:"DrumSep",kara:"Karaoke",restore:t("Phục hồi","Restoration")});
let modelsUV,fetchingUV,lastOutput="",moreModels=false;
const uvModels=()=>modelsUV?.models||[];
const uvBy=k=>uvModels().find(x=>x.key===k);
function stateUV(m){
 return m?.status?tr(m.status==="linked"?"linked":"installed"):tr("fetchUVR");
}
async function openUVR(refresh=false){
 if(tab!=="uvr")return;
 if(!modelsUV||refresh){
  if(!fetchingUV)fetchingUV=api("catalog").finally(()=>fetchingUV=null);
  modelsUV=await fetchingUV;
 }
 if(tab==="uvr")renderUVR();
}
function selectUV(key,name,items,value=uv[key]){
 return `<label>${name}<select data-field="${key}">${optionList(items,String(value))}</select></label>`;
}
function labelUV(k,name){
 return `<button data-uvr="${k}" class="soft">${name}</button>`;
}
function presetsUV(){
 return {custom:tr("custom"),vocals:t("Giọng hát sạch","Cleanest vocals"),inst:t("Nhạc nền sạch","Cleanest instrumental"),drums:t("Trống sạch · 2 bước","Cleanest drums · 2-stage"),kit:t("Bộ trống 6 phần","6-piece drum kit"),dry:t("Giọng khô phòng thu","Studio vocal dry cleanup")};
}
function presetUV(key){
 Object.assign(uv,{preset:key,algorithm:"avg",pair:key==="drums"||key==="kit"?"drums":"vocals"});
 if(key==="vocals")Object.assign(uv,{models:["bs","mel"],outputs:["vocals"]});
 if(key==="inst")Object.assign(uv,{models:["kim2","kim1"],outputs:["instrumental"]});
 if(["drums","kit"].includes(key))Object.assign(uv,{models:["xl","ft"],outputs:key==="kit"?["kick","snare","hh","toms","crash","ride"]:["drums"]});
 if(key==="dry")Object.assign(uv,{models:["dry","denoise"],outputs:["clean"]});
 if(key==="custom")Object.assign(uv,{models:["bs","mel"],outputs:[]});
}
function formatUV(){
 return selectUV("format",tr("audioType"),{float:"WAV 32-bit float",wav16:"WAV · 16 bit",wav24:"WAV · 24 bit",flac:"FLAC · 24 bit"});
}
function outsUV(keys){
 const selected=uv.view==="single"?uv.singleOutputs:uv.outputs;
 return `<fieldset class="uvOutputs"><legend>${tr("outNames")}</legend>${keys.map(k=>`<label><input type="checkbox" data-pick="${k}" ${!selected?.length||selected.includes(k)?"checked":""}>${trackName(k)}</label>`).join("")}</fieldset>`;
}
function singleUV(){
 const m=uvBy(uv.model)||uvModels()[0],categories=choicesUV();
 const options=Object.entries(categories).map(([k,v])=>`<optgroup label="${v}">${uvModels().filter(x=>x.group===k).map(x=>`<option value="${esc(x.key)}" ${x.key===m.key?"selected":""}>${esc(x.name)}${x.status?"  ✓":""}</option>`).join("")}</optgroup>`).join("");
 return `<div class="uvFields"><label class="grow">${tr("model")} · ${categories[m.group]}<select data-field="model">${options}</select></label>${formatUV()}</div>
 ${outsUV(m.outputs)}
 <div class="uvSource">${icon("folder",15)} ${m.status?stateUV(m):t("Tự tải khi chạy","Downloads on first use")} · ${esc(m.file)}</div>`;
}
function ensembleUV(){
 const fixed=["drums","kit","dry"].includes(uv.preset);
 const pairs={vocals:t("Giọng / Nền","Vocals / Inst."),drums:t("Trống / Khác","Drums / Other"),bass:"Bass / "+trackName("other")};
 const alg={avg:"Average / Average",min:"Min / Max · Spectrum",max:"Max / Min · Spectrum"};
 const compatible=uvModels().filter(m=>m.outputs.includes(uv.pair)&&!["restore","kara"].includes(m.group));
 const items=compatible.filter(m=>moreModels||uv.preset==="custom"||uv.models.includes(m.key)||uv.preset==="inst"&&m.key==="exp");
 const settings=uv.preset==="dry"?"":selectUV("fft","FFT",{"2048":"2,048","4096":"4,096"})+selectUV("div","Hop",{2:"FFT / 2",4:"FFT / 4"});
 const stages=uv.preset==="dry"?"De-Echo / De-Reverb → De-Noise Lite":"Kim Inst V2 → SCNet-XL + HTDemucs ft · Average / Average"+(uv.preset==="kit"?" → DrumSep 6":"");
 const pairKeys=[uv.pair,uv.pair==="vocals"?"instrumental":"other"];
 return `<div class="uvFields">${selectUV("preset",tr("preset"),presetsUV())}${fixed?"":selectUV("pair",tr("mainPair"),pairs)+selectUV("algorithm",tr("alg"),alg)}${settings}${formatUV()}</div>
 ${fixed?`<div class="uvSource">${icon("uvr",17)}${stages}</div>`:`<div class="modelChecks">${items.map(m=>`<label title="${stateUV(m)}"><input type="checkbox" data-model="${m.key}" ${uv.models.includes(m.key)?"checked":""}>${esc(m.name)}</label>`).join("")}${uv.preset==="custom"?"":labelUV("more",moreModels?t("Thu gọn","Show less"):t("Thêm model","More models"))}</div>`}
 ${outsUV(fixed?(uv.preset==="kit"?["kick","snare","hh","toms","crash","ride"]:uv.preset==="dry"?["clean"]:["drums"]):pairKeys)}`;
}
function catalogRows(){
 const cats=choicesUV();
 const rows=uvModels().filter(m=>(uv.category==="all"||m.group===uv.category)&&`${m.name} ${m.file}`.toLowerCase().includes(uv.search.toLowerCase()));
 $("#uvRows").innerHTML=rows.map(m=>`<div class="modelRow"><b title="${esc(m.file)}">${esc(m.name)}</b><span>${cats[m.group]}</span>
 ${m.status?`<span class="verified">${icon("check",14)} ${stateUV(m)}</span>`:`<button class="soft" data-download="${esc(m.key)}" ${busy||!d.uvr?"disabled":""}>${icon("download",14)}${tr("fetchUVR")}</button>`}
 <button data-use="${esc(m.key)}" class="icon" title="${tr("single")}">${icon("right",16)}</button></div>`).join("")||`<p>${t("Không tìm thấy model.","No models found.")}</p>`;
}
function catalogUV(){
 return `<div class="uvFields filters">${selectUV("category","",{all:tr("all"),...choicesUV()})}<input type="search" id="uvSearch" value="${esc(uv.search)}" placeholder="${t("Tìm model","Search models")}">${labelUV("link",icon("folder",16)+tr("linkModels"))}</div>
 <div class="uvSource">${esc(modelsUV.folder||t("Chưa liên kết thư mục","No folder linked"))}${modelsUV.folder?`<button data-uvr="unlink">${tr("unlink")}</button>`:""}</div><div id="uvRows"></div>`;
}
function resultBar(){
 if(!d?.stems||!d.stems.startsWith("UVR"))return "";
 return `<div class="uvResult"><select id="uvChannel" aria-label="${tr("outNames")}">${d.stemKeys.map((k,i)=>`<option value="${i}">${trackName(k)}</option>`).join("")}</select>
 <button class="soft" data-uvr="hear" data-id="0">${icon("play",14)}${t("Nghe","Play")}</button>
 <button class="soft" data-analyze="0">${t("Cảm âm","Analyze")}</button>
 <button class="soft" data-out="wav" data-stem="wav" data-id="0" title="${tr("dragAudio")}">${icon("dots",15)}${d.outputFormat==="flac"?"FLAC":"WAV"}</button>
 <button class="soft" data-out="stem" data-stem="midi" data-id="0" title="${tr("dragNote")}">${icon("dots",15)}MIDI</button></div>`;
}
function renderUVR(){
 if(!d||tab!=="uvr"||!modelsUV)return;
 const panel=$("#uvr"),catalog=uv.view==="catalog";
 const scroll=panel.querySelector(".uvMain")?.scrollTop||0;
 panel.innerHTML=`<div class="uvSide"><b>UVR Studio</b>
 ${["single","ensemble","catalog"].map((v,i)=>`<button data-view="${v}" aria-pressed="${v===uv.view}">${icon(["splitTracks","uvr","folder"][i],17)}${tr(v)}</button>`).join("")}
 <small>${d.uvr?(d.device==="Auto"?t("Tự động · CUDA / CPU","Auto · CUDA / CPU"):d.device):"install.ps1 -UVR"}</small></div>
 <div class="uvConfig"><div class="uvMain">${catalog?catalogUV():uv.view==="single"?singleUV():ensembleUV()}</div>${catalog?"":resultBar()}
 <div class="uvFoot"><button id="uvLog" data-uvr="log">${icon("list",16)}<span></span></button>
 ${d.stems?labelUV("result",tr("results")+" · "+d.stemKeys.length)+labelUV("outputs",tr("outputs")):""}
 ${catalog?"":`<button class="primary" data-uvr="run" ${busy||!d.uvr?"disabled":""}>${icon("uvr",17)}${tr("startUVR")}</button>`}</div></div>`;
 if(catalog){catalogRows();$("#uvSearch").oninput=e=>{uv.search=e.target.value;catalogRows()}}
 panel.querySelector(".uvMain").scrollTop=scroll;
 syncUVRJob(job||{});
}
function syncUVRJob(s){
 if(!$("#uvLog")||tab!=="uvr")return;
 $("#uvLog span").textContent=busy?message(s.stage||"UVR"):(s.trace?.length?t("Nhật ký","Activity log"):t("Xử lý trên máy","Local processing"));
 for(const el of $$("#uvr [data-download],#uvr [data-uvr=run]"))el.disabled=busy||!d?.uvr;
}
$("#uvr").onchange=e=>{
 const el=e.target,k=el.dataset.field;
 if(el.id==="uvChannel"){$$(".uvResult [data-id]").forEach(b=>b.dataset.id=el.value);$(".uvResult [data-analyze]").dataset.analyze=el.value;return}
 if(k){
  if(k==="model")uv.singleOutputs=null;
  if(k==="preset")presetUV(el.value);
  else uv[k]=["fft","div"].includes(k)?Number(el.value):el.value;
  if(k==="pair"){uv.models=[];uv.outputs=[];uv.preset="custom"}
  renderUVR();
 }else if(el.dataset.model){
  uv.models=$$("[data-model]:checked").map(x=>x.dataset.model);
  uv.preset="custom";$('[data-field=preset]').value="custom";window.refreshGlass?.();
 }else if(el.dataset.pick){
  const chosen=$$("[data-pick]:checked").map(x=>x.dataset.pick);
  if(!chosen.length){el.checked=true;return}
  uv[uv.view==="single"?"singleOutputs":"outputs"]=chosen;
 }
};
async function uvrAction(el){
 const p=el.dataset,k=p.uvr;
 if(p.view||p.use){
  uv.view=p.view||"single";if(p.use){uv.model=p.use;uv.singleOutputs=null}
  renderUVR();$(".uvMain").scrollTop=0;return;
 }
 if(k==="result")return showTab("mixer");
 if(k==="more"){moreModels=!moreModels;renderUVR();return}
 if(k==="hear"){
  const i=+el.dataset.id;solo=d.stemKeys.map((_,k)=>k===i);muted=[];
  await control({gains:mixState(),playing:true});return;
 }
 if(k==="log"){
  const rows=(job?.trace||[]).map(s=>`<div>${esc(message(s))}</div>`).join("");
  return modal("UVR Studio",`<div class="uvReport">${rows||t("Chưa có tác vụ.","No recent tasks.")}</div>${lastOutput?labelUV("reveal",t("Mở thư mục đã xuất","Open output folder")):""}`);
 }
 if(k==="reveal")return api("reveal");
 if(busy)return;
 if(k==="link"||k==="unlink"){
  modelsUV=await api("link",k==="unlink"?"reset":"pick");renderUVR();return;
 }
 if(k==="outputs"){await api("outputs",sourceStamp());return poll()}
 if(p.download){
  const model=uvBy(p.download);
  const fetchModel=async()=>{await api("download",{key:p.download});await poll()};
  if(!model||!window.openStudioModal)return fetchModel();
  return modal(t("Tải model UVR","Download UVR model"),
   `<b>${esc(model.name)}</b><p>${esc(choicesUV()[model.group]||"UVR")} · ${esc(model.file)}</p>
    <p>${t("Model sẽ được lưu trên máy để dùng lại trong UVR Studio.","This model will be stored locally for reuse in UVR Studio.")}</p>`,
   fetchModel,tr("fetchUVR"));
 }
 if(k==="run"){
  if(uv.view==="ensemble"&&uv.models.length<2)return toast(message("Cần ít nhất hai model tương thích."));
  const outputs=$$("[data-pick]:checked").map(x=>x.dataset.pick);
  await api("uvrStudio",{...sourceStamp(),...uv,outputs,preset:uv.view==="single"?"":uv.preset});
  return poll();
 }
}
document.addEventListener("click",e=>{
 const el=e.target.closest("[data-uvr],[data-view],[data-use],[data-download]");
 if(el&&!el.disabled)uvrAction(el).catch(error);
});
