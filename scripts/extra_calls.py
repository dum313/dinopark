"""Four imagined creature calls. Source files and credits are in sounds/SOURCES.md.
Uses only the existing local non-musical animal recordings and game effects.
"""
from functools import lru_cache
from pathlib import Path
import json
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EFFECTS = ROOT / 'effects'
SOURCES = ROOT / 'sounds' / 'sources'
SR = 44100
EXTRA_CALLS = {'spino': [3.50, .80], 'raptor': [2.20, .66],
               'diplo': [3.80, .85], 'pachy': [2.60, .72]}
FILES = {
    'gator': 'Alligatorbellow1.ogg', 'bellow': '27alligator2bellow.ogg',
    'elk': 'Elkbellow.ogg', 'elephant': 'Elephant_voice_-_trumpeting.ogg',
    'lion': 'Lion_raring-sound1TamilNadu178.ogg', 'bison': 'Bison.ogg',
    'cave': 'caveboytup-t-rex-calls.mp3', 'deep': 'trazzz123-monster-roar.wav',
    'rasp': 'alessandrobraz-dino-727775.mp3', 'air': 'helenkiller666-roar-540500.mp3'
}


def n(seconds):
    return round(seconds * SR)


def norm(x):
    return x / (1.e-10 + np.max(np.abs(x)))


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    mask = (1 - np.exp(-(f / lo) ** 4)) * np.exp(-(f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * mask, n=len(x))


@lru_cache(None)
def read(name):
    path = SOURCES / FILES[name] if name in FILES else EFFECTS / (name + '.mp3')
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                   '-ar', str(SR), '-ac', '1', '-f', 'f32le', 'pipe:1'])
    return np.frombuffer(raw, '<f4').astype(float)


def voice(key):
    length, gain = EXTRA_CALLS[key]
    x = np.zeros(n(length))

    def lay(at, level, source, start, end, rate, lo, hi, bend=0, rise=.034, tail=.09):
        # Bend the airflow continuously, retaining the irregular syllables.
        clip = read(source)[n(start):n(end)]
        u = np.linspace(0, 1, round(len(clip) / rate))
        sound = np.interp((u + bend * u * (1-u)) * (len(clip)-1), np.arange(len(clip)), clip)
        sound = band(sound, lo, hi)
        t = np.arange(len(sound)) / SR
        sound *= np.clip(t / rise, 0, 1) * np.clip((t[-1] - t) / tail, 0, 1)
        i = n(at)
        length = min(len(x) - i, len(sound))
        x[i:i+length] += level * norm(sound)[:length]

    if key == 'spino':
        # A wet, bubbling crocodilian throat opens into a rough exhale.
        lay(.00,.29,'breath',.02,.75,1.16,164,4100)
        lay(.08,.62,'cave',5.29,8.26,1.10,61,1250,.11,.12,.26)
        lay(.17,1.00,'gator',1.13,3.55,.89,89,1620,.17,.13,.26)
        lay(.21,.52,'air',.1,3.98,1.32,320,2860,.18,.31,.53)
        lay(.31,.56,'lion',5.19,7.16,.79,130,2250,.20,.21,.25)
        lay(.75,.71,'rasp',.12,1.85,.87,170,2360,-.16,.15,.19)
        lay(1.24,.63,'bellow',.94,2.62,.96,77,1200,.09,.09,.27)
        lay(2.28,.43,'breath',.1,1.16,1.04,158,2260,.14,.14,.18)
    elif key == 'raptor':
        # Chattering short rakes of breath interspersed with alert, birdlike cries.
        lay(.01,.27,'breath',.0,.78,1.81,359,4120)
        lay(.045,.52,'cave',2.43,3.21,2.04,326,3630,.17)
        lay(.055,.57,'elephant',.115,.659,1.52,320,4320,.27)
        lay(.055,.32,'gator',3.19,3.88,1.45,1200,5900,.15)
        lay(.473,.70,'cave',2.45,3.18,2.53,430,4500,.19,.015,.076)
        lay(.49,.40,'elephant',.21,.58,1.7,486,4330,.10,.018,.05)
        lay(.89,.36,'air',.02,1.98,2.03,446,3550,.07)
        lay(.95,.71,'elk',1.82,3.05,1.58,270,4100,.27,.103,.14)
        lay(1.07,.37,'elephant',.15,.967,1.36,488,3500,.21,.043,.086)
        lay(1.10,.59,'rasp',.19,2.06,2.68,270,3450,.12)
        lay(1.61,.19,'breath',.08,.84,1.69,330,2650)
    elif key == 'diplo':
        # One long, rounded chest call with a slow change in the nasal resonances.
        lay(.01,.25,'breath',.01,.91,.96,73,1520)
        lay(.032,.74,'deep',.04,4.28,1.29,62,930,-.12,.23,.55)
        lay(.13,.64,'cave',15.35,18.78,1.09,92,1350,-.08,.41,.63)
        lay(.23,.94,'elk',.0,1.24,.41,139,1060,.21,.4,.74)
        lay(.42,.40,'bellow',8.67,10.4,.74,87,890,.24,.18,.36)
        lay(1.75,.44,'cave',19.51,21.95,1.49,140,1430,.31,.42,.47)
        lay(2.56,.32,'breath',.02,1.12,.99,96,1250,.09,.15,.31)
    else:
        # Short and blunt. A questioning bark and a double answering snort.
        lay(.00,.32,'breath',.01,.61,1.32,183,2570)
        lay(.03,.79,'cave',2.36,3.48,1.35,130,1920,-.13,.041,.132)
        lay(.10,.74,'bison',2.70,3.45,1.25,181,2160,.13,.061,.13)
        lay(.15,.54,'bellow',.93,2.32,1.80,150,1700,.15,.036,.20)
        lay(.83,.23,'breath',.1,.75,1.65,226,2400)
        lay(1.02,.75,'cave',2.39,3.22,1.6,182,2350,.04)
        lay(1.07,.61,'bison',2.72,3.31,1.23,220,2320,.26,.039,.081)
        lay(1.51,.64,'cave',2.47,3.47,1.49,135,2060,.13)
        lay(1.57,.76,'bison',.055,.82,1.23,127,2100,.29,.048,.12)
        lay(1.94,.24,'breath',.07,.93,1.5,130,1770)
    # Natural early reflections, with enough presence for a phone speaker.
    wet = {'spino':.17, 'raptor':.12, 'diplo':.26, 'pachy':.115}[key]
    rng = np.random.default_rng(14 + list(EXTRA_CALLS).index(key))
    x += .41 * band(x, 220, 1240)
    x = np.tanh(norm(x) * (1.77 if key=='raptor' else 2.10))
    t = np.arange(n(.44)) / SR
    ir = band(rng.normal(size=len(t)), 128, 2300) * np.exp(-t * 10) * (t > .039)
    ir /= np.linalg.norm(ir)
    ir[n(.075)] += .48
    ir[n(.12)] += .26
    size = len(x)+len(ir)
    echo = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), n=size)[:len(x)]
    x += wet * echo * x.std()/echo.std()
    x[:n(.012)] *= np.linspace(0,1,n(.012))
    x[-n(.19):] *= np.linspace(1,0,n(.19))
    return norm(x) * 10**(-2.82/20)


def render():
    envelopes = {}
    for key, (duration, gain) in EXTRA_CALLS.items():
        name = 'call_' + key
        path = EFFECTS / (name + '.mp3')
        x = voice(key)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ar', str(SR), '-ac', '1',
                        '-f', 'f32le', '-i', 'pipe:0', '-map_metadata', '-1', '-b:a', '128k', str(path)],
                       check=True, input=x.astype('<f4').tobytes())
        y = read(name)
        assert len(y)==n(duration) and np.isfinite(y).all() and np.abs(y).max()<.94
        # Same timing and smoothing as the original six calls.
        rms = [np.sqrt(np.mean(y[n(max(0, k/40-.045)):n(k/40+.045)]**2))
               for k in range(int(duration*40)+1)]
        curve = np.convolve(rms, np.hanning(9)/4, 'same')
        envelopes[key] = np.rint(255*(curve / curve.max())**.78).astype(int).tolist()
        print(key, duration, 's, peak/RMS/phone RMS dBFS',
              *np.round(20*np.log10([np.abs(y).max(), y.std(), band(y,245,5900).std()]),1))
    (ROOT / 'sounds/extra_envelopes.json').write_text(json.dumps(envelopes, separators=(',', ':')))


if __name__ == '__main__':
    render()
