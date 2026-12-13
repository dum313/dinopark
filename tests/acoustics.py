"""Test both rendering modes, audio output, muting, sequencing and the listening game offline."""
from pathlib import Path
import json,sys
import platform
GPU=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
  for lite in [False,True]:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required',*(['--disable-webgl'] if lite else GPU)])
    t=b.new_page(viewport={'width':870,'height':395},offline=True,has_touch=True)
    err=[]
    t.on('pageerror',lambda e:err.append(str(e)))
    t.add_init_script("""window.sounded=[];window.onParkSound=(...a)=>sounded.push([performance.now(),...a]);
      const Orig=AudioContext;
      window.AudioContext=class extends Orig{
        constructor(o){
          super(o);window.meter=this.createAnalyser();meter.fftSize=4096;
          const original=AudioNode.prototype.connect;
          const dest=this.destination;
          AudioNode.prototype.connect=function(next,...args){
            if(next===dest&&this!==meter)original.call(this,meter);
            return original.call(this,next,...args);
          };
        }
      };
      window.peak=()=>{const x=new Float32Array(meter.fftSize);meter.getFloatTimeDomainData(x);return Math.max(...x.map(Math.abs))};""")
    t.goto((base/'ДиноПарк.html').as_uri())
    def ev(q):return t.evaluate(q)
    def ck(q):
      assert ev(q),[q,ev('[park.status(),active,mode,pending,sounded.slice(-2)]'),err]
    def wait(q,n=100):
      for _ in range(n):
        if ev(q):return
        t.wait_for_timeout(80)
      ck(q)
    def click(id):t.locator(id).dispatch_event('click')
    wait('pending==="call_rex" && peak()>.02')
    print('Starting call audible',lite,ev('peak()'),flush=True)
    for key in ['rex','tri','steg','brach','anky','para','spino','raptor','diplo','pachy']:
      ev('select("'+key+'",true)')
      click('#roar')
      ck('pending==="call_"+active && voice.paused')
      t.wait_for_timeout(395)
      wait('peak()>.01')
      if lite:ck('$("stage").classList.contains("lite") && $("fallback").src.startsWith("blob:")')
      print(key,'peak',ev('peak()'),flush=True)
      click('#stage');ck('pending==="call_"+active')
      click('#sound');t.wait_for_timeout(250)
      ck('muted && voice.paused && park.status().count===0 && peak()<.001')
      click('#sound');ck('pending==="call_"+active')
    ev('select("rex",true)')
    ev('window.sounded=[]')
    click('#walk')
    wait('sounded.filter(a=>a[1].startsWith("foot_")).length>=2')
    ck('voice.paused && !muted')
    print('Footfalls',ev('sounded'),flush=True)
    wait('voice.currentTime>0 && !voice.paused && pending==="rex_walk"')
    ev('dinoPause()');t.wait_for_timeout(250);ck('park.status().count===0 && voice.paused')
    ev('dinoResume()');wait('!voice.paused')
    click('#play');click('#byVoice');ck('mode==="quiz"&&kind==="hear"')
    wait('pending==="call_"+focusId && voice.paused')
    for answer in range(6):
      wait('!holding && mode==="quiz" && correct==='+str(answer))
      click('#question');ck('pending==="call_"+focusId && voice.paused')
      if answer==0:
        ev('document.querySelector(".answer:not([data-match="+focusId+"])").click()')
        ck('pending==="soundAgain"')
        wait('pending==="call_"+focusId')
      click('[data-match='+ev('focusId')+']')
      ck('holding&&pending===focusId+"_yes"')
    wait('mode==="win"')
    assert not err,err
    print('6 listening questions completed',lite,flush=True)
    b.close()
