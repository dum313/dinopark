"""Touch regression checks against the actual, offline packaged HTML."""
from pathlib import Path
import platform
GPU=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
from playwright.sync_api import sync_playwright
import sys, json
base=Path(__file__).resolve().parents[1]
out=base/'build'/'gesture';out.mkdir(exist_ok=True,parents=True)
old='--baseline' in sys.argv
file=(out/'1.1' if old else base)/'ДиноПарк.html'
with sync_playwright() as pw:
 b=pw.chromium.launch(args=[*GPU,'--autoplay-policy=no-user-gesture-required'])
 t=b.new_page(viewport={'width':860,'height':400},has_touch=True,offline=True)
 errors=[]
 t.on('pageerror',lambda e:errors.append(str(e)))
 t.goto(file.as_uri(),timeout=60000)
 t.locator('#stage.ready').wait_for(timeout=30000)
 ev=t.evaluate
 ev('''()=>{stopTalking();stopAnimal();muted=true;view.pause(true);view.pose("idle");view.draw(0)}''')
 cdp=t.context.new_cdp_session(t)
 def touch(phase,*points):
  cdp.send('Input.dispatchTouchEvent',{'type':'touch'+phase,'touchPoints':[dict(x=x,y=y,id=i+1) for i,(x,y) in enumerate(points)]})
 def pos():
  return ev('''()=>{view.draw(0);const r=$('stage').getBoundingClientRect();return view.mouth()[0]*r.width+r.x}''')
 def swipe(x,y,dx):
  touch('Start',(x,y))
  touch('Move',(x+dx*.5,y))
  touch('Move',(x+dx,y))
  touch('End')
 def load(id):
  t.evaluate('''async id=>{view.pause(true);await select(id,true);view.pause(true);view.pose('idle');view.draw(0)}''',id)
 def directions(id):
  load(id)
  start=pos()
  swipe(392,181,29);right=pos()
  swipe(421,181,-29);end=pos()
  vals=[round(x,2) for x in [start,right,end]]
  print(id,'mouth X before / after right / after left',*vals,flush=True)
  if not old:
   assert right-start>1 and abs(end-start)<.15,(id,vals)
   assert ev('pending!=="call_"+active || !document.getElementById("stage").classList.contains("calling")')
  return vals
 coords={k:directions(k) for k in ['rex','tri','steg','brach','anky','para','spino','raptor','diplo','pachy']}
 (out/('before.json' if old else 'after.json')).write_text(json.dumps(coords,indent=2))
 if old:b.close();sys.exit()
 # Isolate camera motion from the moving head, then turn and hold past both old reset timers.
 load('rex')
 ev("""()=>{
    window.onLightMode();pose('walk');light(true,'idle');clearTimeout(liteTimer);
    window.footfallEvents=0;window.onDinoStep=()=>footfallEvents++;
 }""")
 assert ev('$("stage").classList.contains("lite")')
 swipe(388,174,-121)
 ev('view.pause(true);view.draw(0)')
 assert ev('!$("stage").classList.contains("lite")')
 start=ev('view.angle()')
 for _ in range(65):ev('view.draw(.1)')
 assert ev('footfallEvents===0'), 'Finished walk replayed on first rotation'
 assert abs(start-ev('view.angle()'))<1.e-7
 t.wait_for_timeout(5500)
 assert ev('!$("stage").classList.contains("lite")')
 assert abs(start-ev('view.angle()'))<1.e-7
 ev('view.pause(false)')
 t.set_viewport_size({'width':400,'height':860})
 t.wait_for_timeout(260)
 assert abs(start-ev('view.angle()'))<1.e-7
 ev('dinoPause();dinoResume()')
 t.wait_for_timeout(100)
 assert abs(start-ev('view.angle()'))<1.e-7
 t.set_viewport_size({'width':860,'height':400});t.wait_for_timeout(250)
 for action in ['roar','walk','fact']:
  ev('document.getElementById("'+action+'").click()')
  ev('view.draw(.35)')
  assert abs(start-ev('view.angle()'))<1.e-7
 ev('view.pose("idle");setFocus("");view.draw(0);')
 # A second finger must neither steal the rotation nor trigger a tap.
 touch('Start',(390,182));touch('Move',(364,182));first=ev('view.angle()')
 touch('Start',(364,182),(510,184));touch('Move',(364,182),(602,184))
 assert abs(first-ev('view.angle()'))<1.e-7
 touch('Cancel')
 assert abs(first-ev('view.angle()'))<1.e-7
 ev('document.querySelector("[data-id=rex]").click()')
 assert ev('view.angle()===null')
 # Pointer drag isn't a tap and must not make a sound. An ordinary tap still calls the animal.
 ev('muted=false;stopTalking();stopAnimal();window.triggered=[];window.onParkSound=(key)=>triggered.push(key)')
 swipe(392,181,35);t.wait_for_timeout(100)
 assert 'call_rex' not in ev('triggered')
 t.touchscreen.tap(396,178)
 assert 'call_rex' in ev('triggered')
 assert not errors,errors
 print('OK: holds across time, lite fallback, resize, pause, actions, multitouch, reset & tap.',flush=True)
 b.close()
