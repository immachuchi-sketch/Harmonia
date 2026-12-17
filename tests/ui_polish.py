"""Windows composition and measured canvas label regressions on an isolated practice track."""
import time


def exercise(w,js,click,expect,snap,record):
    expect("document.documentElement.dataset.glass==='smoked' && tab==='roll'")
    expect("document.documentElement.dataset.desktop==='solid'")
    def bounds():
        time.sleep(.28)
        state=js("""(()=>{
          const box=k=>$(k).getBoundingClientRect();
          const items=['body','header','#chrome','footer','#arrange','#workspace','#roll','#inspector',
                       '.waveBar','.midiRow','.tabs','#legend','nav','.transport','#timing'];
          const overflow=items.filter(k=>{const e=$(k);return e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1});
          const collisions=[];
          for(const host of ['header','.waveBar','.waveBar .actions','.midiRow','.tabs','nav','footer','.harmony']){
            let prev;
            for(const e of $(host).children){
              if(e.matches('.droplet')||!e.offsetWidth)continue;
              const r=e.getBoundingClientRect();
              if(prev&&prev.right>r.left+1)collisions.push([host,e.id||e.className]);
              prev=r;
            }
          }
          return {width:innerWidth,lang,overflow,collisions,
            cta:box('#saveMidi').height,dock:box('footer').height,
            toolbar:$$('.waveBar .actions button,#gridSnap').map(e=>e.offsetHeight),
            side:$$('#library>button').map(el=>[el.offsetWidth,el.offsetHeight,el.offsetLeft]),
            low:getComputedStyle(document.body).backgroundColor,
            elevated:getComputedStyle($('#arrange')).backgroundColor};
        })()""")
        record(state)
        assert len({tuple(x) for x in state["side"]})==1
        assert all(26<=n<=28 for n in state["toolbar"])
        assert 56<=state["dock"]<=60
        assert js("$('#cursor').getBoundingClientRect().bottom<=$('#timeline').getBoundingClientRect().bottom-35")
        assert state["low"]=="rgb(9, 9, 11)" and state["elevated"]=="rgb(17, 17, 20)"
        return state["collisions"]+state["overflow"]

    fail=bounds()
    snap("studio")
    # Inspect the actual WebView2 canvas and swatches, including a hidden middle layer.
    swatches=js("""[...document.querySelectorAll('#legend button')].map(b=>getComputedStyle(b,'::before').backgroundColor)""")
    assert swatches==['rgb(255, 204, 118)','rgb(255, 101, 114)','rgb(83, 199, 255)'],swatches
    def palette():
        return js("""(()=>{
          const c=$('#notes'),pix=c.getContext("2d").getImageData(0,0,c.width,c.height).data;
          let gold=0,red=0,blue=0;
          for(let i=0;i<pix.length;i+=4){
            const r=pix[i],g=pix[i+1],b=pix[i+2];
            if(pix[i+3]<120)continue;
            if(r>190&&g>160&&b<150)gold++;
            if(r>190&&g<145&&b<155)red++;
            if(r<145&&g>145&&b>190)blue++;
          }
          return [gold,red,blue]
        })()""")
    original=palette()
    assert min(original)>0,original
    click('[data-layer="1"]')
    expect("!trackFlags[1]")
    filtered=palette()
    assert filtered[1]==0 and min(filtered[0],filtered[2])>0,filtered
    click('[data-layer="1"]')
    expect("trackFlags[1]")
    restored=palette()
    record(["Gold, red, blue pixels before, bass hidden, restored",original,filtered,restored])
    # WebView can switch canvas rasterizers after repeated readback. Compare
    # filled areas within a small tolerance for antialiased edges.
    assert all(abs(x-y)<=max(4,x*.025) for x,y in zip(original,restored)),(original,restored)
    assert js("noteLight.events.filter(e=>e.on).length===noteTotal")
    click("#play")
    expect("playing && noteLight && noteLight.held.size>0")
    expect("noteLight.g.getImageData(0,0,$('#activeNotes').width,$('#activeNotes').height).data.some(x=>x)")
    assert js("[...noteLight.held].every(bar=>bar.tone.lit!=='#ffffff'&&bar.tone.base!==bar.tone.lit)")
    snap("playing")
    click("#play")
    expect("!playing")
    click("[data-act=language]")
    expect("lang==='en'")
    js("""(()=>{
       const e=$('#gridSnap');e.value='quarter';e.dispatchEvent(new Event('change'));
       $('#songName').textContent='A very long arrangement title · Acoustic version · Take 12';
       const count=39;
       d.chords=Array.from({length:count},(_,i)=>({...d.chords[0],
         name:['Ebmadd9','Fm7','Bbm7b5','F#maj7','G','E♭madd9'][i%6],
         start:d.duration*i/count,end:d.duration*(i+1)/count}));
       ci=-1;highlight(0);timeline();
    })()""")
    def measure():
        out=js("""(()=>{
          const g=stripLayer.g,method=g.fillText,boxes=[];
          g.fillText=function(text,x,y,...extra){
            const half=this.measureText(text).width/2;
            boxes.push([String(text),x-half,x+half,extra.length]);
            return method.call(this,text,x,y,...extra)
          };
          try{drawChips()}finally{g.fillText=method}
          return {count:boxes.length,full:boxes.some(z=>z[0]==='Ebmadd9'),
            bad:boxes.filter((b,i)=>b[3]||b[1]<0||b[2]>waveW||i>0&&boxes[i-1][2]+4>b[1])};
        })()""")
        record(out)
        assert not out["bad"]
        return out
    assert measure()["count"]<39
    js("showTip({offsetX:5,offsetY:stripLayer.h-10})")
    expect("!$('#tip').hidden && $('#tip').textContent.includes('Ebmadd9')")
    snap("dense")
    js("hideTip();left=0;span=d.duration/4;redraw()")
    assert measure()["full"]
    snap("detail")
    for width,height in [(1130,720),(940,650)]:
        w.resize(width,height)
        expect(f"Math.abs(innerWidth-{width})<=1")
        fail.extend(bounds())
        snap("english-"+str(width))
        measure()
    click("[data-act=language]")
    expect("lang==='vi'")
    fail.extend(bounds())
    snap("vietnamese-min")
    assert not fail,fail
