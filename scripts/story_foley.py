"""Short procedural nature effects. No samples or external sound libraries."""
from pathlib import Path
import subprocess
import sys

import numpy as np

RATE = 48000
OUT = Path(__file__).resolve().parents[1] / 'effects'


def time(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def band(signal, low, high):
    """Filter a noise or contact source into the desired resonance range."""
    f = np.fft.rfftfreq(signal.size, 1 / RATE)
    shape = (1 - np.exp(-(f / low) ** 4)) * np.exp(-(f / high) ** 4)
    out = np.fft.irfft(np.fft.rfft(signal) * shape, n=signal.size)
    return out / (out.std() + 1.e-12)


def noise(rng, t, lo, hi):
    return band(rng.standard_normal(t.size), lo, hi)


def hit(t, start, attack, decay):
    x = np.maximum(0, t - start)
    return -np.expm1(-x / attack) * np.exp(-x / decay)


def bell(t, position, width):
    return np.exp(-.5 * ((t - position) / width) ** 2)


def scatter(rng, t, centers, jitter, count, decay):
    """Several clumps of short, uneven collisions between individual surfaces."""
    out = np.zeros_like(t)
    for center in centers:
        for at in rng.normal(center, jitter, count):
            if 0 < at < t[-1]:
                length = rng.uniform(.4, 1.8) * decay
                ix = slice(int(at * RATE), int((at + 6 * length) * RATE))
                out[ix] += rng.uniform(.16, 1) ** 2 * hit(t[ix], at, length * .09, length)
    return out


def rustle(rng):
    t = time(1.3)
    # The first fan of fronds is pushed aside, brushes a second and springs back.
    body = np.zeros_like(t)
    for at, spread, level in ((.22, .072, .95), (.41, .055, .54),
                              (.665, .106, .84), (.98, .059, .43), (1.115, .047, .19)):
        env = level * bell(t, at, spread)
        ripples = np.maximum(.08, 1 + .38 * noise(rng, t, 19, 67))
        leaves = noise(rng, t, 840, 3300) + .58 * noise(rng, t, 3500, 7500)
        scrape = scatter(rng, t, [at], spread, 95, .006)
        body += .32 * leaves * ripples * env + .52 * leaves * scrape * level
        body += .41 * noise(rng, t, 180, 880) * env
        body += .26 * noise(rng, t, 130, 405) * bell(t, at + .026, spread * .87)
    # Thin edges chatter as the moisture on adjacent leaves separates.
    body += .48 * noise(rng, t, 2500, 9300) * scatter(rng, t, [.18, .33, .73, .98], .044, 22, .0017)
    return body, .48 * np.tanh((t - .52) * 4), .10


def rumble(rng):
    t = time(1.8)
    # Irregular low glottal closures excite the throat and chest air column.
    drive = np.zeros_like(t)
    at = .028
    while at < 1.63:
        rate = 23 + 23 * np.exp(-((at - .42) / .31) ** 2) + 13 * np.exp(-((at - 1.03) / .23) ** 2)
        dt = rng.uniform(.76, 1.31) / rate
        local = t[int(at * RATE):int((at + dt) * RATE)] - at
        puff = hit(local, 0, .0011, .0042) - .42 * hit(local, .0036, .002, .0062)
        puff += .24 * rng.standard_normal(len(puff)) * hit(local, 0, .0006, .004)
        drive[int(at * RATE):int((at + dt) * RATE)] = puff * rng.uniform(.57, 1.13)
        at += dt
    chest = band(drive, 42, 137)
    throat = band(drive, 142, 316)
    rasp = band(drive, 360, 680)
    purr = .94 * bell(t, .46, .174) + .59 * bell(t, 1.045, .196) + .15 * bell(t, 1.41, .116)
    swell = bell(t, .3, .094) + .57 * bell(t, 1.14, .112)
    voice = .84 * chest + (.42 + .27 * swell) * throat + .155 * rasp
    air = noise(rng, t, 260, 605) + .41 * noise(rng, t, 740, 2100)
    flutter = np.maximum(.05, 1 + .35 * noise(rng, t, 11, 28))
    breath = .31 * air * flutter * (.6 * purr + .52 * bell(t, 1.31, .165) + .28 * bell(t,.135,.058))
    return np.tanh(.46 * (voice * purr + breath)), .015, .145


def hatch(rng):
    t = time(1.1)
    # Fine hairline cracks, a hollow split, then the fragments settling.
    shell = noise(rng, t, 1050, 3300)
    edge = noise(rng, t, 3600, 9400)
    hollow = noise(rng, t, 370, 975)
    wave = np.zeros_like(t)
    for at, amp in ((.075, .36), (.109, .23), (.252, .57), (.281, .48), (.482, .95),
                    (.497, 1.), (.546, .68), (.622, .61), (.77, .43), (.896, .26)):
        wave += amp * (edge + shell) * hit(t, at, .00017, rng.uniform(.0018, .005))
        wave += amp * .76 * hollow * hit(t, at + .002, .0009, .015)
        wave += amp * .55 * shell * scatter(rng, t, [at + .012], .009, 11, .0024)
    wave += .31 * hollow * hit(t, .495, .002, .086)
    wave += .23 * noise(rng, t, 305, 685) * (bell(t, .46, .044) + .78 * bell(t, .68, .039))
    wave += .32 * (shell + .4 * edge) * scatter(rng, t, [.51, .62, .788, .88], .06, 21, .004)
    wave += .11 * noise(rng, t, 700, 4500) * (bell(t, .235, .067) + bell(t, .577, .112))
    return np.tanh(wave * .83), .14 * np.tanh(5 * (t - .5)), .12


def baby(rng):
    t = time(1.1)
    # Two tiny contact calls. A noisy, unsteady air valve closes faster at
    # the start of each squeak, then loses pressure and breaks into breath.
    out = np.zeros_like(t)
    for start, span, rate, level, shape in [
            (.076, .284, 1130, .75, [.76, .89, 1.04, .86, .59, .55]),
            (.462, .475, 850, 1., [.52, 1.09, 1.13, 1.06, .71, .39])]:
        x = (t - start) / span
        profile = np.interp(x, [0, .14, .29, .45, .76, 1], shape)
        flutter = .028 * noise(rng, t, 15, 65) + .071 * noise(rng, t, 67, 460)
        phase = np.cumsum(rate * profile * (1 + flutter)) / RATE
        # Use asymmetric pulses rich in noisy overtones, with no sustained pitch.
        p = phase % 1
        flow = bell(p, .24, .091) - .71 * bell(p, .54, .129)
        rasp = noise(rng, t, 990, 4500)
        squeak = band(flow, 410, 1750) + .31 * band(flow, 1660, 3560) + .275 * rasp
        env = bell(x, .38, .207) * np.clip(x * 9, 0, 1) * np.clip((1 - x) * 4, 0, 1)
        env *= np.clip(.74 + .27 * noise(rng, t, 20, 35), .13, 1.13)
        out += level * (env * squeak + .23 * rasp * hit(x, .2, .125, .36))
        out += level * .19 * noise(rng,t,520,1300)*bell(x,.43,.29)
    return out, -.08, .105


def stomp(rng):
    return footfall(rng, .80, .090, 1.00, 1.00, .03)


def stomp2(rng):
    return footfall(rng, .95, .102, 1.35, .73, -.06)


def stomp3(rng):
    return footfall(rng, .68, .068, .73, 1.15, .06)


def footfall(rng, duration, contact, weight, crunch, pan):
    t = time(duration)
    # Three pads catch first. Their staggered attacks spread the impact.
    speed = 1 / np.sqrt(weight)
    toes = np.zeros_like(t)
    for at, gain in [(-.016, .34), (-.003, .69), (.019, .49)]:
        toes += gain * noise(rng, t, 320 * speed, 850 * speed) * hit(
            t, contact + at * weight, .004, .038 * weight)
    # Weight compresses the soil more slowly than the initial contact.
    # Each band is a separate noise impact, not a pitch-shifted recording.
    push = hit(t, contact, .005, .062 * weight)
    press = hit(t, contact + .015 * weight, .008, .109 * weight)
    settle = hit(t, contact + .048 * weight, .018, .108 * weight)
    deep = .98 * noise(rng, t, 53 * speed, 105 * speed) * press
    pad = .84 * noise(rng, t, 112 * speed, 206 * speed) * push
    core = .91 * noise(rng, t, 189 * speed, 346 * speed) * push
    core += .43 * noise(rng, t, 160 * speed, 428 * speed) * settle
    core += .36 * noise(rng, t, 76, 169) * settle
    core += .15 * noise(rng, t, 389, 827) * settle
    # The ground yields under the foot. A little soft saturation adds
    # short, audible midrange transients on small speakers.
    weight_sound = np.tanh(1.03 * (deep + pad + core + .69 * toes))
    # A brief brush, then dry grass crumples and grit rolls away.
    straw = noise(rng, t, 940, 2700) + .44 * noise(rng, t, 2900, 7400)
    land = [contact + weight * x for x in (.014, .088, .133)]
    debris = [contact + weight * x for x in (.126, .208, .302)]
    grit = .23 * straw * scatter(rng, t, land, .035 * weight, 24, .0046)
    grit += .13 * straw * scatter(rng, t, debris, .052 * weight, 12, .0039)
    grit += .065 * straw * (.44 * bell(t, contact * .7, .023) + bell(t, land[1], .054))
    grit += .105 * noise(rng, t, 465, 1530) * scatter(rng, t, debris, .048, 16, .0058)
    grit *= np.exp(-np.maximum(t - land[1], 0) / (.22 * weight))
    grit *= np.clip(t / contact, 0, 1) ** 2
    grit += .078 * straw * hit(t, contact + .022, .015, .082 * weight)
    grit += .09 * noise(rng, t, 1000, 5200) * scatter(
        rng, t, [contact + .145 * weight, contact + .24 * weight], .052, 22, .0037)
    return np.tanh(weight_sound + grit * crunch), pan, .096 * weight


def space(rng, wave, pan, wet):
    """Keep the direct sound clear with a short, diffuse outdoor reflection."""
    t = time(len(wave) / RATE)
    wave = wave * np.minimum(1, t / .012) * np.minimum(1, (t[-1] - t) / .061)
    channels = []
    for side in (-1, 1):
        r = noise(rng, t, 100, 4800) * hit(t, rng.uniform(.012, .019), .004, .038)
        r /= np.linalg.norm(r)
        n = 2 * len(wave)
        halo = np.fft.irfft(np.fft.rfft(r, n) * np.fft.rfft(wave, n), n)[:len(t)]
        halo *= wave.std() / halo.std()
        channels.append((wave * np.sqrt(1 + side * pan) + wet * halo) * np.clip((t[-1] - t) / .045, 0, 1))
    return np.column_stack(channels)


def save(name, samples):
    path = OUT / f'{name}.mp3'
    peak = np.abs(samples).max()
    for attempt in range(15):
        samples *= (10 ** (-3 / 20) / peak) ** (1.0 if attempt == 0 else .65)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ar', str(RATE), '-ac', '2',
                        '-f', 'f32le', '-i', 'pipe:0', '-b:a', '160k', str(path)],
                       input=samples.astype('<f4').tobytes(), check=True)
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path),
                                       '-f', 'f32le', 'pipe:1'])
        decoded = np.frombuffer(raw, '<f4')
        assert decoded.size == samples.size and np.isfinite(decoded).all()
        peak = np.abs(decoded).max()
        db = 20 * np.log10(peak)
        if abs(db + 3) < .08:
            break
    else:
        raise ValueError(f'{path} peak is {db:.2f} dBFS')
    rms = 10 * np.log10(np.mean(decoded ** 2))
    print(f'{name}   {len(samples) / RATE:.2f} s    peak {db:.2f} dBFS   RMS {rms:.1f} dBFS')


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    for i, render in enumerate((rustle, rumble, hatch, baby, stomp, stomp2, stomp3)):
        if len(sys.argv) == 1 or render.__name__ in sys.argv[1:]:
            rng = np.random.default_rng(2612 + i)
            save(render.__name__, space(rng, *render(rng)))
