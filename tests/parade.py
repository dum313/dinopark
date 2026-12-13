"""Exercise the actual automatic screenings through DOM touch controls and real timers."""
from pathlib import Path
import platform,sys,time
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
lite='--lite' in sys.argv
n=6 if '--six' in sys.argv else 10
out=root/'build'/'v2'/('parade-'+str(n)+('-lite' if lite else ''))
out.mkdir(exist_ok=True,parents=True)
gpu=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
with sync_playwright() as p:
    b=p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required',*(['--disable-webgl'] if lite else gpu)])
    t=b.new_page(viewport={'width':852,'height':393},offline=True,has_touch=True,is_mobile=True,locale='en-US' if lite else 'ru-RU')
    ev=t.evaluate
    errors=[]
    t.on('pageerror',lambda e:errors.append(str(e)))
    t.add_init_script("window.heard=[];window.onParkSound=k=>heard.push([performance.now(),k]);")
    def until(q,timeout=18):
        end=time.monotonic()+timeout
        while time.monotonic()<end:
            if ev(q):return
            t.wait_for_timeout(100)
        raise AssertionError([q,ev('[trip.phase,active,pending,heard.slice(-4)]'),errors])
    def tap(q):
        t.locator(q).tap(timeout=7000)
    def shot(tag):
        t.screenshot(path=str(out/(tag+'.jpg')),quality=91)
    t.goto((root/'ДиноПарк.html').as_uri(),timeout=80000)
    until('pending==="call_rex"')
    shot('start')
    tap('#parade');shot('tickets')
    tap('[data-count="'+str(n)+'"]')
    until('trip.phase==="walk"')
    assert ev('trip.total')==n
    tap('#transport');assert ev('trip.stopped')
    ev('dinoPause();dinoResume()');assert ev('trip.stopped')
    tap('#transport')
    tap('#clipPrev');until('trip.phase==="walk"&&active===names[trip.total-1]')
    ev("window.heard=[]")
    tap('#clipNext')
    for id in ev('names.slice(0,trip.total)'):
        until('trip.phase==="walk"&&active==="'+id+'"')
        until('trip.phase==="call"&&active==="'+id+'"')
        t.wait_for_timeout(600)
        shot(id)
        events=ev('heard')
        steps=[tag for sec,tag in events if tag.startswith('foot_'+id+'_')]
        calls=[tag for sec,tag in events if tag=='call_'+id]
        assert len(steps)>=4 and len(calls)==1,(id,steps,calls,events[-8:])
        print(id,len(steps),'steps, 1 call',flush=True)
    until('trip.phase==="done"')
    assert ev('pending==="lastShow"')
    tap('#transport');until('active==="rex"&&trip.phase==="walk"')
    ev('dinoBack()');assert ev('trip.screen==="tickets"')
    tap('#home');until('!trip.screen && mode==="field"')
    assert not errors,errors
    print('PASS',n,flush=True)
    b.close()
