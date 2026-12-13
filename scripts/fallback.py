"""Render animated WebP fallback clips with the game's 3D viewer, entirely offline."""
import base64
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

if __package__:
    from .stills import KEYS, stage_models, webp_viewer, render_browser
else:
    from stills import KEYS, stage_models, webp_viewer, render_browser

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'build/low'
OUT = ROOT / 'src/low'
SIZE = (620, 398)
FPS = 20


def loop_camera(keys):
    """The game moves forward, but a WebP walk must finish exactly where it began."""
    # Keep the original viewer and meshes intact. Only this disposable bundle
    # locks the card camera and makes secondary movement follow the leg cycle.
    source = webp_viewer()
    replacements = {
        'tick(clock,dt,W,E,V,F,walkSec,sound,lift);': '''
            // The natural blink runs in idle and calls. Avoid crossing its
            // midpoint twice on every short looping stride.
            const frameTime = card && W > 0
                ? .55 + .50*sin(2*PI*walkSec/cur.cycle) : clock;
            tick(frameTime,dt,W,E,V,F,walkSec);''',
        'const move=1.52*W': 'const move=card ? 0 : 1.52*W',
        'sin(clock*.58)': 'sin(frameTime*.58)',
        'sin(clock*.85)': 'sin(frameTime*.85)',
    }
    for before, after in replacements.items():
        assert source.count(before) == 1, f'Update camera adapter for: {before}'
        source = source.replace(before, after)
    subprocess.run([ROOT / 'node_modules/.bin/esbuild', '--bundle', '--minify',
                    '--outfile=' + str(CACHE / 'viewer.js')], text=True,
                   input=source, check=True, cwd=ROOT / 'src')
    stage_models(keys, CACHE, CACHE / 'viewer.js')


def render(page, key):
    # Loading the prototype again resets the render clock, mixer and pose.
    page.goto((CACHE / f'{key}.html').as_uri())
    cycle = page.evaluate('''async key => {
        v.pause(true);
        if(!await v.load(key)) throw new Error('Could not load '+key);
        v.resize();
        v.mode('card');
        return v.state().cycle;
    }''', key)

    def frames(mode, n):
        paths = []
        for i in range(n):
            src = page.evaluate("""() => {
                v.draw(1 / 20);
                return document.querySelector('canvas').toDataURL('image/png');
            }""")
            path = CACHE / f'{key}-{mode}-{i:03}.png'
            path.write_bytes(base64.b64decode(src.split(',', 1)[1]))
            paths.append(path)
        return paths

    # Begin both idle and call on the same pose, one frame after loading.
    idle = frames('idle', 43)
    yield 'idle', idle + idle[-2:0:-1]
    # The walk reaches full weight after 620 ms. Starting pachy at this
    # instant puts the first heel strike at 100 ms, enough time for its sound.
    # Rex's toe bones touch down at 1.5 s and 3 s. Its first frame is at
    # 750 ms so contact matches both existing cues. Other walks start at 700 ms.
    page.evaluate("""key => {
        v.pose('walk', 7);
        const preroll = key === 'pachy' ? .57 : key === 'rex' ? .70 : .65;
        for (let i = 0; i < 13; i++) v.draw(preroll / 13);
    }""", key)
    # A partial final frame would change the footfall timing on each repeat.
    if abs(round(cycle * FPS) / FPS - cycle) > 1e-5:
        raise ValueError(f'{key} stride {cycle}s is not an integer number of frames')
    yield 'walk', frames('walk', round(cycle * FPS))


def encode(key, mode, frames, quality=73):
    # Homebrew's FFmpeg lacks libwebp_anim. Use libwebp's own animation CLI.
    path = CACHE / f'{key}-{mode}.webp'
    subprocess.run(['img2webp', '-loop', '0', '-min_size', '-lossy', '-m', '4',
                    '-q', str(quality), '-d', str(1000 // FPS), *frames, '-o', path],
                   check=True, capture_output=True)
    with Image.open(path) as image:
        assert image.size == SIZE and image.mode == 'RGBA' and image.info['loop'] == 0
        assert image.n_frames == len(frames)
        bounds = []
        motion = []
        first = previous = None

        def measure(a, b):
            return sum(v * count for v, count in enumerate(ImageChops.difference(a, b).histogram()))

        for i in range(image.n_frames):
            image.seek(i)
            image.load()
            assert image.info['duration'] == 1000 // FPS
            alpha = image.getchannel('A')
            assert alpha.getextrema() == (0, 255)
            bounds.append(alpha.getbbox())
            if i == 0:
                first = alpha
            else:
                motion.append(measure(alpha, previous))
            previous = alpha
        margins = (min(x[0] for x in bounds), min(x[1] for x in bounds),
                   SIZE[0] - max(x[2] for x in bounds), SIZE[1] - max(x[3] for x in bounds))
        assert min(margins) > 0, f'Clipped character in {path.name}'
        assert 0 < measure(first, previous) < 1.8 * max(motion), f'Loop discontinuity in {path.name}'
    print(f'{path.name}: {len(frames)} frames   {path.stat().st_size:,} bytes   margins {margins}', flush=True)
    return path


def main(keys):
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    loop_camera(keys)
    jobs = []
    with ThreadPoolExecutor(2) as pool, sync_playwright() as p:
        browser = render_browser(p)
        page = browser.new_page(viewport={'width': SIZE[0], 'height': SIZE[1]}, offline=True)
        page.on('pageerror', lambda err: print(err, flush=True))
        for key in keys:
            print('Rendering', key, flush=True)
            for mode, frames in render(page, key):
                jobs.append(pool.submit(encode, key, mode, frames))
        browser.close()
        paths = [job.result() for job in jobs]
    # Never leave a partially validated set in the game when a later render fails.
    print('Total bytes:', sum(path.stat().st_size for path in paths))
    for path in paths:
        path.replace(OUT / path.name)


if __name__ == '__main__':
    main(sys.argv[1:] or KEYS)
