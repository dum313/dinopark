"""Render two non-musical foot contacts per animal. All source audio is local.

The raw stomp recording is Yoyamen1212's CC0 Big Monster Stomp (sounds/SOURCES.md).
Other samples are the project's own procedural crunch, rustle and step.
Run with python3 scripts/footsteps.py. No network, player or app launch.
"""
from functools import lru_cache
from pathlib import Path
import json
import subprocess

import numpy as np
if __package__:
    from .extra_calls import EXTRA_CALLS
else:
    from extra_calls import EXTRA_CALLS

ROOT = Path(__file__).resolve().parents[1]
FX = ROOT / 'effects'
QA = ROOT / 'build/v2/foley'
SR = 44100
CONTACT = .072
# Speed, gain, sample length, distance reflection, walk cycle and WebP impacts.
CAST = {
    'rex':   (.98, .87, .88, .14, 3.00, [.750, 2.250]),
    'tri':   (1.04, .72, .61, .10, 2.10, [.150, .600, 1.200, 1.650]),
    'steg':  (.97, .62, .73, .08, 2.55, [.300, .850, 1.600, 2.150]),
    'brach': (.93, .89, 1.1, .21, 3.05, [.500, 1.150, 2.050, 2.700]),
    'anky':  (1.01, .66, .63, .08, 2.25, [.200, .650, 1.350, 1.800]),
    'para':  (1.08, .64, .56, .09, 1.65, [.800, 1.600]),
    'spino': (.96, .79, .93, .12, 2.40, [.250, 1.450]),
    'raptor': (1.07, .59, .43, .065, 1.35, [.500, 1.200]),
    'diplo': (.96, .83, .92, .16, 3.30, [.600, 1.300, 2.250, 2.950]),
    'pachy': (1.04, .68, .64, .09, 1.80, [.000, .900]),
}
RATES = [1.008, .969, .986, 1.023, 1.009, .977]


def sam(sec):
    return round(sec * SR)


def db(level):
    return 20 * np.log10(max(float(level), 1.e-10))


def decode(p):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(p),
                                  '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'])
    return np.frombuffer(raw, '<f4').astype(float)


@lru_cache(None)
def read(key):
    if key == 'stomp':
        return decode(ROOT / 'sounds/sources/yoyamen1212-stomp-812538.mp3')
    return decode(FX / (key + '.mp3'))


def save(p, x):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ar', str(SR), '-ac', '1',
                    '-f', 'f32le', '-i', 'pipe:0', '-map_metadata', '-1', '-b:a', '128k', str(p)],
                   input=x.astype('<f4').tobytes(), check=True)


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    mask = (1 - np.exp(-(f / lo)**4)) * np.exp(-(f / hi)**4)
    return np.fft.irfft(np.fft.rfft(x) * mask, n=len(x))


def envelope(x, width=.012):
    n = sam(width)
    e = np.cumsum(np.pad(np.square(x), (n//2+1, n-n//2)))
    return np.sqrt(np.maximum(0, (e[n:] - e[:-n]) / n))


def shift(x, delta):
    out = np.roll(x, delta)
    if delta > 0:
        out[:delta] = 0
    elif delta < 0:
        out[delta:] = 0
    return out


def contact(key, side):
    """Build the foot, its contact surface and a short outdoor reflection separately."""
    rng = np.random.default_rng(7310 + 12 * list(CAST).index(key) + side)
    U = rng.uniform
    _, _, length, wet, _, _ = CAST[key]
    x = np.zeros(sam(length))
    t = np.arange(len(x)) / SR - CONTACT

    def thud(at, lo, hi, attack, decay, level):
        y = band(rng.normal(size=len(x)), lo, hi)
        u = np.maximum(t - at, 0)
        x[:] += level * y / y.std() * (1 - np.exp(-u / attack)) * np.exp(-u / decay)

    def grain(at, lo, hi, width, amplitude):
        # Short, damped random impulses make each loose particle independent.
        n = sam(width * 7)
        j = sam(at + CONTACT)
        if j < 0 or j + n >= len(x):
            return
        u = np.arange(n) / SR
        y = band(rng.normal(size=n), lo, hi)
        x[j:j+n] += amplitude * y / y.std() * (1 - np.exp(-u / .00045)) * np.exp(-u / width)

    def gravel(times, count, low, high, amp, width):
        for at in times:
            for _ in range(count):
                grain(at + U(-.008, .021), low * U(.7, 1.25), high * U(.8, 1.18),
                      width * U(.48, 1.23), amp * U(.2, 1.))

    def layer(key, source_at, rate, low, high, level, at=0., release=.22):
        y = read(key)
        u = t - at
        scaled = np.interp((source_at + u * rate) * SR, np.arange(len(y)), y, left=0, right=0)
        scaled = band(scaled, low, high)
        scaled *= np.clip((u + .043) / .034, 0, 1) * np.exp(-np.maximum(u, 0) / release)
        x[:] += level * scaled / np.max(np.abs(scaled))

    def earth(hit, rate, lo, hi, level, release):
        # Isolate a single strike in the source even when slowing the foot down.
        src = [.165, .84, 1.699][hit]
        y = read('stomp')
        dest = np.interp((src + t * rate) * SR, np.arange(len(y)), y, left=0, right=0)
        w = np.clip((t + .047) / .038, 0, 1) * np.clip((.48 - t * rate) / .21, 0, 1)
        pulse = band(dest * w, lo, hi) * np.exp(-np.maximum(t, 0) / release)
        x[:] += level * pulse / np.max(np.abs(pulse))

    if key == 'rex':
        # Deep pad, three toes digging in, short rasp as they release.
        earth([0, 1][side], [.91, .97][side], 48, 2700, 1.32, .166)
        thud(-.009, 72, 181, .003, .091, .57)
        thud(-.004, 191, 480, .003, .069, .45)
        gravel([-.022, -.004, .018], 3, 550, 2280, .34, .005)
        thud(.078, 470, 1700, .016, .078, .17)
        gravel([.133, .189], 4, 1020, 4900, .08, .004)
        thud(.057, 45, 140, .028, .143, .21)
        layer('rustle', [.185, .754][side], .83, 410, 2350, .21, at=.12, release=.125)
        gravel([.192,.224,.281], 4, 860, 3260, .061, .0068)
    elif key == 'tri':
        # Firm nails on sun-baked clay. Two edges close on the hollow pad.
        thud(-.014, 128, 294, .004, .068, .56)
        thud(-.011, 285, 635, .0024, .046, .46)
        thud(-.004, 650, 1100, .0015, .014, .31)
        thud([.051, .064][side], 250, 489, .0037, .035, .49)
        grain([.047, .060][side], 740, 1490, .008, .39)
        thud(.017, 72, 159, .007, .059, .41)
        layer('step', .026, U(.92, 1.03), 93, 1250, .61, release=.115)
        gravel([.006, .069], 5, 1310, 5100, .145, .005)
        earth([1, 0][side], [1.21, 1.29][side], 81, 2120, .66, .102)
        thud(.073, 540, 1970, .014, .056, .16)
        gravel([.113, .137, .189], 4, 980, 4510, .069, .0038)
    elif key == 'steg':
        # A soft heel rolls across brittle leaves, followed by the other toes.
        thud(-.012, 125, 307, .006, .071, .65)
        layer('step', .036, [.79, .84][side], 63, 1280, .77, release=.17)
        layer('crunch', .063, [.74, .81][side], 470, 3770, .36, at=.046, release=.254)
        layer('rustle', [.25, .72][side], [.79, .81][side], 630, 4500, .35, at=.186)
        gravel([.021, .102, .166], 5, 840, 3880, .105, .0046)
        thud(.052, 240, 780, .013, .076, .18)
        layer('rustle', [.712, .191][side], .98, 722, 4530, .20, at=-.012)
        thud(.017, 79, 157, .012, .085, .38)
    elif key == 'brach':
        # The broadest sole: soft leading edge, compressed earth, long low wake.
        earth([1, 0][side], [.63, .68][side], 35, 670, 1.36, .17)
        thud(-.016, 69, 149, .007, .144, .42)
        thud(-.014, 181, 329, .005, .112, .52)
        thud(-.001, 292, 648, .003, .074, .36)
        thud(.044, 42, 86, .021, .239, .34)
        thud(.085, 91, 234, .014, .149, .24)
        thud(.139, 265, 562, .023, .111, .154)
        gravel([.015, .094, .143, .216], 4, 630, 2600, .091, .0065)
        layer('rustle', [.218, .77][side], .67, 460, 1876, .183, at=.17)
    elif key == 'anky':
        # Squat, compact impact on gravel. A few pebbles skid and bounce.
        earth([0, 2][side], [1.19, 1.13][side], 89, 1860, .65, .063)
        thud(-.01, 106, 195, .002, .050, .68)
        thud(-.005, 246, 588, .003, .042, .46)
        gravel([-.01, .005, .056], 6, 540, 2490, [.22,.31][side], .0055)
        for at in ([.057, .11, .179], [.072, .128, .197])[side]:
            grain(at, U(685, 950), U(1850, 2900), U(.004, .011), .51 - at)
            grain(at + .008, 401, 790, .009, .32 - at)
        gravel([.090, .154, .214], 5, 1040, 4800, .097, .0055)
        thud(.082, 340, 990, .002, .043, .14)
        thud(.093, 739, 3890, .054, .065, .13)
        gravel([.146,.171,.198,.265], 5, 395, 2100, .08, .0048)
    elif key == 'para':
        # Light, springy three-toed tracks. Fine sand brushes past the foot.
        layer('step', .032, [1.26, 1.15][side], 146, 1460, .86, release=.07)
        thud(-.009, 221, 463, .0036, .036, .58)
        thud(-.008, 405, 935, .003, .024, .39)
        thud(.006, 130, 229, .009, .047, .33)
        gravel([-.013, .014], 4, 1250, 3100, .15, .004)
        thud(.043, 920, 2630, .023, .047, .167)
        thud(.065, 1670, 6140, .022, .066, .091)
        layer('rustle', [.189, .718][side], 1.31, 1210, 6400, .31, at=.106, release=.121)
        gravel([.018, .074, .087, .147], 5, 840, 3145, .092, .006)
        thud(.074, 250, 610, .009, .049, .13)
    elif key == 'spino':
        # A long toe spreads on a wet bank. The splash tails off in droplets.
        earth([1,2][side], [.93,.81][side], 51, 946, .97, .126)
        thud(-.011, 90, 217, .004, .087, .54)
        thud(-.006, 280, 665, .004, .071, .42)
        thud(.005, 636, 1560, .009, .108, .30)
        thud(.066, 1520, 5900, .044, .092, .22)
        thud(.094, 470, 2270, .022, .123, .10)
        for dt in rng.uniform(.044, .392, 118):
            lo = U(820, 3540)
            grain(dt, lo, lo*U(1.07,1.37), U(.0025,.009), .31*np.exp(-dt*4.2))
        for dt in [.156, .195, .272, .349, .430]:
            lo = U(613, 1625)
            grain(dt, lo, lo*1.16, U(.008,.014), .27*np.exp(-dt*2.4))
    elif key == 'raptor':
        # Quick claw tips catch on a thin twig, scrape and lift.
        thud(-.009, 320, 753, .0024, .03, .63)
        thud(-.005, 835, 1590, .002, .019, .36)
        thud(.007, 185, 320, .004, .049, .30)
        grain(-.008, 1720, 2980, .003, .54)
        grain([.029, .037][side], 960, 1990, .005, .45)
        grain([.038, .050][side], 430, 1190, .006, .39)
        layer('crunch', [.087,.177][side], 1.38, 1408, 7600, .57, at=.051, release=.078)
        gravel([.063, .091, .13], 6, 1520, 4600, .124, .002)
    elif key == 'diplo':
        # Wide, low sole, then springy twigs flatten slowly beneath it.
        layer('step', .034, [.54,.64][side], 49, 1200, 1.25, release=.196)
        thud(-.008, 77, 166, .003, .133, .49)
        thud(-.006, 166, 357, .005, .116, .38)
        thud(.076, 87, 203, .018, .085, .31)
        thud(.117, 237, 522, .019, .10, .19)
        layer('crunch', .055, .48, 304, 2400, .36, at=.142, release=.173)
        layer('rustle', [.188,.731][side], .71, 402, 2708, .26, at=.182, release=.18)
        gravel([.017, .094, .173], 3, 571, 2080, .12, .006)
    else:
        # A compact hindfoot bites into crusted soil before the heel rocks.
        thud(-.012, 137, 231, .005, .053, .54)
        thud(-.007, 223, 470, .004, .049, .44)
        thud(-.004, 461, 1250, .003, .022, .53)
        thud(.021, 825, 2710, .008, .047, .14)
        thud([.070,.089][side], 166, 319, .003, .044, .41)
        grain([.088,.102][side], 527, 1100, .010, .31)
        gravel([.087,.119,.162], 5, 930, 2290, .131, .0047)

    # Low and mid frequencies must both survive the fold to a phone speaker.
    x = band(x, 44, 7200)
    x *= np.clip((t + .056) / .041, 0, 1)
    x = np.tanh(x * (2.12 / np.max(np.abs(x))))
    scattered = band(rng.normal(size=len(x)), 148, 3200)
    scattered *= np.exp(-np.maximum(t, 0) * 17) * (t > -.045)
    scattered /= np.linalg.norm(scattered)
    n = 2 * len(x)
    halo = np.fft.irfft(np.fft.rfft(scattered, n) * np.fft.rfft(x, n), n)[:len(x)]
    x += wet * halo * (x.std() / halo.std())
    transient = envelope(x)
    x = shift(x, sam(CONTACT) - int(np.argmax(transient)))
    # A gentle emphasis at contact keeps the leading foot in sync after lossy encoding.
    x *= 1 + .14 * np.exp(-.5 * (t / .009)**2)
    x *= np.clip((t + CONTACT) / .051, 0, 1) ** 1.6 * np.clip((t[-1] - t) / .084, 0, 1)
    return x / np.max(np.abs(x)) * 10**(-2.8/20)


def rate(x, speed):
    return np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)


def render():
    FX.mkdir(exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    config = {}
    clips = {}
    for key, (speed, gain, *_) in CAST.items():
        names = []
        for side in range(2):
            name = f'foot_{key}_{side}'
            path = FX / (name + '.mp3')
            save(path, contact(key, side))
            names.append(name)
            clips[name] = decode(path)
        config[key] = [names, speed, gain]
    js = 'const footSounds={\n' + ',\n'.join(
        '  ' + key + ': ' + json.dumps(row, separators=(',', ':'))
        for key, row in config.items()) + '\n};\n'
    js += 'const extraCalls=' + json.dumps(EXTRA_CALLS, separators=(',', ':')) + ';\n'
    (ROOT / 'src' / 'footsteps.js').write_text(js)
    return clips, config


def audit(clips, config):
    samples = []
    for key, (names, speed, gain) in config.items():
        cycle, short = CAST[key][-2:]
        phases = [.5, 1.] if key=='rex' else [.4,.9] if len(short)==2 else [.11,.4,.61,.9]
        for name in names:
            x = clips[name]
            phone = band(x, 245, 5900)
            impact = np.argmax(envelope(x)) / SR
            assert abs(impact-CONTACT)<.002 and np.isfinite(x).all()
            assert np.max(abs(x))<.85 and db(envelope(phone).max()) > -22
            print(f'{name}: t={impact*1000:.1f} ms, peak={db(abs(x).max()):.1f}, '
                  f'rms={db(x.std()):.1f}, phone={db(phone.std()):.1f}, '
                  f'phone peak RMS={db(envelope(phone).max()):.1f} dBFS')
        for mode, starts in [('3d', [p*cycle for p in phases]), ('lite', short)]:
            y = np.zeros(sam(7.8))
            wind = rate(read('rustle'), .89)
            y[:len(wind)] += wind * .22
            n = 0
            for i in range(6):
                for leg, pos in enumerate(starts):
                    at = i * cycle + pos
                    if at >= (6.49 if mode=='3d' else 6.65):
                        continue
                    clip = rate(clips[names[leg % len(names)]], speed * RATES[n % 6])
                    j = max(0, sam(at - CONTACT))
                    y[j:j+len(clip)] += clip * gain * (.94 if n % 2 else 1)
                    n += 1
            print(f'  {mode} {n} contacts, mono peak {db(abs(y).max()):.2f} dBFS')
            assert np.isfinite(y).all() and np.max(abs(y)) < .95
            save(QA / f'{key}-{mode}.mp3', y)
        for idx, name in enumerate(names):
            a = rate(clips[name], speed * RATES[idx])
            samples.append(a * gain * (.94 if idx else 1))
            samples.append(np.zeros(sam(.26 if idx else .018)))
    sample = np.concatenate(samples)
    save(QA / 'steps.mp3', sample)
    save(QA / 'phone.mp3', band(sample, 245, 6400))


if __name__ == '__main__':
    audit(*render())
