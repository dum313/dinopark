"""Complete the ten touch quests in the self-contained release with networking off."""
from pathlib import Path
import sys
import platform
GPU=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
lite='--lite' in sys.argv
en='--en' in sys.argv
out=root/'build'/'v2'/('island'+('-en' if en else '')+('-lite' if lite else ''))
out.mkdir(parents=True,exist_ok=True)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required',*(['--disable-webgl'] if lite else GPU)])
    t=b.new_page(viewport={'width':844,'height':390},has_touch=True,is_mobile=True,offline=True,locale='en-US' if en else 'ru-RU')
    ev=t.evaluate
    errors=[];network=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.on('request',lambda r:network.append(r.url[:80]) if r.url.startswith(('https:','http:')) else None)
    t.add_init_script("window.fxList=[];window.onParkSound=(k)=>fxList.push(k)")
    def until(q):
        for n in range(170):
            if ev(q):return
            t.wait_for_timeout(90)
        raise AssertionError([q,ev('[trip.screen,trip.phase,active,mode,pending]'),errors])
    def tap(q):
        obj=t.locator(q)
        obj.wait_for(state='visible',timeout=7000)
        r=obj.bounding_box()
        t.touchscreen.tap(round(r['x']+r['width']/2),round(r['y']+r['height']/2))
    def grab(k):t.screenshot(path=str(out/(k+'.jpg')),quality=90)
    t.goto((root/'ДиноПарк.html').as_uri(),timeout=90000)
    until('pending==="call_rex"')
    assert ev('!!view')!=lite
    if en:assert ev('document.documentElement.lang==="en"')
    ev('localStorage.removeItem("dino-island-2")')
    grab('start')
    tap('#adventure');until('trip.screen==="atlas"')
    grab('map')
    for n,key in enumerate(ev('names')):
        if n==4:
            t.set_viewport_size({'width':390,'height':844});t.wait_for_timeout(300);grab('portrait')
        if n==8:t.set_viewport_size({'width':800,'height':450});t.wait_for_timeout(300)
        tap('[data-stop='+key+']');until('trip.phase==="seek"')
        until('!voice.paused && voice.currentTime>0')
        if n==0:
            t.touchscreen.tap(180,210);until('pending==="spotHint"')
            assert ev('trip.phase==="seek"')
        ev("document.getElementById('beacon').className='lit'");t.wait_for_timeout(350)
        grab(key)
        x,y=ev("()=>{const r=$('beacon').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]}")
        t.touchscreen.tap(round(x),round(y));until('trip.phase==="call"')
        assert ev('fxList.at(-1)==="call_"+active'),key
        until('trip.phase==="meal"')
        food=ev('foodOf(active)')
        if n%3==0:
            tap('[data-snack]:not([data-snack='+food+'])');assert ev('trip.phase==="meal"')
        if n in (0,6):grab('meal-'+key)
        tap('[data-snack='+food+']');until('trip.phase==="medal"')
        assert ev('trip.progress')==n+1
        t.wait_for_timeout(400)
        if n in (0,6,9):grab('medal-'+key)
        print(key,'found, call, meal, medal',n+1,flush=True)
        tap('#toNext')
        if n<9:until('trip.screen==="atlas"')
    until('trip.phase==="egg"');grab('egg');tap('#bigEgg');until('trip.phase==="baby"');t.wait_for_timeout(880);grab('baby')
    tap('#babyMap');until('document.querySelectorAll(".pin.found").length===10')
    grab('complete')
    t.reload(timeout=90000);until('trip.progress===10')
    tap('#adventure');tap('#treasure');until('trip.phase==="egg"')
    assert ev('dinoBack() && trip.screen==="atlas" && dinoBack() && !trip.screen')
    assert not errors and not network,(errors,network)
    print('PASS 10 medals after reload, 0 game requests and no script errors',flush=True)
    b.close()
