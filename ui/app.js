"use strict";
const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
const paths={
 follow:"M12 3v18M2 12h7m-3-3 3 3-3 3m16-3h-7m3-3-3 3 3 3",
 plus:"M12 4v16M4 12h16",minus:"M4 12h16",close:"m6 6 12 12M6 18 18 6",history:"M3 5v5h5M3 10a9 9 0 1 1 1 7M12 7v5l3 2",
 cpu:"M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3",
 note:"M9 17V5l12-2v12M9 9l12-2M9 17a3.5 2.8 0 1 1-7 0 3.5 2.8 0 1 1 7 0M21 15a3.5 2.8 0 1 1-7 0 3.5 2.8 0 1 1 7 0",
 lock:"M6 10h12v10H6zM8 10V7a4 4 0 0 1 8 0v3M12 14v2",open:"M3 18V5h7l3 3h8v3M3 19h16l3-8H6z",
 export:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",fit:"M3 5v14m18-14v14M6 12h12M9 9l-3 3 3 3m6-6 3 3-3 3",
 grid:"M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z",roll:"M2 3v18M6 6h9M12 12h9M6 18h6",
 mix:"M5 4v7m0 4v5M12 4v2m0 4v10M19 4v10m0 4v2M3 11h4v4H3zM10 6h4v4h-4zM17 14h4v4h-4z",
 sliders:"M3 6h5m4 0h9M3 17h10m4 0h4M8 4h4v4H8zm5 11h4v4h-4z",undo:"M4 11h10a6 6 0 0 1 0 12M4 11l6-6m-6 6 6 6",
 pen:"M4 16 16 4q2-2 4 0t0 4L8 20l-5 1zM14 6l4 4",speaker:"M3 9h4l5-5v16l-5-5H3zM16 8q4 4 0 8M19 5q6 7 0 14",
 play:"M6 3l14 9-14 9V3z",pause:"M6 4h4v16H6zM15 4h4v16h-4z",prev:"M5 4v16m14-16L7 12l12 8z",next:"M19 4v16M5 4l12 8-12 8z",
 repeat:"M4 11V9q0-3 3-3h13l-3-3m3 3-3 3M20 13v2q0 3-3 3H4l3 3m-3-3 3-3",wave:"M3 10v5m5-9v12m5-15v18m5-14v10m4-7v4"
};
function icon(k,w=17){
 return `<svg width="${w}" height="${w}" viewBox="0 0 24 24" aria-hidden="true" fill="${['play','pause','prev','next'].includes(k)?'currentColor':'none'}" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[k]}"/></svg>`;
}

const names="C C# D Eb E F F# G Ab A Bb B".split(" ");
const note=n=>names[n%12]+(Math.floor(n/12)-1);
const esc=s=>String(s).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const clock=t=>Math.floor(t/60)+":"+String(Math.floor(t%60)).padStart(2,"0");
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
const options=(values,current)=>values.map(v=>`<option value="${esc(v)}" ${v==current?"selected":""}>${esc(v)}</option>`).join("");
Object.assign(paths,{
 search:"M21 21l-5.3-5.3M18 10.5A7.5 7.5 0 1 1 3 10.5a7.5 7.5 0 1 1 15 0Z",
 rail:"M3 4h18v16H3zM9 4v16",down:"m6 9 6 6 6-6",right:"m9 6 6 6-6 6",
 settings:"m10 3 .6-1h2.8L15 5l2.5.9 2.8-.2 1.5 2.7-1.7 2.2v2.8l1.7 2.2-1.5 2.7-2.8-.2-2.5.9-1.6 3h-2.8L9 19l-2.5-.9-2.8.2-1.5-2.7 1.7-2.2v-2.8L2.2 8.4l1.5-2.7 2.8.2L9 5zM15.25 12a3.25 3.25 0 1 1-6.5 0 3.25 3.25 0 1 1 6.5 0",
 globe:"M2 12h20M12 2a10 10 0 1 0 .001 20A10 10 0 0 0 12 2M12 2C6 7 6 17 12 22 18 17 18 7 12 2",
 layers:"m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5",
 filemusic:"M13 2H5v20h14V8zM13 2v6h6m-4 4h-3v5a2 2 0 1 1-2-2h2",
 mute:"M3 9h4l5-5v16l-5-5H3zM16 9l6 6m0-6-6 6",
 undo:"M4 10h10a6 6 0 0 1 0 12M4 10l5-5M4 10l5 5",check:"m4 12 5 5 11-11",
 rhythm:"M6 3h12v18H6zM6 12h12M12 3v18",progression:"M3 5h6v5H3zM15 14h6v5h-6zM9 7h3v9h3",
 tempo:"M9 4h6l5 16H4ZM11 15l7-11M7 14h9",
 grid:"M3 4h18v16H3zM3 12h18M9 4v16m6-16v16",roll:"M3 4v16M7 6h7M13 12h8M7 18h4",
 prev:"M5 5h1.5v14H5zM18.5 5 8 12l10.5 7z",next:"M17.5 5H19v14h-1.5zM5.5 5 16 12 5.5 19z"
});
const strings={
 import:["Mở tệp nhạc","Open audio"],library:["Thư viện","Library"],history:["Lịch sử phân tích","Analysis history"],
 hideRail:["Ẩn thư viện","Hide library"],showRail:["Hiện thư viện","Show library"],search:["Tìm bài hát","Find a track"],
 mode:["Chế độ phân tích","Analysis mode"],switch:["Phân tích ở chế độ này","Analyze in this mode"],settings:["Cài đặt","Settings"],
 language:["Chuyển sang tiếng Anh","Switch to Vietnamese"],noAudio:["Thả tệp nhạc vào đây","Drop an audio file here"],
 emptyDetails:["Phân tích hợp âm ngay trên máy của bạn.","Detect chords locally on your computer."],open:["Chọn tệp","Choose a file"],
 practice:["Mở bài luyện tập","Open practice track"],sample:["Bài luyện tập","Practice track"],
 meta:["Sửa giọng, tempo và số chỉ nhịp","Edit key, tempo and time signature"],export:["Xuất","Export"],
 roman:["Chuyển giữa tên hợp âm và bậc La Mã","Toggle chord names and Roman numerals"],zoomout:["Thu nhỏ","Zoom out"],zoomin:["Phóng to","Zoom in"],
 fit:["Xem toàn bài","Fit full song"],timeline:["Dòng thời gian. Dùng phím mũi tên để tua.","Timeline. Use arrow keys to seek."],
 guide:["Nhấp để tua, kéo để lặp, nhấp đúp để sửa","Click to seek, drag to loop, double-click to edit"],
 loopOff:["Tắt lặp","Clear loop"],bars:["Hợp âm","Chords"],roll:["Piano roll","Piano roll"],stems:["Stem","Stems"],
 undo:["Hoàn tác (Ctrl+Z)","Undo (Ctrl+Z)"],tools:["Chỉnh sửa và căn nhịp","Edit and quantize"],rollSeek:["Tua trên piano roll","Seek in piano roll"],
 chord:["Hợp âm hiện tại","Current chord"],edit:["Sửa","Edit"],editHint:["Sửa hợp âm (E)","Edit chord (E)"],
 preview:["Nghe hợp âm","Preview chord"],alternates:["Thay thế","Try instead"],prev:["Hợp âm trước (←)","Previous chord (←)"],
 play:["Phát (Space)","Play (Space)"],stop:["Tạm dừng (Space)","Pause (Space)"],next:["Hợp âm sau (→)","Next chord (→)"],
 loop:["Lặp đoạn A–B (L)","Loop region A–B (L)"],seek:["Vị trí phát","Playback position"],speed:["Tốc độ","Speed"],
 pitch:["Cao độ","Pitch"],shift:["Dịch tông","Transpose"],speedHint:["Tốc độ phát, giữ nguyên cao độ","Playback speed without pitch change"],
 pitchHint:["Cao độ khi nghe, theo bán âm","Listening pitch in semitones"],shiftHint:["Dịch tông hiển thị và bản xuất","Transpose displayed and exported notes"],
 mute:["Tắt hoặc mở âm","Toggle mute"],vol:["Âm lượng","Volume"],pause:["Tạm dừng","Pause"],resume:["Tiếp tục","Resume"],cancel:["Hủy","Cancel"],
 drop:["Thả để phân tích","Drop to analyze"],close:["Đóng","Close"],key:["Giọng","Key"],meter:["Số chỉ nhịp","Meter"],confidence:["Độ tin cậy","Confidence"],
 progression:["Vòng chính","Progression"],opening:["Mở đầu","Opening"],edited:["Đã sửa","Edited"],melody:["Giai điệu","Melody"],
 none:["Chưa có bài hát","Your library is empty"],missing:["Không tìm thấy bài hát","No tracks found"],remove:["Gỡ khỏi thư viện","Remove from library"],
 bar:["Ô nhịp","Bar"],repeat:["Độ lặp","Repetition"],section:["Đoạn nhạc","Song section"],local:["Trên máy","On device"],
 fast:["Nhanh","Fast"],balanced:["Cân bằng","Balanced"],high:["Độ chính xác cao","High Accuracy"],
 emptyChord:["Không có hợp âm","No chord"],frets:["Không có thế bấm","No fingering available"],hold:["Đang chuẩn bị","Preparing"],
 played:["Đã phát","Played"],low:["Độ tin cậy thấp","Low confidence"]
};
let lang="vi",d=null,songs=[],version=-1,pos=0,playing=false,rate=1,ci=-1,roman=false,inst="Piano",tab="bars";
let left=0,span=0,ab=null,drag=null,busy=false,muted=[],solo=[],lastvol=74,submit=null;
let manualScroll=0,lastBar=-1,toastId,rail=true;
const t=(vi,en)=>lang==="vi"?vi:en;
const tr=k=>t(...strings[k]);
const cs=i=>d.chords[i], label=c=>roman?c.roman:c.name;
const css=(el,key,active)=>el.classList.toggle(key,!!active);
const pct=x=>x==null?tr("edited"):Math.round(x*100)+"%";
const precise=t=>clock(t)+"."+String(Math.floor(t*100+1e-6)%100).padStart(2,"0");
const val=id=>$("#"+id).value;
const modes=["Fast","Balanced","High Accuracy"];
const modeName=m=>modes.includes(m)?tr(["fast","balanced","high"][modes.indexOf(m)]):m;
const roles={"Chưa xác định":"Unknown","Chủ âm":"Tonic","Tiền át":"Predominant","Thay thế chủ âm":"Tonic substitute","Hạ át":"Subdominant","Át":"Dominant","Dẫn âm":"Leading tone","Hạ dẫn âm":"Subtonic","Ngoài giọng":"Chromatic","Át phụ":"Secondary dominant","Đoạn chính":"Main section"};
const localized=x=>lang==="en"?(roles[x]||x):x;
const translations={
 "Tệp hỏng hoặc không giải mã được âm thanh.":"The file is damaged or the audio cannot be decoded.",
 "Phách 1":"Beat 1",
 "Chuẩn bị":"Preparing","Kiểm tra tệp":"Checking audio","Đọc âm thanh":"Decoding audio","Ước lượng giọng và nhịp":"Finding key and meter","Cấu trúc và đường giai điệu":"Mapping sections and melody","Tạo dạng sóng":"Building waveform",
 "Tách phổ hòa âm và bass":"Isolating harmony and bass","Giải mã chuỗi hợp âm":"Identifying chord changes","Tách stem":"Separating stems","Ghép các kênh":"Combining tracks","Lưu thư viện":"Saving to library","Ghép bass và nhạc cụ":"Mixing bass and instruments","Lưu bản chỉnh sửa":"Saving changes",
 "Đã mở từ bộ nhớ đệm":"Restored saved analysis","Đã hủy tác vụ":"Task canceled","Không thể xử lý.":"Could not process audio.",
 "Kiểm tra lại giọng, tempo, nhịp và mốc đầu ô.":"Check the key, tempo, meter and first downbeat.",
 "Tên đoạn không hợp lệ.":"Invalid section name.","Giọng không hợp lệ.":"Invalid key.",
 "Đặt con trỏ bên trong hợp âm, cách hai đầu ít nhất 50 ms.":"Place the cursor at least 50 ms inside both chord boundaries.",
 "Dùng tối đa 14 nốt MIDI từ 12 đến 115.":"Use up to 14 MIDI notes from 12 to 115.","Mốc chuyển phải nằm giữa hai hợp âm.":"Move the boundary between the two chords.",
 "Thao tác không hợp lệ.":"Invalid action.","Chọn tệp MP3, WAV, FLAC, M4A, OGG, MP4, MKV hoặc WebM.":"Choose an MP3, WAV, FLAC, M4A, OGG, MP4, MKV or WebM file.",
 "Không tìm thấy tệp gốc. Hãy mở lại tệp ở vị trí mới.":"Original file missing. Open it again from its new location.",
 "Bài hát không còn trong thư viện.":"This song is no longer in the library.",
 "Không đọc được bản phân tích gốc.":"Could not read the original analysis.",
 "Chọn một ô nhịp sau phách 1.":"Choose a bar after beat 1.",
 "Nhịp không hợp lệ.":"Invalid meter.",
 "Mốc phách 1 nằm ngoài bài.":"Beat 1 is outside the track.",
 "Mốc tempo phải nằm trên phách riêng.":"Place each tempo marker on a separate beat.",
 "Chọn một phách trống sau phách 1.":"Choose an unused beat after beat 1.",
 "Cần thêm dung lượng cho âm thanh tạm.":"Free some disk space for temporary audio.",
 "Mỗi tệp tối đa 60 phút. Hãy chia tệp dài thành các phần.":"Split the audio into files of up to 60 minutes.","Cần ít nhất 0,45 giây âm thanh.":"Use at least 0.45 seconds of audio.",
 "Chọn ít nhất một track có dữ liệu. Chord Sheet cần track hợp âm.":"Select a track with data. Chord Sheet requires chords.",
 "Kiểm tra codec và DRM.":"Check codec and DRM support.","M4A cần giải mã được sang PCM 16 hoặc 32 bit.":"M4A must decode to 16-bit or 32-bit PCM.","Không thể giải mã M4A.":"Unable to decode M4A.",
 "Vùng lặp cần dài hơn 80 ms.":"Loop must be longer than 80 ms.","Đợi tác vụ hiện tại kết thúc hoặc nhấn Hủy.":"Wait for the current task or choose Cancel.",
 "Chọn bài nhạc trước.":"Choose a track first.","Hãy đợi phân tích xong.":"Wait for analysis to finish.","Không còn bước hoàn tác.":"No more changes to undo.",
 "Tên đã tồn tại. Chọn tên khác.":"That file already exists. Pick another name.","Không ghi được vào thư mục này. Hãy chọn Downloads.":"Unable to write here. Try Downloads.",
 "Đang xử lý bài hát.":"Processing audio.","Không đủ dung lượng tạm cho 4 stem.":"Not enough storage for four stems.",
 "Tên hợp âm chưa hợp lệ. Ví dụ Cmaj7, Dm9, G/B hoặc N.":"Enter a chord such as Cmaj7, Dm9, G/B or N.",
 "Không đọc được đường dẫn kéo thả. Dùng nút Mở tệp.":"Cannot read the dropped file. Use Open audio.",
 "Không phát hiện NVIDIA":"No NVIDIA device detected","AI lỗi, đã chuyển sang CPU":"AI unavailable, using CPU",
 "Không thể thực hiện thao tác.":"Action failed.","Cần chạy install.ps1 -Demucs để cài Hybrid Demucs.":"Run install.ps1 -Demucs to install Hybrid Demucs.",
 "Không hỗ trợ yêu cầu này.":"Unsupported command.","Định dạng chưa hỗ trợ.":"Unsupported format.","Chế độ phân tích không hợp lệ.":"Invalid mode."
};
function message(s){
 if(lang==="vi"||!s)return s;
 if(translations[s])return translations[s];
 for(const [v,e] of Object.entries(translations))if(s.includes(v))s=s.replace(v,e);
 return s;
}
function hint(el,text){el.title=text;el.setAttribute("aria-label",text)}
function pressed(el,x){css(el,"active",x);el.setAttribute("aria-pressed",String(!!x))}
function translate(){
 $("#producePop").hidePopover();
 renderTools();
 document.documentElement.lang=lang;
 frameState(document.documentElement.classList.contains('maximized'),document.documentElement.dataset.desktop||'solid');
 $$("[data-t]").forEach(el=>{
  const k=el.dataset.t;
  if(el.dataset.icon)el.innerHTML=icon(el.dataset.icon)+tr(k);else el.textContent=tr(k);
 });
 $$("[data-hint]").forEach(el=>hint(el,tr(el.dataset.hint)));
 $("#search").placeholder=tr("search");
 $("#lang").innerHTML=icon("globe",15)+lang.toUpperCase();
 const mode=val("mode")||"Balanced";
 $("#mode").innerHTML=modes.map(m=>`<option value="${m}" ${m===mode?"selected":""}>${modeName(m)}</option>`).join("");
 sourceOptions();
 $("#speed").value=String(rate);
 syncPlay();
}
let statusTimer;
function clearFeedback(){
 clearTimeout(toastId);clearTimeout(statusTimer);
 for(const el of [$("#trackStatus"),$("#toast")]){el.hidden=true;el.textContent=""}
}
function trackStatus(text){
 if(/^(Đã lưu |Saved )/.test(text)&&window.lgSaved)return window.lgSaved(text);
 clearFeedback();
 const el=$("#trackStatus");
 el.hidden=false;el.textContent=text;el.title=text;
 statusTimer=setTimeout(()=>{el.hidden=true;el.textContent=""},3600);
}
function toast(s){
 const el=$("#toast");el.hidden=false;el.textContent=message(s);
 clearTimeout(toastId);toastId=setTimeout(()=>el.hidden=true,3600);
}
function error(e){
 const msg=message(e?.message||String(e));
 if($("dialog").open){
  $("#formError")?.remove();$("#fields").insertAdjacentHTML("beforeend",`<p role="alert" id="formError">${esc(msg)}</p>`);
  $("#formError").scrollIntoView({block:"nearest"});
 }else toast(msg);
}
async function api(cmd,arg=null){
 const r=await window.pywebview.api.call(cmd,arg);
 if(!r.ok)throw Error(r.error);
 return r.value;
}
window.addEventListener("unhandledrejection",e=>error(e.reason));
window.addEventListener("error",e=>{if(window.pywebview?.api)api("log",e.message+" "+e.lineno);error(e.message)});
const prefs=x=>api("preferences",x);
const slim=matchMedia("(max-width:1100px)");
function setRail(show){
 css(document.body,"railOpen",show);
 if(slim.matches){
  $("#library").inert=!show;
  $("main").inert=show;$("footer").inert=show;
 }else{
  $("#library").inert=false;$("main").inert=false;$("footer").inert=false;
 }
}
function closeOverlay(){if(slim.matches)setRail(false)}
slim.onchange=()=>setRail(!slim.matches&&rail);
let visibleSongs=[],songRange="",lastQuery="";
function renderList(){
 const q=val("search").trim().toLocaleLowerCase();
 $("#count").textContent=songs.length;
 if(q!==lastQuery)$("#songs").scrollTop=0;
 lastQuery=q;visibleSongs=q?songs.filter(s=>s.title.toLocaleLowerCase().includes(q)):songs;
 songRange="";renderSongWindow();
}
function renderSongWindow(){
 const el=$("#songs"),count=visibleSongs.length,step=60;
 const height=el.clientHeight||520;
 const top=clamp(el.scrollTop,0,Math.max(0,count*step-height));
 const a=Math.max(0,Math.floor(top/step)-3),b=Math.min(count,Math.ceil((top+height)/step)+3);
 if(songRange===a+"/"+b)return;
 songRange=a+"/"+b;
 const active=el.contains(document.activeElement)?document.activeElement.dataset:null;
 const rows=visibleSongs.slice(a,b).map(s=>`
  <div class="song ${d?.id===s.id?"active":""}">
   <button data-open="${s.id}" title="${esc(s.title)}" ${d?.id===s.id?'aria-current="true"':""}>
    ${icon(d?.id===s.id?"wave":"note",18)}<span><b>${esc(s.title)}</b>
    <small>${s.practice?tr("sample"):esc(s.summary)}</small></span><time>${clock(s.duration)}</time>
   </button><button class="remove icon" data-del="${s.id}" aria-label="${tr("remove")} ${esc(s.title)}" title="${tr("remove")}">${icon("close",14)}</button>
  </div>`).join("");
 el.innerHTML=count?`<div style="height:${a*step}px"></div>${rows}<div style="height:${(count-b)*step}px"></div>`:`<p class="noSongs">${lastQuery?tr("missing"):tr("none")}</p>`;
 if(active)for(const key of ["open","del"])if(active[key])el.querySelector(`[data-${key}="${CSS.escape(active[key])}"]`)?.focus({preventScroll:true});
 if(busy)for(const button of el.querySelectorAll("button"))button.disabled=true;
}
$("#songs").addEventListener("scroll",renderSongWindow,{passive:true});
new ResizeObserver(renderSongWindow).observe($("#songs"));
function fillTrack(){
 if(!d)return;
 const song=songs.find(s=>s.id===d.id);
 $("#songName").textContent=d.title;$("#songName").title=d.title;
 $("#engine").textContent=[d.stems?namesOfBuses()[d.bus+1]:"",d.voice?tr("micTrack"):song?.practice?tr("sample"):song?.format,d.voice?tr("hum"):modeName(d.mode),message(d.voice?d.midi.hum?.engine||d.engine:d.engine)].filter(Boolean).join("  ·  ");
 $("#metadata").innerHTML=[[tr("key"),d.key+" "+d.scale,d.keyConfidence],["BPM",d.bpm.toFixed(3)+" BPM",d.beatConfidence],[tr("meter"),d.meter,d.meterConfidence]]
 .map(([k,x,c])=>`<span title="${k} · ${pct(c)}">${x}</span>`).join("")+icon("pen",15);
 $("#duration").textContent=clock(d.duration);
 $("#switch").hidden=val("mode")===d.mode;$("#shift").value=d.shift;$("#undo").disabled=!d.canUndo;
 for(const el of [$("#timeline"),$("#notes")])el.setAttribute("aria-valuemax",d.duration);
 renderTools();syncProducer();renderCalibration();busControl();buildGrid();mixer();setupRoll();showTab(tab);
 lastBar=ci=-1;highlight(pos);redraw();
}
function receive(v){
 if(v.version<version)return;
 const fresh=d?.revision!==v.data?.revision;
 const switched=!fresh&&d&&v.data&&d.bus!==v.data.bus;
 if(fresh){clearFeedback();expandRoll(false)}
 const stemChanged=!fresh&&d&&v.data&&d.stemVersion!==v.data.stemVersion;
 const resplit=stemChanged&&!v.data.cleaned.length;
 const locked=lockedLoop(v.data,fresh);
 d=v.data;version=v.version;songs=v.songs;
 if(fresh||resplit){levels=[];muted=[];solo=[];exportQueue=null}
 $("#empty").hidden=!!d;$("#studio").hidden=$("footer").hidden=!d;
 $("#switch").hidden=true;css(document.body,"loaded",!!d);
 renderList();
 if(!d){playing=false;$("#songName").textContent=$("#engine").textContent="";return}
 if(resplit&&tab==="uvr6"&&d.stems.startsWith("UVR6 · "))tab="mixer";
 if(switched){
  clearFeedback();manualScroll=0;ci=lastBar=-1;
  if(!(tab==="mixer"&&(d.cleaned.length||resplit)&&d.bus===-1)&&!(stemChanged&&tab==="uvr"))tab="roll";trackFlags=[true,true,true];loadingSource="";
  midiSource=d.midi.drums?"drums":d.midi.poly?"poly":d.voice?"hum":"arrangement";
  if(!stemChanged){solo=d.stemKeys.map((_,i)=>i===d.bus);muted=[]}
  $("#bars").scrollTop=$("#inspector").scrollTop=0;
 }
 if(fresh){
  layers.clear();
  pos=left=0;rate=1;playing=false;ab=null;ci=-1;muted=[];solo=[];lastBar=-1;manualScroll=0;
  span=Math.min(36,d.duration);$("#pitch").value=0;$("#speed").value=1;$("#mode").value=d.mode;
  $("#bars").scrollTop=0;$("#inspector").scrollTop=0;tab="roll";
  midiSource=d.voice?"hum":d.midi.poly?"poly":"arrangement";trackFlags=[true,true,true];loadingSource="";
  $("#help").hidden=false;$("#loopInfo").hidden=true;pressed($("#loop"),false);
  if(!d.voice)prefs({last:d.id,first:false});syncPlay();closeOverlay();
 }
 fillTrack();window.refreshGlass?.();
 if(locked)loop(locked).catch(error);
 if(switched&&!stemChanged&&levels.length)control({gains:mixState()}).catch(error);
}
function syncPlay(){
 const el=$("#play");
 if(el.dataset.state!==String(playing)){
  el.dataset.state=String(playing);el.innerHTML=icon(playing?"pause":"play",20);
 }
 hint(el,tr(playing?"stop":"play"));
}


