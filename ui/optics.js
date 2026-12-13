"use strict";
// The OS composites the live desktop under WebView2. The SVG lens samples
// rendered app content only, keeping the desktop outside the web sandbox.
const opticalMedia=matchMedia("(prefers-reduced-transparency:reduce), (forced-colors:active)");
const quietMotion=matchMedia("(prefers-reduced-motion:reduce)");
(()=>{
 const ns="http://www.w3.org/2000/svg";
 function svg(name,attrs={}){
  const node=document.createElementNS(ns,name);
  for(const [attr,value] of Object.entries(attrs))node.setAttribute(attr,value);
  return node;
 }
 const bank=svg("svg",{width:0,height:0,"aria-hidden":true});
 bank.style.cssText="position:absolute;pointer-events:none";
 const defs=svg("defs");bank.append(defs);document.body.append(bank);
 const pool=new Map(),sheets=new Map();
 let serial=0;
 function normalMap(w,h,r,b,scale,zoom){
  // Signed distance to a rounded rectangle. Its gradient is the local
  // surface normal. The centre is neutral unless the thumb magnifies it.
  const canvas=document.createElement("canvas");
  const density=Math.min(1,Math.sqrt(118000/(w*h)));
  const W=canvas.width=Math.max(2,Math.round(w*density));
  const H=canvas.height=Math.max(2,Math.round(h*density));
  const ctx=canvas.getContext("2d"),pixels=ctx.createImageData(W,H),data=pixels.data;
  const ex=w*.5-r,ey=h*.5-r,k=1-1/zoom;
  for(let j=0,i=0;j<H;j++){
   const y=(j+.5)*h/H-h*.5,dy=Math.abs(y)-ey;
   for(let n=0;n<W;n++,i+=4){
    const x=(n+.5)*w/W-w*.5,dx=Math.abs(x)-ex;
    const u=Math.max(0,dx),v=Math.max(0,dy),len=Math.sqrt(u*u+v*v);
    const depth=r-len-Math.min(Math.max(dx,dy),0);
    const t=Math.max(0,Math.min(1,1-depth/b));
    // A convex edge pulls the image inward. Red and green encode x and y.
    const curve=.435*t*t*(1.4-.4*t);
    const nx=len?u/len:dx>dy?1:0,ny=len?v/len:dy>=dx?1:0;
    data[i]=127.5-255*(Math.sign(x)*nx*curve+k*x/scale);
    data[i+1]=127.5-255*(Math.sign(y)*ny*curve+k*y/scale);
    data[i+2]=128;data[i+3]=255;
   }
  }
  ctx.putImageData(pixels,0,0);
  return canvas.toDataURL();
 }
 function acquire(w,h,opts){
  const radius=Math.max(1,Math.min(opts.radius??h/2,w/2,h/2));
  const bevel=Math.max(1,Math.min(opts.bevel??9,radius));
  const scale=opts.scale??12,zoom=opts.zoom??1;
  const key=[w,h,radius,bevel,scale,zoom].join("/");
  let item=pool.get(key);
  if(!item){
   const id="optical-"+(++serial);
   const area={x:0,y:0,width:w,height:h};
   const filter=svg("filter",{...area,id,filterUnits:"userSpaceOnUse",primitiveUnits:"userSpaceOnUse","color-interpolation-filters":"sRGB"});
   const img=svg("feImage",{...area,preserveAspectRatio:"none",result:"normals"});
   img.setAttributeNS("http://www.w3.org/1999/xlink","xlink:href",normalMap(w,h,radius,bevel,scale,zoom));
   filter.append(img,svg("feDisplacementMap",{in:"SourceGraphic",in2:"normals",scale,xChannelSelector:"R",yChannelSelector:"G"}));
   defs.append(filter);
   item={filter,id,refs:0};pool.set(key,item);
  }
  item.refs++;
  if(pool.size>32)for(const [name,entry] of pool){
   if(entry.refs===0){entry.filter.remove();pool.delete(name)}
   if(pool.size<=26)break;
  }
  return item;
 }
 function update(el){
  const entry=sheets.get(el);if(!entry)return;
  const w=el.offsetWidth,h=el.offsetHeight;
  if(!w||!h||opticalMedia.matches||document.documentElement.dataset.desktop==="solid"){
   el.style.removeProperty("backdrop-filter");
   if(entry.map)entry.map.refs--;
   entry.map=null;return;
  }
  if(entry.map&&w===entry.w&&h===entry.h)return;
  const next=acquire(w,h,entry.opts);
  if(entry.map)entry.map.refs--;
  entry.map=next;entry.w=w;entry.h=h;
  el.style.backdropFilter=`url("#${next.id}")`;
 }
 const observer=new ResizeObserver(entries=>{
  for(const {target} of entries){
   const rec=sheets.get(target);if(!rec)continue;
   clearTimeout(rec.timer);
   if(rec.map)rec.timer=setTimeout(()=>update(target),72);
   else update(target);
  }
 });
 function reset(el){
  const entry=sheets.get(el);if(!entry)return;
  if(entry.map)entry.map.refs--;
  observer.unobserve(el);clearTimeout(entry.timer);sheets.delete(el);
  el.style.removeProperty("backdrop-filter");
 }
 window.liquidLens=(el,opts={})=>{
  if(!el||!CSS.supports("backdrop-filter","url(#lens)"))return ()=>{};
  reset(el);
  sheets.set(el,{opts});
  observer.observe(el);
  update(el);
  return ()=>reset(el);
 };
 function refresh(){for(const [el] of sheets)if(el.isConnected)update(el);else reset(el)}
 opticalMedia.addEventListener("change",refresh);
 new MutationObserver(refresh).observe(document.documentElement,{attributes:true,attributeFilter:["data-desktop"]});
})();
function installDrop(track){
 const drop=document.createElement("span");drop.className="droplet";drop.setAttribute("aria-hidden","true");
 track.append(drop);
 window.liquidLens(drop,{scale:10,bevel:7,zoom:1.025});
 let x=0,width=0,slide,request=0,previousButton;
 function place(){
  request=0;
  const btn=track.querySelector("button.active");if(!btn||!btn.offsetWidth)return;
  const next=btn.offsetLeft,w=btn.offsetWidth;
  const switched=previousButton&&previousButton!==btn;
  previousButton=btn;
  if(next===x&&w===width)return;
  const a=drop.getBoundingClientRect(),host=track.getBoundingClientRect();
  slide?.cancel();
  drop.style.left=next+"px";drop.style.width=w+"px";
  if(switched&&width&&a.width&&next!==x&&!quietMotion.matches){
   const start=a.left-host.left-next,sign=Math.sign(start);
   const amount=Math.min(1.2,1+Math.abs(start)/w*.16);
   const transform=(dx,sx,sy)=>`translate3d(${dx}px,0,0) scale(${sx},${sy})`;
   slide=drop.animate([
    {transform:transform(start,a.width/w,1)},
    {offset:.38,transform:transform(start*.43,amount,.93)},
    {offset:.76,transform:transform(-sign*1.8,.984,1.025)},
    {transform:"none"}
   ],{duration:320,easing:"cubic-bezier(.22,.86,.36,1)"});
  }
  x=next;width=w;
 }
 const queue=()=>{if(!request)request=requestAnimationFrame(place)};
 const size=new ResizeObserver(queue),active=new MutationObserver(queue);
 size.observe(track);
 for(const button of track.querySelectorAll("button")){
  size.observe(button);
  active.observe(button,{attributeFilter:["class"]});
 }
}
let glassAnchor;
function morphDialog(dialog){
 if(quietMotion.matches)return;
 const rect=dialog.getBoundingClientRect(),source=glassAnchor;
 const valid=source&&performance.now()-source.at<1400;
 const x=valid?source.x-rect.left-rect.width/2:0;
 const y=valid?source.y-rect.top-rect.height/2:8;
 dialog.animate([
  {transform:`translate(${x}px,${y}px) scale(${valid?.22:.92},${valid?.1:.92})`,borderRadius:"55px",opacity:0},
  {offset:.68,transform:"scale(1.012,1.012)",borderRadius:"25px",opacity:1},
  {transform:"none",borderRadius:"23px",opacity:1}
 ],{duration:valid?330:210,easing:"cubic-bezier(.22,1,.36,1)"});
}
function mountOptics(){
 for(const track of $$(".tabs,.seg"))installDrop(track);
 for(const panel of $$("#chrome,footer,header"))window.liquidLens(panel,{radius:panel.id==="chrome"?19:25,bevel:13,scale:14});
 for(const btn of $$("#play,#saveMidi,.openFile,aside .record"))window.liquidLens(btn,{bevel:9,scale:11});
 document.addEventListener("click",ev=>{
  const item=ev.target.closest("button,canvas,[data-at]");
  if(!item||item.closest("dialog"))return;
  const box=item.getBoundingClientRect();
  glassAnchor={x:ev.clientX||box.x+box.width/2,y:ev.clientY||box.y+box.height/2,at:performance.now()};
 },true);
 const large="aside,#chrome,header,#arrange,#workspace,#inspector,#voiceInspector,footer,dialog,.emptyBody,#dialPopover";
 const small="button:not(.key,.remove,.shade),.tabs,.seg,.volume,.scrub,.changes label,.sourceWrap,.selector,.search,.song";
 let current=[],tick=0,pointer;
 function reset(){
  current.forEach(el=>el.classList.remove("catchlight"));current=[];
 }
 function illuminate(){
  tick=0;
  if(!pointer||quietMotion.matches||opticalMedia.matches){reset();return}
  const {target,clientX,clientY}=pointer;
  const elements=[target.closest(large),target.closest(small)].filter(Boolean);
  const boxes=elements.map(el=>el.getBoundingClientRect());
  for(const el of current)if(!elements.includes(el))el.classList.remove("catchlight");
  elements.forEach((el,i)=>{
   el.style.setProperty("--mx",Math.round(clientX-boxes[i].left)+"px");
   el.style.setProperty("--my",Math.round(clientY-boxes[i].top)+"px");
   el.classList.add("catchlight");
  });
  current=elements;
 }
 document.addEventListener("pointermove",ev=>{
  if(quietMotion.matches||ev.buttons&&ev.target.closest('canvas,input'))return;
  pointer=ev;
  if(!tick)tick=requestAnimationFrame(illuminate);
 },{passive:true});
 for(const event of ["pointerleave","pointercancel"])document.addEventListener(event,()=>{pointer=null;reset()});
 window.addEventListener("blur",()=>{pointer=null;reset()});
}
