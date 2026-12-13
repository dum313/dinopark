"""Capture offline game actions with their own sound callbacks. No system audio."""
import base64
import hashlib
import json
import math
import re
import subprocess
import time
from pathlib import Path

import numpy as np
import platform
GPU=['--enable-gpu','--use-gl=angle','--use-angle=metal'] if platform.system()=='Darwin' else ['--enable-unsafe-swiftshader']
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / 'ДиноПарк.html'
WORK = ROOT / 'build' / 'film2'
OUTPUT = ROOT / 'ДиноПарк — звуки.mp4'
FPS = 24
RATE = 48000
WIDTH, HEIGHT = 1152, 648


def clip_path(key):
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', key):
        raise ValueError(key)
    path = ROOT / 'effects' / (key + '.mp3')
    if not path.is_file():
        raise FileNotFoundError(path)
    return path


def length(key):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries',
                     'stream=duration', '-of', 'csv=p=0', str(clip_path(key))]))


def timeline():
    walk = 6
    rex = walk + round(4.1 * FPS)
    tri = rex + math.ceil(max(3.85, length('call_rex')+.2) * FPS)
    para = tri + math.ceil((length('call_tri') + .35) * FPS)
    end = para + math.ceil((length('call_para') + .35) * FPS)
    # Hold each real button for a few frames, then release it. Only the game draws the UI.
    taps = {walk: '#walk', rex: '#roar', tri: '[data-id=tri]', tri+4: '#roar',
            para: '[data-id=para]', para+4: '#roar'}
    return end, taps


def capture(browser, frames, taps):
    page = browser.new_page(viewport={'width':640, 'height':360},
                            device_scale_factor=WIDTH/640, has_touch=True, is_mobile=True,
                            locale='ru-RU', offline=True)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.add_init_script('''Object.defineProperty(document, "fullscreenEnabled", {value:false});''')
    page.goto(GAME.as_uri())
    page.wait_for_selector('#stage.ready')
    assert page.locator('#roar').is_visible() and not page.locator('#full').is_visible()
    page.evaluate('''async () => {
        await document.fonts.ready;
        await Promise.all(Array.from(document.querySelectorAll('.portrait img'), i=>i.decode()));
        view.pause(true); stopAnimal();stopTalking(); clearTimeout(activeTime);
        setFocus(''); document.getElementById('stage').classList.remove('calling');
        view.pose('idle');view.draw(0);
        if (!view.state() || view.state().id!=='rex') throw new Error('No WebGL actor');
        window.demoFrame=0;
        window.demoSounds=[];
        window.onParkSound=(key,gain=1,rate=1,delay=0,pan=0)=>{
            window.demoSounds.push({frame:window.demoFrame,key,gain,rate,delay,pan});
        };
    }''')
    # The browser clock runs only between captured frames. Game timers cannot drift
    # while the software renderer draws or PNG/JPEG compression runs.
    page.clock.install(time='2026-12-13T01:00:00Z')
    page.clock.pause_at('2026-12-13T01:00:01Z')
    starts = {end-3:selector for end,selector in taps.items()}
    session = page.context.new_cdp_session(page)
    ids = set()
    last_time = 0
    for i in range(frames):
        page.evaluate('i=>{window.demoFrame=i;view.pause(true)}', i)
        now = round(i*1000/FPS)
        if now > last_time:
            page.clock.run_for(now-last_time)
        last_time = now
        if i in starts:
            selector = starts[i]
            x,y = page.eval_on_selector(selector, '''b=>{
                const r=b.getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]
            }''')
            page.mouse.move(x, y)
            page.mouse.down()
            assert page.eval_on_selector(selector, "e=>e.matches(':active')"), selector
        if i in taps:
            selector = taps[i]
            page.mouse.up()
            page.evaluate('''()=>{view.pause(true);voice.pause();clearHints()}''')
            if selector.startswith('[data-id='):
                actor = selector.split('=')[1][:-1]
                deadline = time.monotonic()+20
                while not page.evaluate('''id=>view.state()?.id===id &&
                    document.getElementById("stage").classList.contains("ready")''', actor):
                    if time.monotonic()>deadline:
                        raise TimeoutError(('Could not load',actor,errors))
                    time.sleep(.025)
            page.evaluate('''()=>{view.pause(true);voice.pause();clearHints()}''')
            print('Tap', i, selector, page.evaluate('window.demoSounds.slice(-3)'),flush=True)
        page.evaluate('''([i,dt,reset])=>{
            view.pause(true);
            // New actions begin on this frame, exactly at their first sample.
            view.draw(reset ? 0 : dt);
            if(document.getElementById("stage").classList.contains("lite"))
                throw new Error("WebGL switched to the fallback");
            for(const a of document.getAnimations()){
                if(a instanceof CSSTransition) a.finish();
                else if (a instanceof CSSAnimation) {
                    if (a.demoStart===undefined){ a.pause(); a.demoStart=i }
                    a.currentTime=(i-a.demoStart)*dt*1000;
                }
            }
        }''', [i, 1/FPS, i in taps])
        snap = session.send('Page.captureScreenshot', {'format':'jpeg','quality':98,
                            'fromSurface':True,'optimizeForSpeed':True,
                            'clip':{'x':0,'y':0,'width':640,'height':360,'scale':WIDTH/640}})
        data = base64.b64decode(snap['data'])
        ids.add(hashlib.sha256(data).digest())
        (WORK/f'{i:04d}.jpg').write_bytes(data)
        if i and i%60==0:
            print(i,'/',frames,flush=True)
    events = page.evaluate('window.demoSounds')
    (WORK/'events.json').write_text(json.dumps(events, indent=2))
    page.close()
    print('Distinct frames:',len(ids),'of',frames,flush=True)
    assert not errors, errors
    assert len(ids) >= frames*.98
    keys = [e['key'] for e in events]
    assert [k for k in keys if k.startswith('call_')] == ['call_rex','call_tri','call_para'], keys
    assert sum(k.startswith('foot_') for k in keys) >= 2, keys
    return events


# Recreate the Web Audio graph in an offline context. No browser or system audio
# is captured and no narration is fed into the graph.
REPLAY = '''async ({events,media,frames,fps,rate}) => {
    const n=frames*rate/fps;
    const ctx=new OfflineAudioContext(2,n,rate);
    const clips={};
    for(const [key,packed] of Object.entries(media)){
        const bytes=Uint8Array.from(atob(packed),c=>c.charCodeAt(0));
        clips[key]=await ctx.decodeAudioData(bytes.buffer);
    }
    for(const e of events){
        const src=ctx.createBufferSource(), vol=ctx.createGain();
        src.buffer=clips[e.key]; src.playbackRate.value=e.rate;
        vol.gain.value=e.gain; src.connect(vol);
        if(e.pan){
            const stereo=ctx.createStereoPanner(); stereo.pan.value=e.pan;
            vol.connect(stereo); stereo.connect(ctx.destination);
        }else vol.connect(ctx.destination);
        const start=e.frame/fps+e.delay;
        if(start+src.buffer.duration/e.rate>frames/fps+.002)
            throw new Error('Clipped effect: '+e.key);
        src.start(start);
    }
    const audio=await ctx.startRendering();
    const data=new Float32Array(n*2);
    for(let ch=0;ch<2;ch++){
        const plane=audio.getChannelData(ch);
        for(let i=0;i<n;i++)data[i*2+ch]=plane[i];
    }
    const bytes=new Uint8Array(data.buffer), chunks=[];
    for(let i=0;i<bytes.length;i+=32768)
       chunks.push(String.fromCharCode(...bytes.subarray(i,i+32768)));
    return btoa(chunks.join(''));
}'''


def mix(browser, frames, events):
    files = {e['key']:clip_path(e['key']) for e in events}
    media = {key:base64.b64encode(path.read_bytes()).decode('ascii') for key,path in files.items()}
    page = browser.new_page(offline=True)
    packed = page.evaluate(REPLAY, dict(events=events, media=media, frames=frames, fps=FPS, rate=RATE))
    page.close()
    raw = base64.b64decode(packed)
    stream = np.frombuffer(raw, dtype='<f4')
    assert len(stream) == 2*frames*RATE//FPS
    peak = np.max(np.abs(stream))
    assert .01 < peak < 1., peak
    (WORK/'mix.f32le').write_bytes(raw)
    print('Peak dBFS',round(float(20*np.log10(peak)),2),flush=True)


def encode(frames):
    candidate = WORK/'preview.mp4'
    subprocess.run(['ffmpeg','-y','-v','error','-framerate',str(FPS),'-i',str(WORK/'%04d.jpg'),
                    '-f','f32le','-ar',str(RATE),'-ac','2','-i',str(WORK/'mix.f32le'),
                    '-map','0:v','-map','1:a','-t',str(frames/FPS),
                    '-vf','scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
                    '-c:v','libx264','-preset','medium','-crf','15','-pix_fmt','yuv420p',
                    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                    '-c:a','aac','-b:a','192k','-movflags','+faststart',str(candidate)],check=True)
    info = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(candidate)]))
    video,audio = info['streams']
    assert (video['width'],video['height']) == (WIDTH,HEIGHT)
    assert int(video['nb_frames']) == frames and video['avg_frame_rate']=='24/1'
    assert abs(float(video['duration'])-float(audio['duration']))<.025
    subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(candidate),'-f','null','-'],check=True)
    candidate.replace(OUTPUT)
    print(OUTPUT,OUTPUT.stat().st_size,video['duration'],audio['duration'],flush=True)


if __name__ == '__main__':
    WORK.mkdir(exist_ok=True, parents=True)
    frames,taps = timeline()
    with sync_playwright() as p:
        browser=p.chromium.launch(args=[*GPU,'--mute-audio',
                                        '--autoplay-policy=no-user-gesture-required'])
        events=capture(browser,frames,taps)
        mix(browser,frames,events)
        browser.close()
    encode(frames)
