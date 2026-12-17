"use strict";
// Time-domain helpers use seconds internally. The meter denominator defines a beat.
const playlist={
 view(start,length,total){
  const size=clamp(length,Math.min(total,1.6),total);
  return [clamp(start,0,total-size),size];
 },
 zoom(start,length,total,factor,u){
  const size=this.view(0,length*factor,total)[1];
  return this.view(start+(length-size)*clamp(u,0,1),size,total);
 },
 edge(a,b,side,delta,total){
  const min=Math.min(total,1.6);
  if(side==="in")a=clamp(a+delta,0,b-min);
  else b=clamp(b+delta,a+min,total);
  return [a,b-a];
 },
 step(meter,bpm,snap){
  const [n,q]=meter.split("/").map(Number);
  return (240/q/bpm)*({quarter:.25,half:.5,beat:1,bar:n}[snap]||0);
 },
 snap(t,offset,step,total){
  if(t<=0||t>=total)return clamp(t,0,total);
  return clamp(step?offset+Math.round((t-offset)/step)*step:t,0,total);
 },
 loop(a,b){return Math.abs(a-b)>.08?[Math.min(a,b),Math.max(a,b)]:null}
};
let units="bars",snapGrid="none",follow=true,viewToken=0,frozenUntil=0,panDrag=null;
function renderTools(){
 const unit=$("#unit"),snap=$("#gridSnap");
 unit.textContent=units==="bars"?t("Ô · Phách","Bars:Beats"):t("Phút · Giây","Min:Sec");
 hint(unit,t("Đổi thước thời gian","Switch ruler units"));
 const labels=[["none",t("Tự do","None")],["quarter",t("¼ phách","1/4 Beat")],["half",t("½ phách","1/2 Beat")],["beat",t("Phách","Beat")],["bar",t("Ô nhịp","Bar")]];
 snap.innerHTML=labels.map(([value,title])=>`<option value="${value}">${title}</option>`).join("");
 snap.value=snapGrid;hint(snap,t("Bám lưới khi tua và lặp","Snap seek and loop to grid"));
 pressed($("#follow"),follow);
 hint($("#follow"),t("Tự cuộn theo con trỏ","Follow playhead"));
 hint($("#navigator"),t("Kéo giữa để cuộn, kéo hai đầu để thu phóng","Drag to pan, resize either end to zoom"));
 hint($("#timeline"),t("Tua bằng chuột trái. Kéo chuột phải để lặp, nhấp đúp thước để xóa. Ctrl + lăn để phóng, Shift + lăn để cuộn.","Click to seek. Right-drag to loop, double-click the ruler to clear. Ctrl + wheel zooms, Shift + wheel pans."));
}
function displayView(pair,manual=true){
 [left,span]=pair;
 if(manual)frozenUntil=performance.now()+1150;
 hideTip();
 if(!viewToken)viewToken=requestAnimationFrame(()=>{viewToken=0;redraw()});
}
function pinned(t){
 if(t<=0||t>=d.duration)return clamp(t,0,d.duration);
 const step=({quarter:.25,half:.5,beat:1,bar:parseInt(d.meter)})[snapGrid];
 return step?clamp(beatToTime(Math.round(timeToBeat(t)/step)*step),0,d.duration):t;
}
function gridLines(g,w,y,h,ruler=false){
 const beat=minPulse(),n=parseInt(d.meter),bar=beat*n;
 const div=snapGrid==="quarter"?4:snapGrid==="half"?2:1;
 let stride=1;
 while(bar*w/span*stride<38)stride*=2;
 const spacing=beat*w/span;
 const count=div*n,skip=spacing/div>=5?1:spacing>=5?div:count*stride;
 const from=Math.ceil((timeToBeat(left)*div-1e-6)/skip)*skip;
 g.save();g.textBaseline="middle";g.font='600 11px "Segoe UI Variable Text","Segoe UI",sans-serif';
 for(let i=from;i<timeToBeat(left+span)*div;i+=skip){
  const x=Math.round((beatToTime(i/div)-left)*w/span);
  const isBar=i%count===0,full=i%div===0;
  g.fillStyle=isBar?"#ffffff2e":full?"#ffffff14":"#ffffff0b";g.fillRect(x,y,1,h);
  if(!ruler||units!=="bars")continue;
  g.fillStyle=isBar?"#ffffffaa":full?"#ffffff64":"#ffffff32";
  const height=isBar?10:full?6:3;
  g.fillRect(x,22-height,1,height);
  if(isBar&&i>=0&&i/count%stride===0&&x<w-15){
   g.fillStyle="#fff";g.fillText(1+i/count,x+5,9);
  }else if(full&&!isBar&&spacing>52&&i>=0){
   g.fillStyle="#ffffffad";g.fillText(`${1+Math.floor(i/count)}:${1+(i%count)/div}`,x+4,9);
  }
 }
 if(ruler&&units==="time"){
  const step=[.1,.2,.5,1,2,2.5,5,10,15,30,60,120,300,600].find(v=>v*w/span>=64)||900;
  for(let j=Math.ceil(left/(step/5)-1e-6);j*step/5<left+span;j++){
   const time=j*step/5,x=Math.round((time-left)*w/span);
   g.fillStyle=j%5?"#ffffff44":"#ffffffa0";g.fillRect(x,j%5?19:14,1,j%5?3:8);
   if(j%5===0&&x<w-42){
    g.fillStyle="#fff";g.fillText(Math.abs(time-Math.round(time))>.001?precise(time).slice(0,-1):clock(Math.round(time)),x+5,9);
   }
  }
 }
 g.restore();
}
const navTrack=$("#navigator"),navThumb=$("#navThumb");
let navSource=null;
function renderNavigator(){
 if(!d)return;
 const layer=$("#navWave");
 if(wholeData&&(navSource!==wholeData||layer.width!==Math.round(layer.clientWidth*devicePixelRatio))){
  const box=scene(layer);if(box){drawSpectrum(box.g,box.w,0,box.h,wholeData);navSource=wholeData}
 }
 navThumb.style.left=100*left/d.duration+"%";navThumb.style.width=100*span/d.duration+"%";
 navTrack.setAttribute("aria-valuenow",String(left));navTrack.setAttribute("aria-valuemax",String(d.duration-span));
 navTrack.setAttribute("aria-valuetext",precise(left)+" – "+precise(left+span));
}
navTrack.onpointerdown=e=>{
 if(!d||e.button!==0)return;
 e.preventDefault();navTrack.setPointerCapture(e.pointerId);
 const r=navTrack.getBoundingClientRect(),x=(e.clientX-r.left)/r.width*d.duration;
 if(!navThumb.contains(e.target))displayView(playlist.view(x-span*.5,span,d.duration));
 panDrag={x:e.clientX,a:left,b:left+span,side:e.target.dataset.edge,origin:navTrack,scale:d.duration/r.width};
};
function movePan(e){
 const p=panDrag;
 if(!p||p.origin!==e.currentTarget)return;
 const delta=(e.clientX-p.x)*p.scale;
 displayView(p.side?playlist.edge(p.a,p.b,p.side,delta,d.duration):playlist.view(p.a+delta,p.b-p.a,d.duration));
}
navTrack.onpointermove=movePan;
navTrack.onpointerup=navTrack.onpointercancel=()=>panDrag=null;
navTrack.onkeydown=e=>{
 if(!d)return;
 if(["ArrowLeft","ArrowRight","Home","End"].includes(e.key)){
  e.stopPropagation();e.preventDefault();
  displayView(playlist.view(e.key==="Home"?0:e.key==="End"?d.duration:left+span*(e.key==="ArrowLeft"?-.15:.15),span,d.duration));
 }
};
$("#unit").onclick=()=>{units=units==="bars"?"time":"bars";renderTools();timeline();prefs({ruler:units})};
$("#gridSnap").onchange=e=>{snapGrid=e.target.value;prefs({snap:snapGrid});redraw();drawStems(true)};
$("#follow").onclick=()=>{follow=!follow;frozenUntil=0;renderTools();prefs({follow});if(follow)syncClock(pos,true)};
function playlistWheel(e){
 if(!d||(!e.ctrlKey&&!e.shiftKey&&e.currentTarget!==wave))return;
 e.preventDefault();
 const amount=(e.deltaY||e.deltaX)*(e.deltaMode===1?16:e.deltaMode===2?400:1);
 const r=e.currentTarget.getBoundingClientRect();
 if(e.shiftKey)displayView(playlist.view(left+span*amount/960,span,d.duration));
 else displayView(playlist.zoom(left,span,d.duration,Math.exp(clamp(amount*.00185,-.65,.65)),(e.clientX-r.left)/r.width));
}
function connectLane(c,ruler=false){
 const at=e=>pinned(left+clamp(e.offsetX/c.clientWidth,0,1)*span);
 c.oncontextmenu=e=>e.preventDefault();
 c.onauxclick=e=>e.preventDefault();
 c.onwheel=playlistWheel;
 c.onpointerdown=e=>{
  if(!d||![0,1,2].includes(e.button))return;
  c.setPointerCapture(e.pointerId);e.preventDefault();hideTip();
  if(e.button===1){
   panDrag={x:e.clientX,a:left,b:left+span,origin:c,scale:-span/c.clientWidth};return;
  }
  if(ruler&&syncMode&&e.button===0&&!e.ctrlKey){startCalibration(e);return}
  const t=at(e),onRuler=ruler&&e.offsetY<23;
  if(onRuler&&e.button===0&&!e.ctrlKey){seek(t);return}
  let a=t;
  if(ab&&(e.button===2||e.ctrlKey)){
   const x=left+e.offsetX/c.clientWidth*span;
   if(Math.abs(x-ab[0])<span*8/c.clientWidth)a=ab[1];
   else if(Math.abs(x-ab[1])<span*8/c.clientWidth)a=ab[0];
  }
  drag={origin:c,a,b:t,x:e.offsetX,range:e.button===2||e.ctrlKey};
 };
 c.onpointermove=e=>{
  if(calibrationDrag&&ruler)return moveCalibration(e);
  if(panDrag)return movePan(e);
  if(drag?.origin===c){drag.b=at(e);drawSelection();return}
  if(ruler)showTip(e);
 };
 c.onpointercancel=()=>{cancelCalibration();drag=null;panDrag=null;drawSelection()};
 c.onpointerup=e=>{
  if(calibrationDrag&&ruler)return endCalibration(e);
  if(panDrag){panDrag=null;return}
  if(drag?.origin!==c)return;
  const {a,x,range}=drag,b=at(e);drag=null;
  const next=playlist.loop(a,b);
  if(Math.abs(x-e.offsetX)>4&&next)loop(next).catch(error);
  else if(!range)seek(b).catch(error);
  drawSelection();
 };
}
function alignStems(){
 const axis=$("#timeAxis"),stem=tab==="mixer"&&$(".stemWave");
 axis.classList.toggle("aligned",!!stem);
 if(!stem)return;
 const a=axis.getBoundingClientRect(),b=stem.getBoundingClientRect();
 axis.style.setProperty("--before",b.left-a.left+"px");
 axis.style.setProperty("--after",a.right-b.right+"px");
 $("#posLabel").textContent=t("Ô nhịp · Phách","Bar · Beat");
 $("#nowLabel").textContent=t("Hợp âm hiện tại","Current chord");
}
function readStemPosition(time){
 const n=parseInt(d.meter);
 const i=playingBeat(time),c=cs(chordAt(time));
 const stamp=i<0?"–":`${String(1+Math.floor(i/n)).padStart(2,"0")} · ${i%n+1}`;
 if($("#barLocation").textContent!==stamp)$("#barLocation").textContent=stamp;
 if($("#nowChord").textContent!==c.name){
  $("#nowChord").textContent=c.name;
  $("#nowPitches").textContent=c.notes.map(note).join(" · ");
 }
 const location=precise(time);
 if($("#timeLocation").textContent!==location)$("#timeLocation").textContent=location;
}
