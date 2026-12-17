// The backend supplies cumulative beat, time and seconds per pulse for every
// segment. Both axes use the same interval lookup, without iterative addition.
let syncMode=false,snapAttack=false,calibrationDrag=null,previewGrid=null,activeMarker=0;
let gridToken=0,previewFrame=0,tapTimes=[],bpmWheel=0,wheelTarget=null;
function gridParts(){return previewGrid?.grid||d.grid}
function segment(value,key,parts=gridParts()){
 let a=0,b=parts.length;
 while(a+1<b){const m=(a+b)>>1;if(parts[m][key]<=value)a=m;else b=m}
 return parts[a];
}
function timeToBeat(t,parts){
 const p=segment(t,"time",parts);return p.beat+(t-p.time)/p.step;
}
function beatToTime(b,parts){
 const p=segment(b,"beat",parts);return p.time+(b-p.beat)*p.step;
}
// Classify against the nearest *sample* at a boundary. Leave the mathematical
// inverse exact for editing, snapping and tempo calculations.
function playingBeat(time){
 const b=Math.floor(timeToBeat(time));
 return Math.floor(beatToTime(b+1)*d.sampleRate+.50000001)<=time*d.sampleRate+1e-8?b+1:b;
}
function minPulse(){return gridParts().reduce((a,p)=>Math.min(a,p.step),Infinity)}
function lockedLoop(next,fresh){
 if(fresh){
  gridToken++;cancelAnimationFrame(previewFrame);clearTimeout(bpmWheel);
  activeMarker=0;calibrationDrag=previewGrid=wheelTarget=null;tapTimes=[];
 }
 if(fresh||!next||!d||!ab||snapGrid!=="bar")return;
 const bars=ab.map(t=>timeToBeat(t,d.grid)/parseInt(d.meter));
 if(bars.some(b=>Math.abs(b-Math.round(b))>1e-6))return;
 const region=bars.map(b=>clamp(beatToTime(Math.round(b)*parseInt(next.meter),next.grid),0,next.duration));
 return region[1]-region[0]>.08&&region.some((t,i)=>Math.abs(t-ab[i])>1e-7)?region:null;
}
const bpmLabel=()=>$("#metadata span:nth-child(2)");
function renderCalibration(){
 pressed($("#gridMode"),syncMode);
 hint($("#gridMode"),t("Chỉnh lưới nhịp và đồng bộ","Calibrate the beat grid"));
 hint(bpmLabel(),t("Nhấp đúp để nhập BPM. Kéo hoặc lăn chuột, giữ Shift để chỉnh 0,01.","Double-click to enter BPM. Drag or scroll, hold Shift for 0.01."));
 const box=$("#calibrate");box.hidden=!syncMode;
 if(!syncMode){box.replaceChildren();return}
 if(!d.grid.some(p=>p.beat===activeMarker))activeMarker=0;
 const meter=parseInt(d.meter);
 const selected=segment(activeMarker,"beat");
 box.innerHTML=`
 <div class="syncCluster">
 <button id="anchorOne" title="${t("Đặt phách 1 tại con trỏ","Set beat 1 here")}">${icon("flag",13)}${t("Đặt phách 1","Set beat 1")}</button>
 <label title="${t("Bám đỉnh âm gần nhất khi đặt mốc","Snap anchors to the nearest transient")}"><input type="checkbox" id="snapAttack" ${snapAttack?"checked":""}>${t("Bám đỉnh","Snap peak")}</label>
 <button id="offsetMs" title="${t("Nhập độ lệch (ms)","Enter offset in ms")}">${(d.offset*1000).toFixed(2)} ms</button>
 <div class="nudges">${[-10,-1,1,10].map(n=>`<button data-ms="${n}" title="${n} ms">${n>0?"+":""}${n}</button>`).join("")}</div>
 </div>
 <div class="syncCluster">
 <button id="tapTempo" title="Tap Tempo (T)">Tap <kbd>T</kbd></button>
 <select id="syncMeter" aria-label="${tr("meter")}">${["2/4","3/4","4/4","5/4","6/8","7/8","12/8"].map(v=>`<option ${d.meter===v?"selected":""}>${v}</option>`).join("")}</select>
 <select id="markers" aria-label="${t("Mốc tempo","Tempo marker")}">${d.grid.map(p=>`<option value="${p.beat}" ${p.beat===activeMarker?"selected":""}>${t("Ô","Bar")} ${1+Math.floor(p.beat/meter)} · ${1+p.beat%meter}</option>`).join("")}</select>
 <button id="markerBpm" title="${t("Sửa tempo từ mốc này","Edit tempo from this anchor")}">${selected.bpm.toFixed(3)}</button>
 <button id="addAnchor" title="${t("Thêm mốc ở phách gần con trỏ","Add tempo marker at nearest beat")}">+ ${t("Mốc","Marker")}</button>
 <button id="removeAnchor" data-icon="minus" aria-label="${t("Xóa mốc","Remove marker")}" ${!activeMarker?"disabled":""}>${icon("minus",14)}</button>
 </div>
 <label class="alignToggle" title="${t("Căn WAV và MIDI về ô 1 cho FL Studio","Align WAV and MIDI to bar 1 for FL Studio")}"><input type="checkbox" id="alignBar" ${d.align_bar1?"checked":""}>${t("Căn về ô 1","Align to bar 1")}</label>`;
 $("#anchorOne").onclick=()=>commitGrid({action:"beat",position:pos,snap:snapAttack});
 $("#snapAttack").onchange=e=>snapAttack=e.target.checked;
 $("#offsetMs").onclick=()=>modal(t("Độ lệch phách 1","Beat 1 offset"),field("ms","msValue",+(d.offset*1000).toFixed(5),'type="number" step="any" min="-60000" required'),()=>commitGrid({action:"beat",position:+val("msValue")/1000}));
 box.querySelectorAll("[data-ms]").forEach(el=>el.onclick=()=>commitGrid({action:"nudge",ms:+el.dataset.ms}));
 $("#tapTempo").onclick=tapTempo;
 $("#syncMeter").onchange=e=>commitGrid({action:"meter",meter:e.target.value});
 $("#markers").onchange=e=>{
  activeMarker=+e.target.value;
  seek(beatToTime(activeMarker));renderCalibration();timeline();
 };
 $("#markerBpm").onclick=()=>enterBpm(activeMarker);
 $("#addAnchor").onclick=()=>commitGrid({action:"add",position:pos});
 $("#removeAnchor").onclick=()=>commitGrid({action:"remove",beat:activeMarker});
 $("#alignBar").onchange=e=>commitGrid({action:"align",value:e.target.checked});
 if(box.closest("[data-glass-popup]"))window.upgradeFields?.(box);
}
async function commitGrid(change){
 if(busy||!d)return;
 const stamp=sourceStamp();
 cancelCalibration();
 const v=await api("grid",{...change,...stamp});
 if(d?.revision!==stamp.revision)return;
 if(change.action==="add")activeMarker=Math.round(timeToBeat(change.position));
 if(change.action==="remove")activeMarker=0;
 receive(v);
}
function cancelCalibration(){
 gridToken++;cancelAnimationFrame(previewFrame);
 calibrationDrag=null;previewGrid=null;
 if(d){bpmLabel().textContent=d.bpm.toFixed(3)+" BPM";if(syncMode)renderCalibration();redraw()}
}
function showPreview(change){
 const token=++gridToken;
 cancelAnimationFrame(previewFrame);
 previewFrame=requestAnimationFrame(async()=>{
  try{
   const v=await api("grid",{...change,preview:true,...sourceStamp()});
   if(token!==gridToken)return;
   previewGrid=v;
   bpmLabel().textContent=v.bpm.toFixed(3)+" BPM";
   if(syncMode){
    $("#offsetMs").textContent=(v.offset*1000).toFixed(2)+" ms";
    $("#markerBpm").textContent=segment(activeMarker,"beat").bpm.toFixed(3);
   }
   timeline();pianoRoll();drawStems(true);
  }catch(e){if(token===gridToken)$("#help").textContent=message(e.message)}
 });
}
function tapTempo(){
 const now=performance.now();
 if(now-tapTimes.at(-1)>2500)tapTimes=[];
 tapTimes=[...tapTimes.slice(-7),now];
 if(tapTimes.length<4){toast("Tap "+tapTimes.length+" / 4");return}
 const bpm=60000*(tapTimes.length-1)/(now-tapTimes[0]);
 if($("#toast").textContent.startsWith("Tap "))$("#toast").hidden=true;
 return commitGrid({action:"bpm",bpm});
}
function enterBpm(beat=0){
 modal("BPM",field("BPM","manualBpm",segment(beat,"beat").bpm.toFixed(3),'type="number" min="25" max="300" step=".001" required'),()=>commitGrid({action:"bpm",beat,bpm:+val("manualBpm")}));
 $("#manualBpm").focus();$("#manualBpm").select();
}
$("#gridMode").onclick=()=>{
 syncMode=!syncMode;
 cancelCalibration();renderCalibration();redraw();
};
function paintAnchors(g,w,h){
 g.save();
 const n=parseInt(d.meter);
 const first=Math.max(0,Math.ceil(timeToBeat(left)/n));
 const skip=Math.max(1,Math.ceil(18*span/(w*n*minPulse())));
 for(let i=Math.ceil(first/skip)*skip;i*n<timeToBeat(left+span);i+=skip){
  const x=Math.round((beatToTime(i*n)-left)*w/span);
  g.fillStyle="#0a0a0e66";g.fillRect(x-1,46,3,h-46);
  g.fillStyle="#ffffffaa";g.fillRect(x,46,1,h-46);
 }
 for(const p of gridParts()){
  const x=Math.round((p.time-left)*w/span);
  if(x<0||x>w)continue;
  g.fillStyle=p.beat===activeMarker?"#81deff":"#ffca78";
  g.fillRect(x,18,2,h-18);
  g.beginPath();g.moveTo(x-5,14);g.lineTo(x+6,14);g.lineTo(x+1,22);g.fill();
 }
 g.restore();
}
function startCalibration(e){
 const at=clamp(timeAt(e),0,d.duration);
 const n=parseInt(d.meter),hit=e.offsetY<24&&d.grid.find(p=>Math.abs(p.time-at)*waveW/span<7);
 if(e.shiftKey||hit?.beat===0&&!e.altKey){
  if(hit?.beat===0){activeMarker=0;renderCalibration()}
  calibrationDrag={slip:true,x:e.clientX,offset:d.offset};
 }else if(e.altKey||hit){
  const beat=hit?hit.beat:Math.round(timeToBeat(at)/n)*n;
  if(beat<=0)return toast(t("Kéo một vạch sau ô 1","Drag a bar after bar 1"));
  activeMarker=hit?beat:segment(beat-1,"beat").beat;
  calibrationDrag={beat,x:e.clientX};
  renderCalibration();timeline();
 }else{
  control({playing:false,seek:at,loop:null}).catch(error);
  ab=null;loopInfo();
 }
}
function dragChange(e){
 const a=calibrationDrag;
 return a.slip?{action:"beat",position:clamp(a.offset+(e.clientX-a.x)*span/waveW,-60,d.duration-.00001)}:
 {action:"stretch",beat:a.beat,position:timeAt(e),snap:snapAttack};
}
function moveCalibration(e){showPreview(dragChange(e))}
function endCalibration(e){
 const a=calibrationDrag;
 if(e.clientX===a.x){cancelCalibration();return}
 return commitGrid(dragChange(e)).catch(error);
}
const bpmControl=$("#metadata");
bpmControl.addEventListener("click",e=>{
 if(e.target===bpmLabel())e.stopImmediatePropagation();
},true);
bpmControl.addEventListener("dblclick",e=>{
 if(e.target===bpmLabel()){e.preventDefault();enterBpm()}
});
bpmControl.addEventListener("wheel",e=>{
 if(e.target!==bpmLabel()||!d||busy)return;
 e.preventDefault();e.stopPropagation();
 wheelTarget=clamp((wheelTarget??d.bpm)-Math.sign(e.deltaY)*(e.shiftKey ? .01 : .1),25,300);
 const change={action:"bpm",bpm:wheelTarget};
 showPreview(change);
 clearTimeout(bpmWheel);
 bpmWheel=setTimeout(()=>{wheelTarget=null;commitGrid(change).catch(error)},170);
},{passive:false});
bpmControl.addEventListener("pointerdown",e=>{
 if(e.button||e.target!==bpmLabel()||!d||busy)return;
 const start=e.clientX,base=d.bpm,el=e.target;
 let change=null;
 el.setPointerCapture(e.pointerId);
 el.onpointermove=ev=>{
  const steps=Math.trunc((ev.clientX-start)/4);
  if(!steps&&!change)return;
  change={action:"bpm",bpm:clamp(base+steps*(ev.shiftKey ? .01 : .1),25,300)};
  showPreview(change);
 };
 el.onpointerup=el.onpointercancel=ev=>{
  el.onpointermove=el.onpointerup=el.onpointercancel=null;
  if(change&&ev.type==="pointerup")commitGrid(change).catch(error);
  else if(change)cancelCalibration();
 };
});

