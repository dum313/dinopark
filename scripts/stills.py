"""Export portrait and quiz art from the game renderer without touching the game bundle."""
import base64
import io
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'build/v2/stills'
OUTPUT = ROOT / 'src/stills'
KEYS = ('rex', 'tri', 'steg', 'brach', 'anky', 'para', 'spino', 'raptor', 'diplo', 'pachy')


def render_browser(playwright):
    """Prefer Metal on macOS, falling back to the software renderer elsewhere."""
    if sys.platform == 'darwin':
        browser = playwright.chromium.launch(args=['--enable-gpu', '--use-gl=angle', '--use-angle=metal'])
        probe = browser.new_page(offline=True)
        supported = probe.evaluate("!!document.createElement('canvas').getContext('webgl2')")
        probe.close()
        if supported:
            return browser
        browser.close()
    return playwright.chromium.launch(args=['--enable-unsafe-swiftshader'])


def webp_viewer():
    """Frame all clips alike, preserving the contact line when the roar starts."""
    source = (ROOT / 'src/viewer.js').read_text()
    before = 'camera.setViewOffset(w,h,w*shift,0,w,h)'
    if source.count(before) != 1:
        raise ValueError('Check the card camera in src/viewer.js before exporting.')
    return source.replace(before, '''
        // Follow the rising horns without moving the planted feet.
        const extra = id==='tri' ? .052 * lift : 0;
        const inset = ({steg:1.09,anky:1.08}[id] || 1) + extra;
        const dx = {steg:34,anky:28,brach:36,para:28,spino:13,raptor:15,diplo:5,pachy:27}[id] || 0;
        dist *= inset;
        camera.setViewOffset(w,h,w*shift-dx,-166*extra,w,h)''')


def stage_models(keys, work, bundle, envelopes=None):
    """Each offline preview loads one actor, so a new render always has a fresh clock."""
    work.mkdir(parents=True, exist_ok=True)
    script = Path(os.path.relpath(bundle, work)).as_posix()
    for key in keys:
        if key not in KEYS:
            raise ValueError(f'Unknown actor {key}')
        raw = (ROOT / 'models/final' / f'{key}.glb').read_bytes()
        if raw[:4] != b'glTF' or int.from_bytes(raw[8:12], 'little') != len(raw):
            raise ValueError(f'Invalid GLB for {key}')
        model = base64.b64encode(raw).decode('ascii')
        motion = json.dumps({key: envelopes[key]} if envelopes else {}, allow_nan=False)
        (work / f'{key}.js').write_text(f'window.models={{"{key}":"{model}"}};window.motion={motion};')
        (work / f'{key}.html').write_text(f'''<!doctype html>
        <meta charset="utf-8"><body style="margin:0;overflow:hidden">
        <canvas style="width:100vw;height:100vh;display:block"></canvas>
        <script src="{key}.js"></script><script src="{script}"></script>
        <script>
            const canvas=document.querySelector("canvas"),v=Dino3D.create(canvas);
            v.pause(true);
        </script>''')


def render(page, key, work=STAGE, output=OUTPUT):
    page.goto((work / f'{key}.html').as_uri())
    if not page.evaluate('key=>v.load(key)', key):
        raise ValueError(f'Failed to load {key}')
    for mode,width,height in [('portrait',320,320),('card',760,530)]:
        page.set_viewport_size({'width':width,'height':height})
        data=page.evaluate("""mode=>{
            v.resize();v.mode(mode);v.draw(.03);
            return canvas.toDataURL("image/webp",.94);
        }""",mode)
        raw=base64.b64decode(data.split(',',1)[1])
        with Image.open(io.BytesIO(raw)) as image:
            assert image.format=='WEBP' and image.size==(width,height) and image.mode=='RGBA'
            bounds=image.getbbox()
            assert bounds and bounds[2]-bounds[0]>width*.32 and bounds[3]-bounds[1]>height*.30
        dest=output/f'{key}-{mode}.webp'
        dest.write_bytes(raw)
        print(dest.name, bounds, len(raw), flush=True)


def main(keys):
    STAGE.mkdir(exist_ok=True,parents=True)
    OUTPUT.mkdir(exist_ok=True,parents=True)
    bundle=ROOT / 'build/still-viewer.js'
    subprocess.run([ROOT / 'node_modules/.bin/esbuild','src/viewer.js','--bundle','--minify',
                    '--outfile='+str(bundle)],cwd=ROOT,check=True)
    stage_models(keys,STAGE,bundle)
    with sync_playwright() as p:
        b=render_browser(p)
        page=b.new_page(viewport={'width':320,'height':320},offline=True)
        page.on('pageerror',lambda m: print('error',m,flush=True))
        for key in keys:
            render(page,key)
        b.close()


if __name__=='__main__':
    main(sys.argv[1:] or KEYS)
