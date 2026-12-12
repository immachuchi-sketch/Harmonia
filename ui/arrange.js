const colors=Object.fromEntries(["signal","audio","paper","muted","amber","rule","ground","wave","clip","soft","lilac","ice","sage"].map(k=>[k,getComputedStyle(document.documentElement).getPropertyValue("--"+k).trim()]));
function scene(el){
 const w=el.clientWidth,h=el.clientHeight,p=Math.min(3,window.devicePixelRatio||1);
 if(!w||!h)return;
 if(el.width!==Math.round(w*p)||el.height!==Math.round(h*p)){
  el.width=Math.round(w*p);el.height=Math.round(h*p);
 }
 const g=el.getContext("2d");g.setTransform(p,0,0,p,0,0);g.clearRect(0,0,w,h);
 return {w,h,g};
}
function firstAt(list,t){
 let a=0,b=list.length;
 while(a+1<b){let m=(a+b)>>1;if(list[m].start<=t)a=m;else b=m}
 return a;
}
const chordAt=t=>firstAt(d.chords,t);
function barLength(){let [a,b]=d.meter.split("/").map(Number);return a*240/b/d.bpm}
function barAt(t){
 // Match the grid's 85 ms tolerance at a bar line. Never move the audio cursor.
 const step=barLength(),pickup=d.offset>.02,base=pickup?d.offset:0;
 const raw=t<base?0:Math.floor((t-base)/step+1e-6)+(pickup?1:0);
 const boundary=t<base?base:base+(raw+(pickup?0:1))*step;
 const c=cs(chordAt(t));
 if(c.end-c.start>.1&&c.end>boundary&&c.start>boundary-.085)return raw+1;
 if(c.end-c.start>.1&&raw>0&&c.start<boundary-step&&c.end<boundary-step+.085)return raw-1;
 return raw;
}
let detail=null,detailTimer,requestID=0,waveW=0,rollW=0,winKey="";
const regionColors=()=>[colors.lilac,colors.ice,colors.sage,colors.amber];

function tint(g,top,btm,...stops){
 const fill=g.createLinearGradient(0,top,0,btm);
 for(const [at,color] of stops)fill.addColorStop(at,color);
 return fill;
}

// Build the two envelopes once. Playback reveals the cyan layer with a compositor
// clip, so advancing the playhead never has to trace the peaks again.
function drawPeaks(base,played,w,top,btm,data){
 const middle=(top+btm)/2,amp=(btm-top)/2-2;
 const n=data?.length||Math.ceil(w*1.5),stride=w/n;
 let max=.005;
 if(data)for(const p of data)max=Math.max(max,p[0],-p[1]);
 const project=v=>Math.pow(Math.max(0,v/max),.72)*amp;
 const peak=new Path2D(),rms=new Path2D();
 for(let side=-1;side<=1;side+=2){
  for(let j=0;j<n;j++){
   const i=side<0?j:n-1-j,x=i*stride;
   const v=data?project(side<0?data[i][0]:-data[i][1]):(d.peaks[Math.floor((left+i/n*span)/d.duration*d.peaks.length)]||0)*amp;
   const y=middle+side*Math.max(.4,v);
   peak.lineTo(side<0?x:x+stride,y);peak.lineTo(side<0?x+stride:x,y);
   if(data){
    const r=middle+side*project(data[i][2]);
    rms.lineTo(side<0?x:x+stride,r);rms.lineTo(side<0?x+stride:x,r);
   }
  }
 }
 peak.closePath();if(data)rms.closePath();
 for(const [g,edge,core,body,halo] of [
  [base,"#e9e4ff","#c7bcff","#9382ed","#987aff72"],
  [played,"#ecfcff","#88ecff","#299add","#57e5ff91"]
 ]){
  g.save();g.beginPath();g.rect(0,top,w,btm-top);g.clip();
  g.fillStyle=tint(g,top,btm,[0,edge],[.5,core],[1,edge]);
  g.shadowBlur=6;g.shadowColor=halo;g.fill(peak);g.shadowBlur=0;
  if(data){
   g.fillStyle=tint(g,top,btm,[.13,core],[.5,body],[.87,core]);g.fill(rms);
  }
  g.restore();
 }
}

// Follow the section colour, including seeks over a boundary in a held chord.
// Only change the inherited properties when the actual tint changes.
const sectionLight=["180 151 255","91 194 255","77 225 188","255 176 100"];
let musicTone="",lightSection=0;
function musicLight(time,voice){
 const sections=d.sections,s=sections[lightSection];
 if(!s||time<s.start||time>=s.end)lightSection=firstAt(sections,time);
 const tone=voice?sectionLight[3]:sectionLight[lightSection%4];
 if(tone===musicTone)return;
 musicTone=tone;
 for(const el of [$("#studio"),$("footer")])el.style.setProperty("--music-rgb",tone);
}

const chipMotion=matchMedia("(prefers-reduced-motion: reduce)");
const solidChips=matchMedia("(prefers-reduced-transparency: reduce)");
let stripLayer=null,playingChip=-1,chipFrame=0,chipPoint=null,litChip=null;
// Avoid repainting the waveform and the entire chord lane on pointer movement.
// Include neighbouring edges when reconstructing the active chip's halo.
function drawChips(from=0,to=waveW){
 if(!stripLayer||!d||stripLayer.song!==d)return;
 const {g,w,h}=stripLayer,top=h-40,voice=voiceMode();
 // At fractional Windows scaling keep dirty-region seams on whole device pixels.
 const ratio=Math.min(3,window.devicePixelRatio||1);
 from=Math.floor(from*ratio)/ratio;to=Math.ceil(to*ratio)/ratio;
 const list=voice?rollParts[0]:d.chords,scale=w/span;
 const begin=left+Math.max(0,from-16)/scale,limit=left+Math.min(w,to+16)/scale;
 const glass=tint(g,top,h,[0,"#ecf6ff56"],[.26,"#ddeaff20"],[.7,"#bbd2ff12"],[.91,"#d3e8ff2a"]);
 const rim=tint(g,top,h,[0,"#ffffffb0"],[.25,"#d1eeff52"],[.72,"#ffffff18"],[.92,"#ffe2cb6b"]);
 const active=voice?tint(g,top,h,[0,"#fff4df"],[.36,"#ffddb3"],[.74,"#ffba74"],[.91,"#ffe5b9"]):
  tint(g,top,h,[0,"#ecfdff"],[.36,"#aeeaff"],[.74,"#67ccff"],[.91,"#b4f4ff"]);
 g.save();g.beginPath();g.rect(from,top,to-from,40);g.clip();g.clearRect(from,top,to-from,40);
 g.font='600 14px "Segoe UI Variable Text","Segoe UI",sans-serif';
 g.textAlign="center";g.textBaseline="middle";
 for(let i=firstAt(list,begin);i<list.length&&list[i].start<limit;i++){
  const e=voice?list[i]:cs(i),score=voice?e.velocity/127:e.confidence;
  const size=(e.end-e.start)*scale,gap=Math.min(3,size*.1);
  const a=(e.start-left)*scale+gap/2,b=a+Math.max(.65,size-gap);
  if(b<=0)continue;
  const on=i===playingChip,hover=i===litChip?.index,down=hover&&litChip.down;
  const start=Math.max(0,a),end=Math.min(w,b),mid=(start+end)/2;
  if(down&&!chipMotion.matches){
   g.save();g.translate(mid,top+18);g.scale(.97,.97);g.translate(-mid,-top-18);
  }
  const shape=new Path2D();
  shape.roundRect(a,top+1,b-a,35,Math.min(12,size*.27));
  if(!on){g.fillStyle=solidChips.matches?"#152134":"#08111e80";g.fill(shape)}
  g.fillStyle=on?active:glass;
  if(on){g.shadowColor=voice?"#ffbc769e":"#65ceffb0";g.shadowBlur=9}
  g.fill(shape);g.shadowBlur=0;
  if(hover){
   const x=chipMotion.matches?mid:litChip.x,y=chipMotion.matches?top+4:litChip.y;
   const spot=g.createRadialGradient(x,y,0,x,y,Math.min(100,Math.max(42,size*.75)));
   spot.addColorStop(0,down?"#ffffff42":"#e3f7ff29");spot.addColorStop(1,"#f9fbff00");
   g.fillStyle=spot;g.fill(shape);
   g.shadowBlur=7;g.shadowColor=voice?"#ffbf91ae":"#93ddffbc";
   g.strokeStyle=spot;g.lineWidth=3;g.stroke(shape);g.lineWidth=1;g.shadowBlur=0;
  }
  if(size>4){
   g.strokeStyle=down?"#fffffffa":on?"#ffffffcc":hover?"#d4efffa8":rim;g.stroke(shape);
  }
  if(size>28){
   const edge=g.createLinearGradient(a,top+1,b,top+36);
   edge.addColorStop(0,"#a1eaff7c");edge.addColorStop(.2,"#ffffff24");
   edge.addColorStop(.51,"#ffffff00");edge.addColorStop(.77,"#fff1d711");
   edge.addColorStop(1,"#ffd7b466");g.strokeStyle=edge;g.stroke(shape);
  }
  const inset=Math.min(7,(b-a)*.08),x=a+inset,length=b-a-inset*2;
  g.fillStyle=on?"#14243633":"#00000038";
  g.fillRect(x,top+30,length,2);
  g.fillStyle=on?"#104769ba":score==null?colors.muted:voice||score<.65?colors.amber:colors.audio;
  g.fillRect(x,top+30,Math.max(.5,length*(score??1)),2);
  if(end-start>=18){
   const text=voice?note(e.note):label(e);
   if(g.measureText(text).width+7<=end-start){
    g.fillStyle=on?"#0a2338":colors.paper;
    g.fillText(text,mid,top+16);
   }
  }
  if(down&&!chipMotion.matches)g.restore();
 }
 g.restore();
}
function hoverChip(e){
 let next=null;
 if(e&&d&&stripLayer?.song===d&&e.offsetY>=stripLayer.h-40&&e.offsetY<stripLayer.h&&e.offsetX>=0&&e.offsetX<waveW){
  const t=left+span*e.offsetX/waveW;
  const list=voiceMode()?rollParts[0]:d.chords;
  const i=firstAt(list,t),entry=list[i];
  if(entry&&t>=entry.start&&t<entry.end&&(!e.buttons||e.type==="pointerdown"||chipPoint?.index===i)){
   next={index:i,x:e.offsetX,y:e.offsetY,down:!!(e.buttons&1),
    from:Math.max(0,Math.floor((entry.start-left)*waveW/span)-14),
    to:Math.min(waveW,Math.ceil((entry.end-left)*waveW/span)+14)};
  }
 }
 if(!next&&!chipPoint)return;
 chipPoint=next;
 if(chipFrame)return;
 chipFrame=requestAnimationFrame(()=>{
  chipFrame=0;
  const prev=litChip;
  litChip=chipPoint;
  if(!!prev!==!!litChip)$("#timeline").style.cursor=litChip?"pointer":"";
  if(prev&&prev.index!==litChip?.index)drawChips(prev.from,prev.to);
  if(litChip)drawChips(litChip.from,litChip.to);
 });
}
for(const event of ["pointermove","pointerdown","pointerup"])$("#timeline").addEventListener(event,hoverChip);
for(const event of ["pointerleave","pointercancel"])$("#timeline").addEventListener(event,()=>hoverChip(null));
function timeline(){
 const base=scene($("#timeline")),played=scene($("#playedWave"));
 if(!d||!base||!played)return;
 const {g,w,h}=base,x=t=>(t-left)*w/span,limit=left+span;
 waveW=w;
 const key=[d.revision,left,span,Math.round(w*devicePixelRatio)].join("/");
 if(key!==winKey){
  winKey=key;detail=null;clearTimeout(detailTimer);
  const token=++requestID;
  detailTimer=setTimeout(async()=>{
   if(!d||span>300)return;
   const data=await api("waveform",{revision:d.revision,start:left,end:limit,bins:Math.round(w*1.8*devicePixelRatio)});
   if(token!==requestID||!d||!data.length)return;
   detail=data;timeline();
  },55);
 }
 const lanes=regionColors(),strip=h-40,startY=46;
 g.textBaseline="middle";g.font='500 12px "Segoe UI Variable Text","Segoe UI",sans-serif';
 const bar=barLength(),beat=bar/parseInt(d.meter);
 if(w*beat/span>4)for(let i=Math.ceil((left-d.offset)/beat);i*beat+d.offset<limit;i++){
  const px=Math.round(x(i*beat+d.offset))+.5;
  g.fillStyle=i%parseInt(d.meter)===0?"#ffffff1a":"#ffffff0c";g.fillRect(px,startY,1,strip-startY);
 }
 const step=[.1,.2,.5,1,2,2.5,5,10,15,30,60,120,300,600].find(v=>v*w/span>=64)||900;
 for(let j=Math.ceil(left/(step/5)-1e-6);j*step/5<limit;j++){
  let time=j*step/5,px=Math.round(x(time));
  g.fillStyle=j%5?"#ffffff32":"#ffffff70";g.fillRect(px,j%5?20:16,1,j%5?3:7);
  if(j%5===0&&px<w-42){
   g.fillStyle="#f3f7ff";g.fillText(Math.abs(time-Math.round(time))>.001?precise(time).slice(0,-1):clock(Math.round(time)),px+(px<6?9:4),10);
  }
 }
 function textLane(x1,x2,y,str,col){
  const start=Math.max(0,x1),end=Math.min(w,x2);
  if(g.measureText(str).width+15>end-start)return false;
  g.fillStyle=col;
  g.fillText(str,start+9,y);
  return true;
 }
 for(let i=firstAt(d.sections,left);i<d.sections.length;i++){
  const s=d.sections[i];if(s.start>=limit)break;
  const a=x(s.start),b=x(s.end),c=lanes[i%lanes.length];
  const width=Math.max(.5,b-a-2);
  g.fillStyle=c;g.globalAlpha=.14;g.beginPath();g.roundRect(a,24,width,21,4);g.fill();
  g.globalAlpha=.75;g.fillRect(a+1,24,Math.max(.5,width-2),1);g.globalAlpha=1;
  const name=localized(s.label);
  if(s.key===d.key&&s.scale===d.scale||!textLane(a,b,35,name+"   ·   "+s.key+" "+s.scale,c))textLane(a,b,35,name,c);
 }
 g.fillStyle=colors.rule;g.fillRect(0,(startY+strip)/2,w,1);
 drawPeaks(g,played.g,w,startY+2,strip-2,detail);
 stripLayer={g,w,h,song:d};litChip=chipPoint=null;$("#timeline").style.cursor="";
 playingChip=voiceMode()?-1:ci;drawChips();
 const min=Math.min(1.6,d.duration);
 $("[data-act=zoomin]").disabled=span<=min+.001;
 $("[data-act=zoomout]").disabled=span>=d.duration-.001;
 $("[data-act=fit]").disabled=span>=d.duration-.001;
 $("#confidence").hidden=voiceMode();
 $("#roman").hidden=voiceMode();
 $("#help").textContent=voiceMode()?t("Nhấp để tua, kéo để lặp, nhấp đúp để nghe nốt","Click to seek, drag to loop, double-click to hear a note"):tr("guide");
 drawSelection();cursor(pos);
}
function drawSelection(){
 const range=drag&&Math.abs(drag.a-drag.b)>.08?[drag.a,drag.b]:ab,sel=$("#selection");
 sel.hidden=!range;if(!range)return;
 let [a,b]=range;
 sel.style.left=((Math.min(a,b)-left)/span*100)+"%";
 sel.style.width=Math.abs(a-b)/span*100+"%";
}
// Match the time ruler's played/unplayed split without sampling audio on every frame.
const playedOverview=document.createElement("canvas");
playedOverview.setAttribute("aria-hidden","true");
playedOverview.style.cssText="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;clip-path:inset(0 100% 0 0)";
$("#overview").after(playedOverview);
function overview(){
 const layer=scene($("#overview")),played=scene(playedOverview);if(!layer||!played||!d)return;
 const {g,w,h}=layer,pg=played.g;
 const n=Math.ceil(w/2.8),stride=w/n,shape=new Path2D();
 for(let i=0;i<n;i++){
  let v=0;
  for(let j=Math.floor(i*d.peaks.length/n);j<Math.ceil((i+1)*d.peaks.length/n);j++)v=Math.max(v,d.peaks[j]||0);
  const a=Math.max(1.5,v*(h/2-2));
  shape.roundRect(i*stride,h/2-a,1.75,a*2,.85);
 }
 g.fillStyle=tint(g,0,h,[0,"#efeaffd9"],[.5,"#d4d4ffc7"],[1,"#ccd9ffad"]);g.fill(shape);
 pg.fillStyle=tint(pg,0,h,[0,"#e9fdff"],[.5,"#87e8ff"],[1,"#75c9ff"]);pg.fill(shape);
 if(span<d.duration-.001)for(const ctx of [g,pg]){
  ctx.fillStyle="#8ddaff24";ctx.fillRect(w*left/d.duration,0,w*span/d.duration,h);
  ctx.fillStyle=colors.signal;for(const s of [left,left+span])ctx.fillRect(w*s/d.duration,0,1,h);
 }
}
function pianoRoll(){
 if(!d||tab!=="roll")return;
 const layer=scene($("#notes"));if(!layer)return;
 const {w,h,g}=layer;rollW=w;
 const keyboard=34, x=t=>keyboard+(t-left)/span*(w-keyboard);
 const active=rollParts.map(list=>{
  const visible=[];
  let start=firstAt(list,left);
  if(list===rollParts[0]&&midiSource!=="arrangement"){
   // A chord can contain several long notes crossing the left page boundary.
   while(start>0&&list[start-1].latest>left)start--;
  }
  for(let i=start;i<list.length&&list[i].start<left+span;i++)if(list[i].end>left)visible.push(list[i]);
  return visible;
 });
 let lo=128,hi=-1;
 for(const group of active)for(const e of group)for(let n of e.notes||[e.note]){lo=Math.min(lo,n);hi=Math.max(hi,n)}
 if(hi<0){lo=48;hi=72}
 const pad=Math.max(2,Math.ceil(((voiceMode()?13:18)-hi+lo)/2));
 lo=Math.max(0,lo-pad);hi=Math.min(127,hi+pad);
 const rh=h/(hi-lo+1),y=n=>(hi-n)*rh;
 g.font='500 11px "Segoe UI Variable Text","Segoe UI",sans-serif';g.textBaseline="middle";
 g.fillStyle="#080e1a42";g.fillRect(0,0,keyboard-1,h);
 for(let i=lo;i<=hi;i++){
  const accidental=names[i%12].length>1;
  if(accidental){g.fillStyle="#070b162b";g.fillRect(keyboard,y(i),w-keyboard,rh)}
  if(i%12===0||rh>7){
   g.fillStyle=i%12===0?"#f3faff26":"#f3faff0d";
   g.fillRect(keyboard,Math.round(y(i)+rh)-1,w-keyboard,1);
  }
  g.fillStyle=accidental?"#080b152d":"#f4f9ff15";g.fillRect(0,y(i),keyboard-2,Math.max(1,rh-.55));
 }
 for(let i=lo;i<=hi;i++){
  if(i%12===0&&rh>1.6){
   const baseline=clamp(y(i)+rh/2,9,h-9);
   g.fillStyle="#1017248c";g.fillRect(0,baseline-7,keyboard-2,14);
   g.fillStyle=colors.paper;g.fillText(note(i),8,baseline);
  }
 }
 const step=barLength(),count=parseInt(d.meter),beat=step/count;
 const interval=beat*(w-keyboard)/span>9?1:count*Math.max(1,Math.ceil(span*7/w/step));
 for(let i=Math.ceil((left-d.offset)/beat/interval)*interval;i*beat+d.offset<left+span;i+=interval){
  g.fillStyle=i%count===0?"#e7f4ff32":"#e7f4ff12";
  g.fillRect(Math.round(x(i*beat+d.offset)),0,1,h);
 }
 const arranged=midiSource==="arrangement";
 active.forEach((group,i)=>{
  const shade=arranged?[colors.audio,colors.sage,colors.amber][i]:midiSource==="hum"?colors.amber:colors.signal;
  for(const e of group)for(const n of e.notes||[e.note]){
   const a=Math.max(x(e.start),keyboard),b=Math.min(w,x(e.end));
   const width=Math.max(1,b-a-Math.min(1.5,(b-a)*.08)),height=Math.max(1.6,rh-1);
   g.fillStyle=shade;
   g.globalAlpha=e.velocity ? .7+.3*e.velocity/127 : .99;
   if(height>4&&width>4){
    g.beginPath();g.roundRect(a,y(n)+.5,width,height,Math.min(3,height*.35));g.fill();
    g.fillStyle="#ffffff73";g.fillRect(a+1,y(n)+.5,width-2,.9);
    if(height>=7){g.fillStyle="#091d4030";g.fillRect(a+1,y(n)+height-.5,width-2,1)}
   }else g.fillRect(a,y(n)+.5,width,height);
   if(width>30&&height>=10){g.fillStyle="#10182b";g.globalAlpha=1;g.fillText(note(n),a+4,y(n)+rh/2)}
  }
 });
 g.globalAlpha=1;cursor(pos);
}
let previousBeat=-1;
function cursor(time){
 if(!d)return;
 const voice=voiceMode();
 musicLight(time,voice);
 if(voice){
  vocalInfo(time);
  const e=rollParts[0][vocalIndex],active=e&&time>=e.start&&time<e.end?vocalIndex:-1;
  if(active!==playingChip){playingChip=active;drawChips()}
 }
 let f=clamp((time-left)/span,0,1);
 $("#cursor").style.transform=`translate3d(${Math.max(0,f*waveW-1)}px,0,0)`;
 $(".played").style.clipPath=`inset(0 ${(1-f)*100}% 0 0)`;
 if(tab==="roll")$("#rollCursor").style.transform=`translate3d(${34+(rollW-35)*f}px,0,0)`;
 if(tab==="bars"&&lastBar>=0){
  const beats=parseInt(d.meter);
  const origin=lastBar===0?0:(d.offset>.02?d.offset+(lastBar-1)*barLength():lastBar*barLength());
  const beat=clamp(Math.floor((time-origin)*beats/barLength()+1e-6),0,beats-1);
  if(beat!==previousBeat){
   previousBeat=beat;
   const ticks=$("#bars").children[lastBar]?.querySelectorAll(".ticks i");
   ticks?.forEach((el,i)=>css(el,"past",beat>=0&&i<=beat%ticks.length));
  }
 }
 playedOverview.style.clipPath=`inset(0 ${(1-clamp(time/d.duration,0,1))*100}% 0 0)`;
 if(!scrubbing)$("#scrub").value=Math.round(time/d.duration*100000);
 window.syncGlassRanges?.();
 if($("#clock").textContent!==clock(time))$("#clock").textContent=clock(time);
}
function redraw(){if(d){
 const phrase=$("#phrase");
 css(phrase,"overflow",phrase.scrollWidth>phrase.clientWidth);
 timeline();overview();pianoRoll();
}}
function buildGrid(){
 const bars=[],step=barLength(),meter=Number(d.meter.split("/")[0]);
 let i=0,ptr=0;
 for(let start=0;start<d.duration-.00001;){
  const end=Math.min(d.duration,start==0&&d.offset>.02?d.offset:start+step);
  if(start>=end)break;
  const buttons=[];
  for(let j=chordAt(start);j<d.chords.length&&cs(j).start<end-.00001;j++){
   const c=cs(j);
   if(Math.min(c.end,end)-Math.max(c.start,start)<.085&&end-start>.16&&c.end-c.start>.1)continue;
   const at=Math.max(start,c.start),primary=label(c),secondary=roman?c.name:c.roman;
   buttons.push(`<button data-chord="${j}" data-at="${at}" aria-label="${tr("bar")} ${i+1}, ${primary}, ${precise(at)}" title="${primary} · ${pct(c.confidence)}">
     <b>${primary}</b><small>${secondary}</small></button>`);
  }
  while(ptr<d.sections.length&&d.sections[ptr].start<start-.01)ptr++;
  const section=d.sections[ptr];
  let mark="";
  if(section&&section.start<end-.01){
   mark=`<span style="color:${regionColors()[ptr%4]}">${localized(section.label)}</span>`;ptr++;
  }
  let ticks="";
  for(let j=0;j<meter;j++)ticks+="<i></i>";
  bars.push(`<div class="bar ${buttons.length>1?"many":""}" data-bar="${i}" data-at="${start}">
    <div class="measure"><small>${i+1}</small>${mark}</div>
    <div class="voicings">${buttons.join("")||`<button data-at="${start}">${label(cs(chordAt(start)))}</button>`}</div>
    <div class="ticks">${ticks}</div></div>`);
  i++;start=end;
 }
 $("#bars").innerHTML=bars.join("");
}
function followBar(el){
 const list=$("#bars");if(!el||tab!=="bars"||manualScroll>performance.now())return;
 if(el.offsetTop<list.scrollTop||el.offsetTop+el.offsetHeight>list.scrollTop+list.clientHeight){
  list.scrollTop=el.offsetTop-Math.max(0,list.clientHeight/2-el.offsetHeight/2);
 }
}
function highlight(time){
 if(!d)return;
 const i=chordAt(time),bar=clamp(barAt(time),0,$("#bars").childElementCount-1);
 if(i!==ci||bar!==lastBar){
  const old=$("#bars").children[lastBar],el=$("#bars").children[bar];
  old?.classList.remove("now");old?.querySelector(".on")?.classList.remove("on");
  el?.classList.add("now");el?.querySelector(`[data-chord="${i}"]`)?.classList.add("on");
  followBar(el);lastBar=bar;previousBeat=-1;
 }
 if(ci!==i){
  ci=i;const c=cs(i),conf=pct(c.confidence);
  $("#current").textContent=c.name;
  $("#chordTime").textContent=precise(c.start)+" – "+precise(c.end);
  $("#confidence").innerHTML=`<i></i>${tr("confidence")} <b>${conf}</b>`;
  css($("#confidence"),"low",c.confidence!=null&&c.confidence<.65);
  $("#score").textContent=tr("bar")+" "+(bar+1);
  $("#function").innerHTML=`<b>${c.roman}</b><span>${localized(c.role)}</span>`;
  $("#pitches").textContent=c.notes.map(note).join("  ·  ")||tr("emptyChord");
  $("#alternates").hidden=!c.options.length;
  $(".hear").disabled=!c.notes.length;
  $("#suggestions").innerHTML=c.options.map(v=>`<button class="soft" data-suggest="${v}" title="${tr("preview")} ${v}">${v}</button>`).join("");
  diagram();
  if(!voiceMode()){playingChip=ci;drawChips()}
 }
 const counter=tr("bar")+" "+(bar+1);if($("#score").textContent!==counter)$("#score").textContent=counter;
}
async function diagram(){
 if(!d||ci<0)return;
 const c=cs(ci),el=$("#diagram"),pitches=c.notes;
 css(el,"guitar",inst==="Guitar");
 for(const btn of $$("[data-inst]"))pressed(btn,btn.dataset.inst===inst);
 if(inst==="Guitar"){
  const {frets}=await api("describe",c.name);
  if(!d||ci<0||c!==cs(ci)||inst!=="Guitar")return;
  if(!frets.length){el.textContent=tr("frets");return}
  const start=Math.max(1,Math.min(...frets.filter(f=>f>0),12));
  let svg="";
  for(let i=0;i<5;i++)svg+=`<path d="M26 ${24+i*22}h130" stroke="#868a9d" stroke-width="${!i&&start==1?3:1}"/>`;
  frets.forEach((f,i)=>{
   let x=26+i*26;
   svg+=`<path d="M${x} 24v88" stroke="#b2b8c9"/><text x="${x}" y="14">${f<0?"×":f==0?"○":""}</text><text x="${x}" y="127">${"EADGBe"[i]}</text>`;
   if(f>0)svg+=`<circle cx="${x}" cy="${35+(f-start)*22}" r="8" fill="${colors.signal}"/>`;
  });
  el.innerHTML=`<svg viewBox="0 0 182 132" height="100%" aria-label="Guitar ${c.name}, ${frets.join(" ")}" role="img" text-anchor="middle" font-size="12" fill="${colors.paper}"><text x="10" y="38">${start}</text>${svg}</svg>`;return;
 }
 drawKeys(el,pitches);
}
function drawKeys(el,pitches){
 const minNote=pitches.length?Math.min(...pitches):48;
 const first=Math.max(0,Math.floor(minNote/12)*12-(minNote%12<4&&minNote>=12?5:0));
 let last=Math.min(127,Math.max(first+23,...pitches));
 if(names[last%12].length>1&&last<127)last++;
 let white=0,keys="";
 for(let n=first;n<=last;n++)if(names[n%12].length===1)white++;
 let i=0;
 for(let n=first;n<=last;n++){
  const black=names[n%12].length>1,lit=pitches.includes(n);
  keys+=`<button class="key ${black?"black":""} ${lit?n===pitches[0]?"root":"lit":""}" data-note="${n}" aria-label="${note(n)}" title="${note(n)}" style="left:${100*(i-(black?.32:0))/white}%;width:${(black?64:100)/white}%">${lit?"<i></i>":""}</button>`;
  if(!black)i++;
 }
 const focus=document.activeElement?.dataset.note;
 el.innerHTML=keys;
 if(focus)el.querySelector(`[data-note="${focus}"]`)?.focus({preventScroll:true});
}
