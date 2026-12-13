"""Compare decoded game MP4 audio with its independently resampled local effects."""
import argparse
from fractions import Fraction
from functools import lru_cache
import json
import math
from pathlib import Path
import re
import subprocess

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
HZ = 48000
FPS = 24
CAST = ['rex', 'tri', 'steg', 'brach', 'anky', 'para']


def streams(path):
    return json.loads(subprocess.check_output(
        ['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(path)]
    ))['streams']


def decode(path, channels):
    data = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-i', str(path),
        '-map', '0:a:0', '-ar', str(HZ), '-f', 'f32le', 'pipe:1'])
    wave = np.frombuffer(data, dtype='<f4').reshape(-1, channels)
    if not np.isfinite(wave).all() or not wave.any():
        raise ValueError(f'Silent or invalid audio: {path}')
    return wave


@lru_cache(None)
def source(key):
    if not re.fullmatch('[a-zA-Z0-9_-]+', key):
        raise ValueError(key)
    path = ROOT / 'effects' / f'{key}.mp3'
    channels = next(s['channels'] for s in streams(path) if s['codec_type'] == 'audio')
    if channels not in (1, 2):
        raise ValueError(path)
    return decode(path, channels)


def reference(event):
    x = source(event['key'])
    rate = float(event.get('rate', 1))
    gain = float(event.get('gain', 1))
    pan = float(event.get('pan', 0))
    if not (0 < rate <= 4 and 0 < gain <= 4 and -1 <= pan <= 1):
        raise ValueError(event)
    # PlaybackRate changes both duration and pitch. Web Audio applies equal
    # power panning only when a StereoPanner is present in the game's graph.
    t = np.arange(round(len(x) / rate)) * rate
    planes = [np.interp(t, np.arange(len(x)), channel) for channel in x.T]
    if len(planes) == 1:
        if pan:
            theta = (pan + 1) * math.pi / 4
            left, right = planes[0] * math.cos(theta), planes[0] * math.sin(theta)
        else:
            left = right = planes[0]
    else:
        left, right = planes
        theta = abs(pan) * math.pi / 2
        if pan > 0:
            left, right = left * math.cos(theta), right + left * math.sin(theta)
        elif pan < 0:
            left, right = left + right * math.sin(theta), right * math.cos(theta)
    return np.column_stack((left, right)) * gain


def db(amplitude):
    return 20 * math.log10(max(float(amplitude), 1e-12))


def start(e):
    return float(e['frame']) / FPS + float(e.get('delay', 0))


def check_order(events, mode):
    calls, steps, count = [], [], 0
    for e in events:
        key = e['key']
        if key.startswith(('land', 'stomp', 'step','foot_')):
            count += 1
        elif key.startswith('call_'):
            calls.append(key[5:])
            steps.append(count)
            count = 0
    print(f'Actors {calls}, footsteps before each call {steps}, remaining {count}')
    if mode == 'ten':
        return calls == CAST+['spino','raptor','diplo','pachy'] and all(n>=4 for n in steps) and count==0
    if mode == 'six':
        return calls == CAST and all(n >= 2 for n in steps) and count == 0
    if mode == 'demo':
        return calls == ['rex', 'tri', 'para'] and steps == [2, 0, 0] and count == 0
    return calls == ['rex'] and steps == [0] and count == 0


def delay_samples(sound, template, i):
    # Search farther than one video frame to report rather than hide bad sync.
    pad = round(.055 * HZ)
    a, b = i - pad, i + len(template) + pad
    y = np.pad(sound[max(0, a):b], ((max(0, -a), max(0, b-len(sound))), (0,0)))
    n = 1 << (len(y) + len(template) - 2).bit_length()
    x = np.fft.rfft(template.mean(axis=1), n)
    y = np.fft.rfft(y.mean(axis=1), n)
    cross = np.fft.irfft(y * x.conj(), n)[:2*pad+1]
    return int(np.argmax(cross)) - pad


def verify(mp4, events, mode):
    meta = streams(mp4)
    video, = [s for s in meta if s['codec_type'] == 'video']
    audio, = [s for s in meta if s['codec_type'] == 'audio']
    if Fraction(video['avg_frame_rate']) != FPS or audio['channels'] != 2:
        raise ValueError('Expected 24 fps video with stereo sound')
    duration = float(video['duration'])
    offset = float(audio.get('start_time', 0)) - float(video.get('start_time', 0))
    y = decode(mp4, 2)
    events = sorted(events, key=start)
    ok = check_order(events, mode)
    peak = float(np.abs(y).max())
    print(f'Video {duration:.3f}s  audio {audio["duration"]}s  peak {db(peak):.2f} dBFS')
    ok &= peak < 1.0 and abs(float(audio['duration'])-duration) <= .025
    mix = np.zeros_like(y)
    clips = []
    for e in events:
        x = reference(e)
        i = round((start(e)-offset)*HZ)
        if i < 0 or i+len(x) > len(y) + 100 or start(e)+len(x)/HZ > duration+.003:
            raise ValueError(f'Effect outside timeline: {e}')
        x = x[:len(y)-i]
        lag = delay_samples(y, x, i)
        pos = min(max(i + lag, 0), len(y) - len(x))
        mix[pos:pos+len(x)] += x
        clips.append((e, pos, x, lag))
    print(' start    source       lag ms  match   gain Δ dB   peak dBFS   RMS dBFS')
    for e, pos, x, lag in clips:
        # Subtract neighbours from the decoded stream for overlapping impacts.
        observed = y[pos:pos+len(x)] - mix[pos:pos+len(x)] + x
        energy = float(np.sum(x*x))
        cross = float(np.sum(x*observed))
        actual = float(np.sum(observed*observed))
        corr = cross / max(math.sqrt(energy * actual), 1e-12)
        loss = db(cross / energy)
        level = db(np.max(np.abs(observed)))
        rms = db(math.sqrt(actual / x.size))
        ms = 1000 * lag / HZ
        passed = abs(ms) <= 16 and corr >= .85 and abs(loss) <= 2 and level > -38 and rms > -55
        print(f"{start(e):7.3f}  {e['key']:11s} {ms:7.2f}  {corr:6.3f}  {loss:9.2f}  "
              f"{level:10.2f}  {rms:9.2f}   {'OK' if passed else 'FAIL'}")
        ok &= passed
    residual = db(np.sqrt(np.mean((mix-y)**2) / np.mean(y**2)))
    ok &= residual < -14
    print(f'Unexplained audio relative to decoded mix: {residual:.2f} dB')
    print('PASS' if ok else 'FAIL', f'({len(clips)} events)')
    return ok


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video', type=Path)
    parser.add_argument('events', type=Path)
    parser.add_argument('--mode', choices=['six', 'ten', 'demo', 'turn'], default='six')
    args = parser.parse_args()
    raise SystemExit(0 if verify(args.video, json.loads(args.events.read_text()), args.mode) else 1)
