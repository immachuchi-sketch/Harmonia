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
function firstBar(){
 return d.offset>0?-1:Math.floor(timeToBeat(0)/parseInt(d.meter));
}
function barAt(time){
 return Math.max(0,Math.floor(playingBeat(time)/parseInt(d.meter))-firstBar());
}
function barNumber(i){return i+firstBar()+1||"–"}
let detail=null,detailTimer,requestID=0,waveW=0,rollW=0,winKey="";
const regionColors=()=>[colors.lilac,colors.ice,colors.muted,colors.amber];

function drawPeaks(base,played,w,top,btm,data){
 if(!data)return;
 drawSpectrum(base,w,top,btm,data);
 drawSpectrum(played,w,top,btm,data,true);
}
let stripLayer=null,playingChip=-1,chipFrame=0,chipPoint=null,litChip=null;
// Use the same device-pixel boundary for both sides of a transition. Never
// stretch text to the duration of a chord or spill into the next segment.
function segmentLabel(g,name,available){
 const room=available-(available<50?6:12);
 if(room<8)return "";
 if(g.measureText(name).width<=room)return name;
 if(room<28)return "";
 const root=name.match(/^[A-G][b#♭♯]?(?:m(?!aj))?/)?.[0];
 const short=root&&root.length<name.length?root+"…":"";
 return short&&g.measureText(short).width<=room?short:"";
}
function drawChips(from=0,to=waveW){
 if(!stripLayer||!d||stripLayer.song!==d)return;
 const {g,w,h}=stripLayer,voice=voiceMode(),ratio=g.getTransform().a;
 const snap=x=>Math.round(x*ratio)/ratio;
 const list=voice?rollParts[0]:d.chords,scale=w/span,top=snap(h-35),height=32;
 const begin=left+Math.max(0,from-1)/scale,limit=left+Math.min(w,to+1)/scale;
 g.save();g.beginPath();g.rect(snap(from),snap(h-40),snap(to)-snap(from),41);g.clip();
 g.clearRect(0,snap(h-40),w+1,41);
 g.font='600 13px "Segoe UI Variable Text","Segoe UI",sans-serif';
 g.textAlign="center";g.textBaseline="middle";
 for(let i=firstAt(list,begin);i<list.length&&list[i].start<limit;i++){
  const e=list[i],stop=Math.min(e.end,list[i+1]?.start??e.end);
  const a=Math.max(0,snap((e.start-left)*scale)),b=Math.min(w,snap((stop-left)*scale));
  if(b<=a)continue;
  const hover=i===litChip?.index,on=i===playingChip;
  g.fillStyle=on?"#f5f5f7":hover?(litChip.down?"#ffffff2b":"#ffffff21"):"#ffffff0e";
  g.fillRect(a,top,b-a,height);
  if(!on&&a>0&&b-a>=2){
   g.fillStyle="#ffffff1a";g.fillRect(a,top,1/ratio,height);
  }
  const text=segmentLabel(g,voice?note(e.note):label(e),b-a);
  if(text){
   g.fillStyle=on?"#09090b":hover?"#ffffff":"#ededf1";
   g.fillText(text,snap((a+b)/2),top+height/2);
  }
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
 if(next?.index===chipPoint?.index&&next?.down===chipPoint?.down)return;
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
 alignStems();
 const base=scene($("#timeline")),played=scene($("#playedWave"));
 if(!d||!base||!played)return;
 const {g,w,h}=base,x=t=>(t-left)*w/span,limit=left+span;
 waveW=w;
 const key=waveKey(d.bus,left,limit,w);
 if(key!==winKey){
  winKey=key;detail=null;clearTimeout(detailTimer);
  const token=++requestID;
  detailTimer=setTimeout(async()=>{
   if(!d||key!==waveKey(d.bus,left,left+span,w))return;
   const data=await waveData(d.bus,left,limit,w).catch(error);
   if(token!==requestID||!d||!data?.length)return;
   detail=data;timeline();
  },55);
 }
 const lanes=regionColors(),strip=h-40,startY=46;
 g.textBaseline="middle";g.font='500 12px "Segoe UI Variable Text","Segoe UI",sans-serif';
 gridLines(g,w,startY,strip-startY,true);
 function textLane(x1,x2,y,str,col){
  const start=Math.max(0,x1),end=Math.min(w,x2);
  if(g.measureText(str).width+15>end-start)return false;
  g.fillStyle=col===colors.muted?"#d5d5db":col;
  g.fillText(str,start+9,y);
  return true;
 }
 for(let i=firstAt(d.sections,left);i<d.sections.length;i++){
  const s=d.sections[i];if(s.start>=limit)break;
  const a=x(s.start),b=x(s.end),c=lanes[i%lanes.length];
  const width=Math.max(.5,b-a-2);
  g.fillStyle=c;g.globalAlpha=.055;g.beginPath();g.roundRect(a,24,width,21,4);g.fill();
  g.globalAlpha=.12;g.fillRect(a+1,24,Math.max(.5,width-2),1);g.globalAlpha=1;
  const name=localized(s.label);
  if(s.key===d.key&&s.scale===d.scale||!textLane(a,b,35,name+"   ·   "+s.key+" "+s.scale,c))textLane(a,b,35,name,c);
 }
 g.fillStyle=colors.rule;g.fillRect(0,(startY+strip)/2,w,1);
 let columns=detail;
 if(!columns){
  const full=wholeKey===waveKey(d.bus,0,d.duration,$("#overview").clientWidth)?wholeData:wavePreview();
  if(full)columns=full.slice(Math.floor(left/d.duration*full.length),Math.ceil(limit/d.duration*full.length));
 }
 drawPeaks(g,played.g,w,startY+2,strip-2,columns);
 if(syncMode)paintAnchors(g,w,strip);
 stripLayer={g,w,h,song:d};litChip=chipPoint=null;$("#timeline").style.cursor="";
 playingChip=voiceMode()?-1:ci;drawChips();
 const min=Math.min(1.6,d.duration);
 $("[data-act=zoomin]").disabled=span<=min+.001;
 $("[data-act=zoomout]").disabled=span>=d.duration-.001;
 $("[data-act=fit]").disabled=span>=d.duration-.001;
 $("#confidence").hidden=voiceMode();
 $("#roman").hidden=voiceMode();
 $("#help").textContent=syncMode?t("Nhấp để đặt con trỏ · Shift + kéo để trượt lưới · Alt + kéo vạch ô để chỉnh BPM","Click to locate · Shift + drag to slip · Alt + drag a bar line to set BPM"):voiceMode()?t("Nhấp để tua, kéo để lặp, nhấp đúp để nghe nốt","Click to seek, drag to loop, double-click to hear a note"):tr("guide");
 drawSelection();cursor(pos);
}
function drawSelection(){
 const range=drag&&Math.abs(drag.a-drag.b)>.08?[drag.a,drag.b]:ab,sel=$("#selection");
 for(const node of $$(".stemLoop")){
  node.hidden=!range;
  if(range){
   node.style.left=(Math.min(...range)-left)/span*100+"%";
   node.style.width=Math.abs(range[1]-range[0])/span*100+"%";
  }
 }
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
// Keep the stereo rasters across pan frames. Only the viewport marks move.
const overviewImages=new WeakMap();
function overviewLayer(ctx,w,h,data,played){
 if(!data)return;
 const {width,height}=ctx.canvas;
 let saved=overviewImages.get(ctx.canvas);
 if(!saved||saved.data!==data||width!==saved.image.width||height!==saved.image.height){
  const image=document.createElement("canvas");
  image.width=width;image.height=height;
  drawSpectrum(image.getContext("2d"),w,1,h-1,data,played);
  saved={image,data};overviewImages.set(ctx.canvas,saved);
 }
 ctx.drawImage(saved.image,0,0,w,h);
}
function overview(){
 const layer=scene($("#overview")),played=scene(playedOverview);if(!layer||!played||!d)return;
 const {g,w,h}=layer,pg=played.g;
 const full=overviewData(w);renderNavigator();
 overviewLayer(g,w,h,full,false);
 overviewLayer(pg,w,h,full,true);
 if(span<d.duration-.001)for(const ctx of [g,pg]){
  ctx.fillStyle="#cbcbcb0a";ctx.fillRect(w*left/d.duration,0,w*span/d.duration,h);
  ctx.fillStyle=colors.signal;for(const s of [left,left+span])ctx.fillRect(w*s/d.duration,0,1,h);
 }
}
// The grid stays static. Repaint only the sounding notes when crossing an
// onset or release, including seeks and loops in either direction.
let noteLight;
function updateNoteLight(t){
 const light=noteLight;
 if(!light||light.song!==d||tab!=="roll")return;
 const {g,w,h,events}=light;
 if(!playing){
  if(light.index!==-1){g.clearRect(0,0,w,h);light.index=-1}
  return;
 }
 let low=0,high=events.length;
 while(low<high){
  const i=(low+high)>>1;
  if(events[i].at<=t)low=i+1;else high=i;
 }
 if(low===light.index)return;
 if(low<light.index||light.index<0){
  light.held.clear();light.index=0;
 }
 while(light.index<low){
  const ev=events[light.index++];
  if(ev.on)light.held.add(ev.bar);else light.held.delete(ev.bar);
 }
 g.clearRect(0,0,w,h);
 g.save();g.shadowBlur=6;
 for(const bar of light.held){
  g.shadowColor=bar.tone.base+"ae";g.fillStyle=bar.tone.lit;g.fill(bar.path);
 }
 g.restore();
 for(const bar of light.held){
  g.fillStyle="#101014";
  if(bar.caption)g.fillText(bar.caption,bar.a+4,bar.mid);
  else if(bar.width>=8&&bar.height>=3)g.fillRect(bar.a+1,bar.mid-1,2,2);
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
 g.fillStyle="#09090c52";g.fillRect(0,0,keyboard-1,h);
 for(let i=lo;i<=hi;i++){
  const accidental=names[i%12].length>1;
  if(accidental){g.fillStyle="#0c0c0c2b";g.fillRect(keyboard,y(i),w-keyboard,rh)}
  if(i%12===0||rh>7){
   g.fillStyle=i%12===0?"#ffffff19":"#ffffff0f";
   g.fillRect(keyboard,Math.round(y(i)+rh)-1,w-keyboard,1);
  }
  g.fillStyle=accidental?"#0c0c0c2d":"#f9f9f915";g.fillRect(0,y(i),keyboard-2,Math.max(1,rh-.55));
 }
 for(let i=lo;i<=hi;i++){
  if(i%12===0&&rh>1.6){
   const baseline=clamp(y(i)+rh/2,9,h-9);
   g.fillStyle="#1717178c";g.fillRect(0,baseline-7,keyboard-2,14);
   g.fillStyle=colors.paper;g.fillText(note(i),8,baseline);
  }
 }
 const count=parseInt(d.meter),beat=minPulse(),step=beat*count;
 const interval=beat*(w-keyboard)/span>9?1:count*Math.max(1,Math.ceil(span*7/w/step));
 for(let i=Math.ceil(timeToBeat(left)/interval)*interval;i<timeToBeat(left+span);i+=interval){
  g.fillStyle=i%count===0?"#ffffff20":"#ffffff0f";
  g.fillRect(Math.round(x(beatToTime(i))),0,1,h);
 }
 const highlights=scene($("#activeNotes"));
 const events=[],ratio=g.getTransform().a;
 if(highlights){
  highlights.g.font=g.font;highlights.g.textBaseline="middle";
  noteLight={...highlights,song:d,events,index:-1,held:new Set()};
 }
 active.forEach((group,i)=>{
  const role=rollTone(i);
  for(const e of group)for(const n of e.notes||[e.note]){
   const a=Math.round(Math.max(x(e.start),keyboard)*ratio)/ratio,b=Math.min(w,x(e.end));
   const width=Math.max(1/ratio,b-a-Math.min(1.5,(b-a)*.08));
   const top=Math.round((y(n)+Math.min(.55,rh*.12))*ratio)/ratio;
   const height=Math.max(1/ratio,Math.round((rh-Math.min(1.1,rh*.22))*ratio)/ratio);
   const path=new Path2D();
   path.roundRect(a,top,width,height,Math.min(2.5,height*.36,width/2));
   const tone=noteTone(role,n);
   g.fillStyle=tone.base;g.globalAlpha=e.velocity ? .9+.1*e.velocity/127:1;g.fill(path);g.globalAlpha=1;
   const caption=height>=11&&width>g.measureText(note(n)).width+8?note(n):"";
   const bar={path,a,mid:top+height/2,width,height,caption,tone};
   if(caption){g.fillStyle="#101014";g.fillText(caption,a+4,bar.mid)}
   events.push({at:e.start,on:true,bar},{at:e.end,on:false,bar});
  }
 });
 events.sort((a,b)=>a.at-b.at);
 cursor(pos);
}
let previousBeat=-1;
function cursor(time){
 if(!d)return;
 updateNoteLight(time);
 if(document.body.classList.contains("mini"))$("#miniChord").textContent=cs(chordAt(time)).name;
 const voice=voiceMode();

 if(voice){
  vocalInfo(time);
  const e=rollParts[0][vocalIndex],active=e&&time>=e.start&&time<e.end?vocalIndex:-1;
  if(active!==playingChip){playingChip=active;drawChips()}
 }
 const visible=time>=left&&time<=left+span;
 if($("#cursor").hidden===visible)$("#cursor").hidden=$("#rollCursor").hidden=!visible;
 let f=clamp((time-left)/span,0,1);
 $("#cursor").style.transform=`translate3d(${Math.max(0,Math.min(waveW-1,f*waveW))}px,0,0)`;
 $(".played").style.clipPath=`inset(0 ${(1-f)*100}% 0 0)`;
 if(tab==="mixer"&&d.stems)readStemPosition(time);
 if(tab==="mixer")$("#mixer").style.setProperty("--playhead",visible?f*100+"%":"-5px");
 if(tab==="roll")$("#rollCursor").style.transform=`translate3d(${34+(rollW-35)*f}px,0,0)`;
 if(tab==="bars"&&lastBar>=0){
  const beats=parseInt(d.meter);
  const beat=playingBeat(time)%beats;
  if(beat!==previousBeat){
   previousBeat=beat;
   const ticks=$("#bars").children[lastBar]?.querySelectorAll(".ticks i");
   ticks?.forEach((el,i)=>css(el,"past",beat>=0&&i<=beat%ticks.length));
  }
 }
 playedOverview.style.clipPath=`inset(0 ${(1-clamp(time/d.duration,0,1))*100}% 0 0)`;
 if(!scrubbing){
  const target=Math.round(time/d.duration*100000);
  if($("#scrub").valueAsNumber!==target){$("#scrub").value=target;window.syncScrub?.()}
 }
 if($("#clock").textContent!==clock(time))$("#clock").textContent=clock(time);
}
function redraw(){if(d){
 const phrase=$("#phrase");
 css(phrase,"overflow",phrase.scrollWidth>phrase.clientWidth);
 timeline();overview();pianoRoll();drawStems();
}}
function buildGrid(){
 const bars=[],meter=parseInt(d.meter),base=firstBar();
 let i=0,ptr=0;
 for(let start=0;start<d.duration-.00001;){
  const end=Math.min(d.duration,beatToTime((base+i+1)*meter));
  if(start>=end)break;
  const buttons=[];
  for(let j=chordAt(start);j<d.chords.length&&cs(j).start<end-.00001;j++){
   const c=cs(j);
   if(Math.min(c.end,end)-Math.max(c.start,start)<.085&&end-start>.16&&c.end-c.start>.1)continue;
   const at=Math.max(start,c.start),primary=label(c),secondary=roman?c.name:c.roman;
   buttons.push(`<button data-chord="${j}" data-at="${at}" aria-label="${tr("bar")} ${barNumber(i)}, ${primary}, ${precise(at)}" title="${primary} · ${pct(c.confidence)}">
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
    <div class="measure"><small>${barNumber(i)}</small>${mark}</div>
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
  $("#score").textContent=tr("bar")+" "+barNumber(bar);
  followBar(el);lastBar=bar;previousBeat=-1;
 }
 if(ci!==i){
  ci=i;const c=cs(i),conf=pct(c.confidence);
  $("#current").textContent=c.name;css($("#current"),"long",c.name.length>6);
  $("#current").title=c.name;$("#function").title=c.roman+" · "+localized(c.role);
  $("#chordTime").textContent=precise(c.start)+" – "+precise(c.end);
  $("#confidence").innerHTML=`<i></i>${tr("confidence")} <b>${conf}</b>`;
  css($("#confidence"),"low",c.confidence!=null&&c.confidence<.65);
  $("#function").innerHTML=`<b>${c.roman}</b><span>${localized(c.role)}</span>`;
  $("#pitches").textContent=c.notes.map(note).join("  ·  ")||tr("emptyChord");
  $("#alternates").hidden=!c.options.length;
  $(".hear").disabled=!c.notes.length;
  $("#suggestions").innerHTML=c.options.map(v=>`<button class="soft" data-suggest="${v}" title="${tr("preview")} ${v}">${v}</button>`).join("");
  diagram();
  if(!voiceMode()){playingChip=ci;drawChips()}
 }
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
  for(let i=0;i<5;i++)svg+=`<path d="M26 ${24+i*22}h130" stroke="#8c8c8c" stroke-width="${!i&&start==1?3:1}"/>`;
  frets.forEach((f,i)=>{
   let x=26+i*26;
   svg+=`<path d="M${x} 24v88" stroke="#b9b9b9"/><text x="${x}" y="14">${f<0?"×":f==0?"○":""}</text><text x="${x}" y="127">${"EADGBe"[i]}</text>`;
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
