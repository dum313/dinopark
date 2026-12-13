"""Run against the self-contained file with no network. Requires Chromium via Playwright."""
from pathlib import Path
import platform
GPU=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
from playwright.sync_api import sync_playwright
import itertools
base=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(args=[*GPU,'--autoplay-policy=no-user-gesture-required'])
 t=b.new_page(viewport={'width':852,'height':393},has_touch=True,offline=True)
 err=[];requests=[]
 t.on('pageerror',lambda m:err.append(str(m)))
 t.on('console',lambda m:err.append(m.text[:140]) if m.type=='error' else None)
 t.on('request',lambda r:requests.append(r.url[:90]) if r.url.startswith(('https:','http:')) else None)
 t.goto((base/'ДиноПарк.html').as_uri(),timeout=60000)
 def tap(q):t.locator(q).dispatch_event('click')
 def check(q):
  assert t.evaluate(q),q
 def wait(q):
  for _ in range(90):
   if t.evaluate(q):return
   t.wait_for_timeout(140)
  raise AssertionError(q)
 wait('view?.state()?.id==="rex" && voice.currentTime>0')
 check('voice.volume===1 && !voice.error')
 t.evaluate('view.pause(true)')
 for name in ['rex','tri','steg','brach','anky','para','spino','raptor','diplo','pachy']:
  tap('[data-id='+name+']')
  wait('view.state().id==="'+name+'" && $("stage").classList.contains("ready")')
  check('pending===active+"_intro"')
  tap('#walk');check('pending===active+"_walk"')
  t.evaluate('view.pause(true); for(let i=0;i<7;i++)view.draw(.2)')
  t.screenshot(path=str(base/('build/go-'+name+'.png')))
  tap('#fact');t.evaluate('view.pause(true);for(let i=0;i<7;i++)view.draw(.2)')
  t.screenshot(path=str(base/('build/fact-'+name+'.png')))
  tap('#food')
  check('mode==="meal" && pending===active+"_food"')
  right=t.evaluate('foodOf(active)')
  tap('[data-food='+('meat' if right=='leaf' else 'leaf')+']')
  check('document.querySelector("#treats .hint")!==null')
  tap('[data-food='+right+']')
  check('pending===active+"_yum"')
  wait('mode==="field"')
  print(name,'ok',flush=True)
 tap('#sound')
 check('muted && voice.paused')
 tap('#play')
 check('mode==="quiz"&&kind==="q"')
 for i in range(2):
  if i:tap('#again')
  for r in range(6):
   wait('!holding && mode==="quiz" && correct==='+str(r))
   name=t.evaluate('focusId')
   if r==0:
    t.evaluate('document.querySelector(".answer:not([data-match="+focusId+"])").click();document.querySelector(".answer:not([data-match="+focusId+"])").click()')
    check('document.querySelector(".answer.hint").dataset.match===focusId')
   tap('[data-match='+name+']')
   check('holding && correct==='+str(r+1))
  wait('mode==="win" && document.querySelectorAll("#stars .earned").length===6')
  t.wait_for_timeout(1600)
  t.screenshot(path=str(base/'build/award.png'))
  print('Quiz',t.evaluate('kind'),'complete',flush=True)
 tap('#home');check('mode==="field"')
 tap('#stage');tap('#name');wait('!voice.paused && !muted')
 t.evaluate('window.dinoPause()');check('voice.paused')
 t.evaluate('window.dinoResume()');wait('!voice.paused')
 tap('#food');check('dinoBack()===true && mode==="field"')
 check('dinoBack()===false')
 tap('#logo');check('mode==="about"')
 tap('#return');check('mode==="field"')
 print('External requests',requests,'errors',err,flush=True)
 assert not err and not requests
 b.close()
