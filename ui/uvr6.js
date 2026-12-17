Object.assign(paths,{
 six:"M3 5h4l4 7-4 7H3m8-7h5m-3-4 3 4-3 4m8-12v16",
 sixRefresh:"M20 11a8 8 0 1 0-2 6m2-6V5m0 6h-6"
});
Object.assign(strings,{uvr6:["UVR6","UVR6"],uvr6Title:["Tách bằng Ultimate Vocal Remover 6","Separate with Ultimate Vocal Remover 6"]});
Object.assign(translations,{
 "Chọn thư mục cài UVR6 có UVR_CLI.exe.":"Select the UVR6 installation folder containing UVR_CLI.exe.",
 "UVR6 không trả về stem WAV hợp lệ.":"UVR6 did not return valid WAV stems.",
 "Cập nhật danh sách model UVR6.":"Refresh the UVR6 model list.",
 "Chọn ít nhất hai model UVR6.":"Select at least two UVR6 models.",
 "Chọn model UVR6.":"Choose a UVR6 model.",
 "UVR6 · Khởi động":"UVR6 · Starting","UVR6 · Nhập stem":"UVR6 · Importing stems",
 "Nạp model":"Loading model","Tách âm":"Separating","Phối model":"Blending","Ghi stem":"Writing stems"
});
const uvrSix=(()=>{
 const root=$("#uvr6");
 const kim=["MDX-Net: MB-Roformer-Inst-v2","MDX-Net: MB-Roformer-Inst-v1-E"];
 let info,loading=false,pendingRun=false,method="ensemble",q="",cpu=null,pair="",algorithm="Average/Average";
 let chosen=[],weights={},single={};
 const multi=()=>method==="ensemble";
 const paired=()=>pair.includes("/");
 const weighted=()=>multi()&&algorithm.includes("Average");
 const visible=()=>info.models.filter(m=>multi()||m.method===method);
 const selected=()=>multi()?chosen:[single[method]].filter(Boolean);
 const ready=()=>selected().length>=(multi()?2:1);
 const label=(name,content)=>`<label>${name}${content}</label>`;
 function options(id,values,active){
  return `<select data-six-option="${id}">${optionList(values,active)}</select>`;
 }
 function methods(){
  return {ensemble:tr("ensemble"),mdx:"MDX-Net",vr:"VR Arc",demucs:"Demucs"};
 }
 function init(){
  cpu??=d?.device==="CPU";
  pair=info.pairs.includes(pair)?pair:info.pairs[0];
  const usable=info.models.filter(m=>m.ready);
  const valid=k=>usable.some(m=>m.id===k);
  if(!chosen.length&&kim.every(valid))chosen=kim.slice();
  chosen=chosen.filter(valid);
  // Pin the starting pair without moving a row under the pointer during edits.
  info.models.sort((a,b)=>Number(chosen.includes(b.id))-Number(chosen.includes(a.id)));
  if(!chosen.length&&method==="ensemble")method=usable.find(m=>m.method==="mdx")?.method||usable[0]?.method||"mdx";
  for(const k of ["mdx","vr","demucs"]){
   const group=usable.filter(m=>m.method===k);
   if(!group.some(m=>m.id===single[k]))single[k]=group.find(m=>m.id===kim[0])?.id||group[0]?.id;
  }
 }
 function sync(){
  if(tab!=="uvr6")return;
  const run=$("#sixRun");
  if(run)run.disabled=busy||pendingRun||loading||!ready();
  for(const el of root.querySelectorAll("input,select,button:not(#sixRun)"))if(!el.closest(".lg-ui"))el.disabled=busy||pendingRun||loading||el.hasAttribute("data-inactive");
 }
 function rows(){
  const list=$("#sixRows");
  if(!list)return;
  const top=list.scrollTop;
  const items=visible().filter(m=>m.id.toLowerCase().includes(q.trim().toLowerCase()));
  const picks=selected();
  const ids=Array.from({length:10},(_,i)=>i+1);
  list.innerHTML=items.map(m=>{
   const on=picks.includes(m.id),id=esc(m.id);
   const weight=weighted()&&on;
   return `<div class="sixModel${on?" picked":""}">
    <label title="${id}"><input data-six-id="${id}" type="${multi()?"checkbox":"radio"}" ${multi()?"":'name="sixModel"'} ${on?"checked":""} ${m.ready?"":"data-inactive disabled"}>
    <span>${esc(m.name)}</span><small>${m.ready?m.arch:t("Cần cài đặt","Needs setup")}</small></label>
    ${weight?`<select data-weight="${id}" aria-label="${t("Trọng số","Weight")} · ${esc(m.name)}" title="${t("Trọng số","Weight")}">${ids.map(v=>`<option value="${v}" ${(weights[m.id]||1)===v?"selected":""}>${v}×</option>`).join("")}</select>`:""}
   </div>`;
  }).join("")||`<p>${t("Không có model phù hợp.","No matching models.")}</p>`;
  list.scrollTop=top;
  $("#sixCount").textContent=multi()?t(`Đã chọn ${picks.length}`,`${picks.length} selected`):`${visible().length} model`;
  $("#sixHint").textContent=ready()?(d.stems?t("Kết quả mới sẽ thay các stem hiện tại.","New results will replace the current stems."):t("Tách toàn bài và mở trong Stem.","Separate the full track and open the mixer.")):
    multi()?t("Chọn ít nhất hai model.","Choose at least two models."):t("Chọn một model.","Choose a model.");
  sync();
 }
 function controls(){
  const localizedPairs=["Giọng / Nhạc nền","Trống / Phần còn lại","Bass / Phần còn lại","Khác / Phần còn lại","4 stem","Nhiều stem"];
  const pairs=Object.fromEntries(info.pairs.map((k,i)=>[k,t(localizedPairs[i],k)]));
  const algorithms=paired()?["Average/Average","Average Spec/Average Spec","Max Spec/Min Spec","Min Spec/Max Spec","Median Spec/Median Spec","Median Wave/Median Wave"]:info.algorithms;
  if(!algorithms.includes(algorithm))algorithm=algorithms[0];
  const names=Object.fromEntries(algorithms.map(k=>[k,k.replace("/"," / ")]));
  const processor=options("processor",{auto:t("GPU tự động","Auto GPU"),cpu:"CPU"},cpu?"cpu":"auto");
  return `<div class="sixOptions">
   ${multi()?label(t("Cặp stem","Stem pair"),options("pair",pairs,pair))+label(tr("alg"),options("algorithm",names,algorithm)):""}
   ${label(t("Thiết bị","Device"),processor)}
   <div class="sixFormat">${icon("wave",16)} WAV 32-bit float <span>${t("Gain gốc","Original gain")}</span></div>
  </div>`;
 }
 function render(){
  if(tab!=="uvr6"||!d||!info)return;
  const refresh=t("Quét lại model","Refresh models"),folder=t("Chọn thư mục UVR6","Select UVR6 folder");
  root.innerHTML=`<div class="sixMethods">
   <div class="sixInstall"><b title="${esc(info.folder)}"><i></i>UVR ${esc(info.version)}</b>
   <button class="icon" data-six="pick" title="${folder} · ${esc(info.folder)}" aria-label="${folder}">${icon("folder",15)}</button></div>
   ${Object.entries(methods()).map(([id,name])=>`<button data-six-method="${id}" aria-pressed="${method===id}" ${!info.models.some(m=>id==="ensemble"||m.method===id)?"data-inactive":""}>${name}<small>${id==="ensemble"?icon("layers",15):info.models.filter(m=>m.method===id).length}</small></button>`).join("")}
  </div>
  <div class="sixBrowser">
   <div class="sixSearch">${icon("search",16)}<input type="search" id="sixSearch" value="${esc(q)}" placeholder="${t("Tìm model","Find a model")}" aria-label="${t("Tìm model","Find a model")}"><small id="sixCount" aria-live="polite"></small><button class="icon" data-six="refresh" title="${refresh}" aria-label="${refresh}">${icon("sixRefresh",16)}</button></div>
   <div id="sixRows"></div>
  </div>
  ${controls()}
  <div class="sixFoot">
    <small id="sixHint" role="status"></small>
    ${d.stems?`<button class="soft" data-six="mixer">${icon("mix",15)} Stem · ${d.stemKeys.length}</button><button class="soft" data-six="export">${icon("export",15)} ${tr("outputs")}</button>`:""}
    <button id="sixRun" class="primary" data-six="run">${icon("six",16)}${t("Tách bằng UVR6","Run UVR6")}</button>
  </div>`;
  rows();
 }
 async function open(action=null){
  if(loading)return;
  if(info&&!action){render();return}
  loading=true;
  root.innerHTML=`<div class="sixEmpty" role="status">${t("Đang đọc model UVR6…","Loading UVR6 models…")}</div>`;
  let issue="";
  try{
   info=await api("uvr6Info",action);
   if(info)init();
  }catch(e){issue=message(e.message);if(info)error(e)}
  finally{loading=false}
  if(info){render();return}
  root.innerHTML=`<div class="sixEmpty"><b>Ultimate Vocal Remover 6</b>
   <p>${esc(issue||message("Chọn thư mục cài UVR6 có UVR_CLI.exe."))}</p>
   <div class="actions"><button class="soft" data-six="refresh">${t("Thử lại","Retry")}</button>
   <button class="primary" data-six="pick">${icon("folder",16)}${t("Chọn thư mục","Choose folder")}</button></div></div>`;
  sync();
 }
 root.oninput=e=>{if(e.target.id==="sixSearch"){q=e.target.value;rows()}};
 root.onchange=e=>{
  const el=e.target,k=el.dataset.sixOption,id=el.dataset.sixId;
  if(id){
   if(multi())chosen=el.checked?[...chosen,id]:chosen.filter(x=>x!==id);
   else single[method]=id;
   rows();
   [...root.querySelectorAll("[data-six-id]")].find(x=>x.dataset.sixId===id)?.focus({preventScroll:true});
  }else if(el.dataset.weight)weights[el.dataset.weight]=+el.value;
  else if(k==="processor")cpu=el.value==="cpu";
  else if(k){
   if(k==="pair")pair=el.value;
   if(k==="algorithm")algorithm=el.value;
   $(".sixOptions").outerHTML=controls();rows();
   root.querySelector(`[data-six-option="${k}"]`)?.focus();
  }
 };
 root.onclick=async e=>{
  const b=e.target.closest("button");if(!b||b.disabled)return;
  const kind=b.dataset.six;
  if(b.dataset.sixMethod){
   method=b.dataset.sixMethod;q="";render();
   root.querySelector('[data-six-method][aria-pressed=true]')?.focus({preventScroll:true});return;
  }
  if(kind==="refresh"||kind==="pick")return open(kind);
  if(kind==="mixer")return showTab("mixer");
  if(busy||pendingRun)return;
  try{
   if(kind==="export"){await api("outputs",sourceStamp());return poll()}
   if(kind==="run"&&ready()){
    pendingRun=true;sync();
    await api("uvr6Run",{...sourceStamp(),method,models:selected(),pair,algorithm,cpu,weights});
    await poll();
   }
  }catch(e){error(e)}
  finally{pendingRun=false;sync()}
 };
 return {open,sync};
})();

