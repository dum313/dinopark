"""Render single-play calls straight from the offline Dino3D rig."""
import argparse
import base64
import json
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

if __package__:
    from .stills import stage_models, webp_viewer, render_browser
else:
    from stills import stage_models, webp_viewer, render_browser

ROOT = Path(__file__).resolve().parents[1]
STAGE = ROOT / 'build' / 'call-low'
OUTPUT = ROOT / 'src' / 'low'
DURATION = dict(rex=3.65, tri=2.87, brach=3.96, anky=2.64, para=3.34, steg=2.83,
                spino=3.50, raptor=2.20, diplo=3.80, pachy=2.60)
SIZE = (620, 398)
FRAME_MS = 50


def timing(key):
    """Keep the animation in sync with its sound, including the last partial frame."""
    ms = round(DURATION[key] * 1000)
    count = round(ms / FRAME_MS)
    return [FRAME_MS] * (count - 1) + [ms - (count - 1) * FRAME_MS]


def prepare(keys, prepare_only=False):
    STAGE.mkdir(exist_ok=True, parents=True)
    source = webp_viewer()
    if not prepare_only and not re.search(r"""['"]call['"]""", source):
        raise ValueError('The viewer does not yet implement the call pose.')
    subprocess.run([ROOT / 'node_modules/.bin/esbuild', '--bundle', '--minify',
                    '--outfile=' + str(STAGE / 'viewer.js')], input=source,
                   text=True, check=True, cwd=ROOT / 'src')
    envelopes = {}
    for name in ('envelopes.json', 'extra_envelopes.json'):
        path = ROOT / 'sounds' / name
        if path.exists():
            envelopes.update(json.loads(path.read_text()))
    if not prepare_only:
        for key in keys:
            samples = envelopes.get(key, [])
            if abs(len(samples) - DURATION[key] * 40) > 2 or not any(samples):
                raise ValueError(f'Missing or mistimed sound envelope for {key}')
    stage_models(keys, STAGE, STAGE / 'viewer.js', envelopes if all(key in envelopes for key in keys) else None)
    for key in keys:
        durations = timing(key)
        assert sum(durations) == round(DURATION[key] * 1000)
        assert min(durations) >= 25
        print(f'{key}: {len(durations)} frames in {sum(durations)} ms', flush=True)


def capture(page, key):
    page.goto((STAGE / f'{key}.html').as_uri())
    page.evaluate("""async ([key, duration]) => {
        if (!await v.load(key)) throw new Error('Could not load ' + key);
        v.resize();
        v.mode('card');
        v.pose('call',duration);
    }""", [key, DURATION[key]])
    paths = []
    # Frame i is visible for the whole interval starting at its timestamp.
    # Sample the midpoint so the jaw stays within 25 ms of the envelope.
    previous = 0
    for i, delay in enumerate(timing(key)):
        data = page.evaluate("""dt => {
            v.draw(dt);
            return canvas.toDataURL('image/png').split(',')[1];
        }""", (previous + delay) / 2000)
        previous = delay
        path = STAGE / f'{key}-{i:03}.png'
        path.write_bytes(base64.b64decode(data))
        paths.append((delay, path))
    return paths


def validate(key, path):
    durations = timing(key)
    with Image.open(OUTPUT / f'{key}-idle.webp') as idle:
        idle_size = idle.getchannel('A').getbbox()
    with Image.open(path) as image:
        assert image.size == SIZE and image.mode == 'RGBA'
        assert image.info.get('loop') == 1, 'Must play once'
        assert image.n_frames == len(durations)
        bounds = []
        change = 0
        for i, ms in enumerate(durations):
            image.seek(i)
            image.load()
            assert image.info['duration'] == ms
            alpha = image.getchannel('A')
            assert alpha.getextrema() == (0, 255)
            bounds.append(alpha.getbbox())
            if i:
                change += ImageChops.difference(previous, alpha).getbbox() is not None
            previous = alpha
        margins = (min(b[0] for b in bounds), min(b[1] for b in bounds),
                   SIZE[0] - max(b[2] for b in bounds), SIZE[1] - max(b[3] for b in bounds))
        assert min(margins) >= 3, f'{key} is too close to the edge: {margins}'
        assert change >= len(durations) * .85, f'{key} has too little movement'
        delta = max(abs(a-b) for a,b in zip(bounds[0], idle_size))
        assert delta <= 25, f'{key} first pose changed framing: {delta}px'
    print(f'{path.name} {path.stat().st_size:,} bytes, margins {margins}, opening offset {delta}px',
          flush=True)


def encode(key, frames):
    path = STAGE / f'{key}-call.webp'
    cmd = ['img2webp', '-loop', '1', '-min_size', '-lossy', '-m', '4', '-q', '73']
    for delay, png in frames:
        cmd.extend(['-d', str(delay), png])
    subprocess.run(cmd + ['-o', path], check=True)
    validate(key, path)
    for _, png in frames:
        png.unlink()
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepare', action='store_true', help='Stage assets and timings without launching Chromium')
    parser.add_argument('--verify', action='store_true', help='Check previously rendered files without changing them')
    parser.add_argument('keys', nargs='*')
    args = parser.parse_args()
    keys = list(dict.fromkeys(args.keys or DURATION))
    if not set(keys).issubset(DURATION):
        parser.error('Unknown actor')
    if args.verify:
        for key in keys:
            validate(key, OUTPUT / f'{key}-call.webp')
        return
    prepare(keys, args.prepare)
    if args.prepare:
        return
    jobs = []
    with ThreadPoolExecutor(2) as pool, sync_playwright() as p:
        browser = render_browser(p)
        page = browser.new_page(viewport=dict(width=SIZE[0], height=SIZE[1]), offline=True)
        page.on('pageerror', lambda error: print(error, flush=True))
        for key in keys:
            print('Rendering', key, flush=True)
            jobs.append(pool.submit(encode, key, capture(page, key)))
        browser.close()
        files = [job.result() for job in jobs]
    # Publish only after the whole requested set passes validation.
    print('Total bytes:', sum(path.stat().st_size for path in files))
    OUTPUT.mkdir(exist_ok=True, parents=True)
    for path in files:
        path.replace(OUTPUT / path.name)


if __name__ == '__main__':
    main()
