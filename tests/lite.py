from playwright.sync_api import sync_playwright
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 b=p.chromium.launch(args=['--disable-webgl','--autoplay-policy=no-user-gesture-required'])
 t=b.new_page(viewport={'width':910,'height':420},has_touch=True,offline=True)
 errors=[];t.on('pageerror',lambda m: errors.append(str(m)))
 t.goto((root/'ДиноПарк.html').as_uri())
 t.wait_for_timeout(600)
 assert t.evaluate('!view && lite && (voice.currentTime>0 || pending==="call_rex")')
 t.screenshot(path=str(root/'build/noGL.png'))
 for key in ['rex','tri','brach','steg','anky','para','spino','raptor','diplo','pachy']:
  t.tap('button[data-id='+key+']')
  t.tap('#walk')
  assert t.evaluate('pending===active+"_walk" && $("fallback").src.startsWith("blob:")')
  t.evaluate('document.getElementById("fallback").decode()')
  t.wait_for_timeout(160)
  t.screenshot(path=str(root/('build/lite-'+key+'.png')))
  t.tap('#fact')
  assert t.evaluate('$("stage").classList.contains("lookcard")')
  t.tap('#food')
  t.tap('[data-food='+t.evaluate('foodOf(active)')+']')
  t.wait_for_timeout(800)
  assert t.evaluate('pending===active+"_yum"&&mode==="field"')
 print('10 fallback animals checked',errors)
 assert not errors
 b.close()
