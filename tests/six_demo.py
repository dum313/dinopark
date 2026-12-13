"""Render the six walking and calling animations in the offline build, in shelf order."""
import base64, hashlib, json, math, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from playwright.sync_api import sync_playwright
import sound_demo as demo

ROOT=demo.ROOT
WORK=ROOT/'build'/'six'
OUT=ROOT/'ДиноПарк — шесть динозавров.mp4'
FPS=demo.FPS
WIDTH,HEIGHT=1280,720
NAMES={'rex':'Тираннозавр','tri':'Трицератопс','steg':'Стегозавр','brach':'Брахиозавр','anky':'Анкилозавр','para':'Паразауролоф'}
TEN='--ten' in sys.argv
if TEN:
    sys.argv.remove('--ten')
    NAMES.update(spino='Спинозавр',raptor='Велоцираптор',diplo='Диплодок',pachy='Пахицефалозавр')
    OUT=ROOT/'ДиноПарк 2.0 — десять динозавров.mp4'
    WORK=ROOT/'build'/'ten'
WALK=5
CALL=WALK+round(6.96*FPS)
CREDIT='Tyrannosaurus rex 3D model by AnimalAnimator.com (https://animalanimator.com), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Additional head and jaw animation. Other models by Mint, CC0, animated in DinoPark.'
CSS="""
#trips,#menu,#name i,#shelf .round,#food,#fact{display:none!important}
#name{top:7.1%;left:50%}
#title{font-size:7.1vh;letter-spacing:-.02em}
#stage{top:12.5%;left:3%;width:94%;height:83%;transition:none}
#stage:not([data-species=rex]){left:6%;width:88%;height:75%}
#stage[data-species=anky]{top:11.5%;height:74%}
#shelf{bottom:3.6vh;gap:1.55vw}
#shelf .portrait{height:10.7vh;width:10.7vh;border-width:.5vh;transition:none}
#shelf .portrait[aria-pressed=true]{transform:translateY(-.6vh) scale(1.14)}
#shelf .portrait[aria-pressed=false]{filter:saturate(.72) brightness(.91)}
#tools{flex-direction:row-reverse;top:7.3%;right:3.3%;gap:1.8vh}
#tools button{height:8.7vh;width:8.7vh;border-width:.46vh;box-shadow:0 .5vh 0 #88532f,0 .8vh 1vh #20201345;animation:none;transition:none}
#tools button:not(.active){filter:saturate(.65) brightness(.96);opacity:.83;background:#fff5dd}
#tools button.active{background:linear-gradient(#fff497,#ffb112);border-color:#fffae5;transform:scale(1.16)}
#glow{background:linear-gradient(180deg,#073f5340,transparent 20%,transparent 74%,#47260822 83%,#261b0a9c)}
#credit{position:absolute;right:2.3vw;bottom:2.7vh;font:750 2.14vh/1.25 Nunito,sans-serif;text-align:right;white-space:pre;color:#fff8e9;text-shadow:0 .13em .23em #221200,0 0 .23em #221200}
"""
PREPARE="""async id=>{
    view.pause(true);stopTalking();stopAnimal();clearTimeout(activeTime);
    await select(id,true);view.pause(true);
    await document.fonts.ready;
    await Promise.all(Array.from(document.querySelectorAll('.portrait img'),i=>i.decode()));
    view.resize();setFocus('walk');view.pose('idle');view.draw(0);
    if(view.state().id!==id||!$('stage').classList.contains('ready')) throw Error('missing 3D animal');
    const credit=document.createElement('div');credit.id='credit';
    if(id==='rex')credit.textContent='T. rex  ·  AnimalAnimator.com\\nCC BY 4.0';
    $('app').appendChild(credit);
    window.events=[];
    window.onParkSound=(key,gain=1,rate=1,delay=0,pan=0)=>{
        window.events.push({frame:window.frameIndex,key,gain,rate,delay,pan});
    };
    window.renderFrame=([frame,action])=>{
        window.frameIndex=frame;
        if(action){$(action).click();view.pause(true)}
        if($('stage').classList.contains('lite')) throw Error('Lost 3D renderer');
        view.draw(action?0:1/24);
        for(const a of document.getAnimations())if(a instanceof CSSTransition)a.finish();
    };
}"""
def schedule():
    result={}
    at=0
    for key in NAMES:
        count=CALL+math.ceil((demo.length('call_'+key)+.44)*FPS)
        result[key]=(at,count)
        at+=count
    return result

def capture(key,probe=False):
    start,n=schedule()[key]
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--enable-gpu','--use-gl=angle','--use-angle=metal','--mute-audio','--autoplay-policy=no-user-gesture-required'])
        page=b.new_page(viewport={'width':800,'height':450},device_scale_factor=1.6,
                        has_touch=True,is_mobile=True,locale='ru-RU',offline=True)
        err=[]
        page.on('pageerror',lambda e:err.append(str(e)))
        page.goto(demo.GAME.as_uri(),timeout=90000)
        page.wait_for_selector('#stage.ready')
        page.add_style_tag(content=CSS)
        page.evaluate(PREPARE,key)
        page.clock.install(time='2026-12-13T01:00:00Z')
        page.clock.pause_at('2026-12-13T01:00:01Z')
        cdp=page.context.new_cdp_session(page)
        # Drive the same buttons and contact callbacks as play mode. Wall clock stays frozen.
        hashes=set()
        for i in range(n):
            action={WALK:'walk',CALL:'roar'}.get(i)
            if probe and i not in (0,WALK,CALL,25,115,CALL+25):continue
            page.evaluate('args=>window.renderFrame(args)',[i,action])
            if probe:
                if i not in (25,115,CALL+25):continue
                page.evaluate('n=>{for(let j=1;j<n;j++)view.draw(1/24)}',{25:20,115:90,CALL+25:25}[i])
            snap=cdp.send('Page.captureScreenshot',{'format':'jpeg','quality':97,
                'fromSurface':True,'optimizeForSpeed':True,
                'clip':{'x':0,'y':0,'width':800,'height':450,'scale':1.6}})
            raw=base64.b64decode(snap['data'])
            dest=WORK/(f'{key}-{i:03}.jpg' if probe else f'{start+i:04}.jpg')
            dest.write_bytes(raw)
            hashes.add(hashlib.sha256(raw).digest())
            if i%100==0:print(key,i,'/',n,flush=True)
        events=page.evaluate('window.events')
        b.close()
        if err:raise RuntimeError(err)
        if probe:return
        assert len(hashes)>.99*n,(key,len(hashes))
        assert [e['key'] for e in events if e['key'].startswith('call_')]==['call_'+key],events
        steps=[e for e in events if e['key'].startswith('foot_')]
        assert len(steps)>=4 and all(e['frame']<CALL for e in steps)
        for e in events:e['frame']+=start
        (WORK/(key+'.json')).write_text(json.dumps(events,indent=2))
        print(key,'complete',len(steps),'steps',len(hashes),'frames',flush=True)

def finish():
    shots=schedule()
    count=sum(n for _,n in shots.values())
    assert all((WORK/f'{i:04}.jpg').stat().st_size>10000 for i in range(count))
    events=[]
    markers=[';FFMETADATA1','title=ДиноПарк · Как ходят и рычат динозавры','comment='+CREDIT]
    for name,(start,n) in shots.items():
        s=json.loads((WORK/(name+'.json')).read_text())
        assert [e['key'] for e in s if e['key'].startswith('call_')]==['call_'+name]
        assert all(start<=e['frame']<start+n for e in s)
        for e in s:
            # Modest 2 dB boost to ground impacts in this listening demo only.
            if e['key'].startswith('foot_'):e['gain']*=10**.1
        events.extend(s)
        markers.extend(['[CHAPTER]','TIMEBASE=1/24',f'START={start}',f'END={start+n}','title='+NAMES[name]])
        print(NAMES[name],start/FPS,'steps',len([e for e in s if e['key'].startswith('foot_')]),flush=True)
    (WORK/'events.json').write_text(json.dumps(events,indent=2))
    (WORK/'chapters.txt').write_text('\n'.join(markers)+'\n')
    demo.WORK=WORK
    with sync_playwright() as p:
        b=p.chromium.launch(args=['--mute-audio'])
        demo.mix(b,count,events)
        b.close()
    movie=WORK/'master.mp4'
    times=','.join(f'{start/FPS:.8f}' for start,n in shots.values())
    subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-framerate',str(FPS),'-i',str(WORK/'%04d.jpg'),
        '-f','f32le','-ar',str(demo.RATE),'-ac','2','-i',str(WORK/'mix.f32le'),
        '-f','ffmetadata','-i',str(WORK/'chapters.txt'),
        '-map','0:v','-map','1:a','-map_chapters','2','-map_metadata','2','-t',str(count/FPS),
        '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
        '-c:v','libx264','-preset','medium','-crf','16','-pix_fmt','yuv420p','-force_key_frames',times,
        '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
        '-c:a','aac','-b:a','224k','-movflags','+faststart',str(movie)],check=True)
    check=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_chapters',
          '-of','json',str(movie)]))
    video,audio=check['streams'][:2]
    assert (video['width'],video['height'])==(WIDTH,HEIGHT)
    assert int(video['nb_frames'])==count and video['avg_frame_rate']=='24/1'
    assert abs(float(audio['duration'])-count/FPS)<.025
    assert [c['tags']['title'] for c in check['chapters']]==list(NAMES.values())
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(movie),'-f','null','-'],check=True)
    verifier=ROOT/'tests'/'verify_audio.py'
    if verifier.exists():
        subprocess.run([sys.executable,str(verifier),str(movie),str(WORK/'events.json'),'--mode','ten' if TEN else 'six'],check=True)
    movie.replace(OUT)
    print(OUT,OUT.stat().st_size,flush=True)

if __name__=='__main__':
    WORK.mkdir(exist_ok=True,parents=True)
    mode=sys.argv[1] if len(sys.argv)>1 else 'render'
    print(schedule(),flush=True)
    if mode!='mix':
        actors=sys.argv[2:] or list(NAMES)
        with ThreadPoolExecutor(max_workers=1) as pool:
            list(pool.map(lambda name:capture(name,mode=='probe'),actors))
    if mode!='probe':finish()
