"use strict";
// WebView2 draws a single stereo envelope column per physical display pixel.
// No resampling or spectrum work is done on playback frames.
let waveStyle="color";
const layers=new Map();
const namesOfBuses=()=>[t("Toàn bài","Full Mix"),...d.stemKeys.map(trackName)];
function waveKey(bus,a,b,w){
 return [d.revision,d.stemVersion,bus,a,b,Math.min(4800,Math.round(w*devicePixelRatio)),waveStyle].join("/");
}
function waveData(bus,a,b,w){
 const key=waveKey(bus,a,b,w);
 let job=layers.get(key);
 if(!job){
  const request={revision:d.revision,stemVersion:d.stemVersion,bus,start:a,end:b,
    bins:Math.min(4800,Math.round(w*devicePixelRatio)),style:waveStyle};
  job=api("waveform",request).then(async values=>{
   if(values?.length)return values;
   await new Promise(resolve=>setTimeout(resolve,80));
   return d&&key===waveKey(bus,a,b,w)?api("waveform",request):[];
  });
  layers.set(key,job);
  if(layers.size>28)layers.delete(layers.keys().next().value);
  const drop=()=>{if(layers.get(key)===job)layers.delete(key)};
  job.then(v=>{if(!v?.length)drop()},drop);
 }
 return job;
}
function setWaves(style){
 waveStyle=style||"color";
 document.documentElement.dataset.waveform=waveStyle;
 redraw();
}
const frequencyRamp=Array.from({length:512},(_,i)=>{
 const palette=[[0,[221,112,112]],[.21,[248,151,140]],[.4,[255,230,176]],[.57,[255,250,218]],[.84,[179,241,213]],[1,[157,232,244]]];
 const u=i/511,j=Math.max(1,palette.findIndex(([v])=>v>=u)),[a,c]=palette[j-1],[b,z]=palette[j];
 return "rgb("+c.map((v,k)=>Math.round(v+(z[k]-v)*(u-a)/(b-a))).join(",")+")";
});
function drawSpectrum(g,w,top,bottom,values,played=false){
 if(!values?.length||bottom<=top)return;
 const ratio=g.canvas.width/w,n=values.length,center=Math.round((top+bottom)*ratio/2);
 const scale=Math.max(1,(bottom-top)*ratio*.49);
 let max=1;
 for(const p of values)max=Math.max(max,p[0],-p[1]);
 const amp=v=>Math.round(scale*Math.pow(Math.min(1,Math.max(0,v)/max),.71));
 const multi=waveStyle==="multiband"&&values[0].length===6;
 const spectral=waveStyle==="color"&&values[0].length===4;
 g.save();g.resetTransform();g.beginPath();g.rect(0,Math.round(top*ratio),g.canvas.width,Math.round((bottom-top)*ratio));g.clip();
 let hue=0;
 for(let i=0;i<n;i++){
  const p=values[i],x=Math.round(i*g.canvas.width/n),width=Math.round((i+1)*g.canvas.width/n)-x;
  if(!width)continue;
  const high=amp(p[0]),low=amp(-p[1]),r=amp(p[2]);
  if(!high&&!low)continue;
  if(multi){
   g.globalAlpha=.23;g.fillStyle="#f0f0f0";g.fillRect(x,center-high,width,high+low);
   // Nested bands retain individual channel energy even on dense clips.
   const sizes=[amp(p[3]),amp(p[4]),amp(p[5])],sum=sizes[0]+sizes[1]+sizes[2];
   if(!sum)continue;
   let outer=1;
   g.globalAlpha=1;
   for(const k of [0,1,2]){
    if(!sizes[k])continue;
    g.fillStyle=["#ef8276","#ffe2a1","#a2e9d6"][k];
    const a=Math.round(high*outer),b=Math.round(low*outer);
    g.fillRect(x,center-a,width,a+b);
    outer-=sizes[k]/sum;
   }
  }else{
   if(spectral){
    const index=clamp(Math.log2(Math.max(70,p[3])/70)/7,0,1)*511;
    hue=i===0?index:.23*hue+.77*index;
   }
   g.fillStyle=spectral?frequencyRamp[Math.round(hue)]:played?"#ffffff":"#dfdfdf";
   g.fillRect(x,center-high,width,high+low);
  }
  g.fillStyle=played?"#ffffff33":"#16161620";
  const core=Math.min(high,r);
  g.fillRect(x,center-core,width,core+Math.min(r,low));
  if(played){g.fillStyle="#ffffff25";g.fillRect(x,center-high,width,high+low)}
 }
 g.restore();
}
let wholeKey="",wholeData=null;
const previews=new WeakMap();
function wavePreview(){
 // audio.peaks stores normalized square roots for the original mix.
 if(d.bus!==-1||!d.peaks?.length)return null;
 if(!previews.has(d.peaks))previews.set(d.peaks,d.peaks.map(v=>{
  const a=30000*v*v;
  return [a,-a,0];
 }));
 return previews.get(d.peaks);
}
function overviewData(w){
 const key=waveKey(d.bus,0,d.duration,w);
 if(wholeKey!==key){
  wholeKey=key;wholeData=wavePreview();
  waveData(d.bus,0,d.duration,w).then(v=>{
   if(d&&key===wholeKey&&v?.length){
    wholeData=v;overview();stylePreview();
    if(!detail)timeline();
    cursor(pos);
   }
  }).catch(error);
 }
 return wholeData;
}
function stylePreview(){
 const el=$("#stylePreview");
 if(!el||!el.closest("dialog").open)return;
 const box=scene(el);
 if(box&&wholeData)drawSpectrum(box.g,box.w,0,box.h,wholeData);
}
function busControl(){
 const input=$("#bus");
 input.parentElement.hidden=!d.stems;
 if(!d.stems)return;
 input.innerHTML=namesOfBuses().map((name,i)=>`<option value="${i-1}">${name}</option>`).join("");
 input.value=d.bus;
 hint(input,t("Nguồn phân tích","Analysis source"));
}
let pickingBus=false;
async function selectBus(index){
 if(!d||busy||pickingBus)return;
 if(index===d.bus){showTab("roll");return}
 pickingBus=true;
 $("#bus").value=d.bus;
 $("#bus").disabled=true;
 try{
  const view=await api("bus",{index,revision:d.revision});
  if(view)receive(view);
  else await poll();
 }finally{pickingBus=false;$("#bus").disabled=busy}
}
$("#bus").onchange=()=>selectBus(+val("bus")).catch(error);
let stemTimer;
// Move cached envelopes with the ruler immediately during a gesture. The
// bridge only receives a full-resolution request once the viewport settles.
function projectStem(c){
 const p=c.preview;
 if(!p||p.style!==waveStyle||p.version!==d.stemVersion)return;
 const layer=scene(c);if(!layer)return;
 const {g,w,h}=layer;
 gridLines(g,w,0,h);
 g.drawImage(p.image,(p.a-left)*w/span,0,p.length*w/span,h);
}
function drawStems(force=false){
 clearTimeout(stemTimer);
 if(!d?.stems||tab!=="mixer")return;
 for(const c of $$(".stemWave canvas")){
  if(c.preview&&(force||c.dataset.key!==waveKey(+c.dataset.bus,left,left+span,c.clientWidth))){
   projectStem(c);
   c.dataset.key="";
  }
 }
 stemTimer=setTimeout(()=>{
  const clipStart=left,clipEnd=left+span;
  for(const c of $$(".stemWave canvas")){
   const w=c.clientWidth,bus=+c.dataset.bus;
   if(!w)continue;
   const key=waveKey(bus,clipStart,clipEnd,w);
   if(!force&&c.dataset.key===key&&c.clientHeight===c.waveHeight)continue;
   c.waveKey=key;c.waveHeight=c.clientHeight;
   waveData(bus,clipStart,clipEnd,w).then(values=>{
    if(!d||!values.length||!c.isConnected||c.waveKey!==key||key!==waveKey(bus,left,left+span,c.clientWidth))return;
    const layer=scene(c);if(!layer)return;
    const image=c.preview?.image||document.createElement("canvas");
    image.width=c.width;image.height=c.height;
    drawSpectrum(image.getContext("2d"),layer.w,1,layer.h-1,values);
    c.preview={image,a:clipStart,length:clipEnd-clipStart,style:waveStyle,version:d.stemVersion};
    projectStem(c);
    c.dataset.rendered=waveStyle;
    c.dataset.key=key;
   }).catch(error);
  }
 },42);
}
function stemControls(){
 for(const c of $$(".stemWave canvas"))connectLane(c);
 drawStems();
}
