"""Render non-musical game sounds from noise. Needs NumPy and FFmpeg only."""
from pathlib import Path
import subprocess

import numpy as np


RATE = 48000
OUT = Path(__file__).resolve().parents[1] / "effects"


def clock(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def noise(rng, time, low, high):
    """Broad-band air, surface and impact textures, with soft spectral edges."""
    freq = np.fft.rfftfreq(time.size, 1 / RATE)
    source = np.fft.rfft(rng.normal(size=time.size))
    band = (1 - np.exp(-((freq / low) ** 4))) * np.exp(-((freq / high) ** 4))
    raw = np.fft.irfft(source * band, n=time.size)
    return raw / raw.std()


def hit(time, start, attack, decay):
    delta = np.maximum(0, time - start)
    return (1 - np.exp(-delta / attack)) * np.exp(-delta / decay)


def step():
    rng = np.random.default_rng(707)
    t = clock(.46)
    # The weight settles just after the first contact with loose soil.
    wave = .36 * noise(rng, t, 140, 480) * hit(t, .008, .002, .038)
    wave += noise(rng, t, 48, 138) * hit(t, .019, .005, .082)
    wave += .35 * noise(rng, t, 100, 240) * hit(t, .071, .007, .077)
    wave += .09 * noise(rng, t, 540, 2300) * hit(t, .002, .004, .077)
    grit = noise(rng, t, 880, 4800)
    for delay in rng.uniform(.011, .21, 28):
        wave += .05 * grit * hit(t, delay, .0004, .003) * np.exp(-delay / .17)
    return wave


def breath():
    rng = np.random.default_rng(147)
    t = clock(1.2)
    # A low nasal puff opens into a slower, softer stream of air.
    throat = noise(rng, t, 95, 190) + .38 * noise(rng, t, 270, 470)
    nostrils = noise(rng, t, 650, 1040) + .42 * noise(rng, t, 1460, 4200)
    pulse = np.clip(1 + .33 * noise(rng, t, 12, 26), .21, 1.45)
    puff = hit(t, .008, .052, .13) + .54 * hit(t, .23, .031, .16)
    air = hit(t, .24, .14, .34)
    wave = throat * (.64 * puff + .15 * air) * pulse
    wave += .59 * nostrils * (.47 * puff + .64 * air)
    tail = np.clip((1.19 - t) / .46, 0, 1)
    return wave * tail ** 2


def crunch():
    rng = np.random.default_rng(224)
    t = clock(.59)
    # A bundle of fine veins snaps unevenly while the leaf folds.
    fibre = noise(rng, t, 1070, 6500)
    stem = noise(rng, t, 235, 1810)
    rustle = .3 * hit(t, .003, .023, .085) + .21 * hit(t, .123, .035, .102)
    wave = rustle * (fibre + .71 * stem)
    for delay in rng.uniform(.018, .47, 82):
        amp = rng.uniform(.11, .8) * np.exp(-delay / .28)
        wave += amp * fibre * hit(t, delay, .0002, rng.uniform(.001, .006))
    for delay, strength in [(.047, .9), (.078, .58), (.178, .8), (.259, .41)]:
        wave += strength * stem * hit(t, delay, .0008, .012)
    return wave


def pop():
    rng = np.random.default_rng(755)
    t = clock(.14)
    # A tiny pocket of air shrinks and breaks with a dry click.
    air = noise(rng, t, 298, 444)
    bubble = np.interp(t + 16 * t ** 2, t, air, right=0)
    wave = bubble * hit(t, .003, .0018, .012)
    wave += .13 * noise(rng, t, 950, 3200) * hit(t, .003, .00045, .005)
    return wave


def save(name, wave):
    # Compensate for lossy coding by measuring the decoded sample peak.
    path = OUT / f"{name}.mp3"
    wave[-480:] *= np.linspace(1, 0, 480)
    target = 10 ** (-3 / 20)
    peak = np.abs(wave).max()
    for _ in range(8):
        wave *= target / peak
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE),
               "-ac", "1", "-i", "pipe:0", "-b:a", "160k", str(path)]
        subprocess.run(cmd, input=wave.astype("<f4").tobytes(), check=True)
        decoded = subprocess.check_output(["ffmpeg", "-v", "error", "-i", str(path),
                                           "-f", "f32le", "pipe:1"])
        samples = np.frombuffer(decoded, dtype="<f4")
        assert samples.size == wave.size and np.isfinite(samples).all()
        peak = np.abs(samples).max()
        db = 20 * np.log10(peak)
        if abs(db + 3) < .06:
            break
    else:
        raise ValueError(f"{name} peak outside tolerance: {db:.2f} dBFS")
    rms = 10 * np.log10(np.mean(samples ** 2))
    print(f"{path.name}   {samples.size/RATE:.3f}s  peak {db:.2f} dBFS  RMS {rms:.1f} dBFS")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for render in (step, breath, crunch, pop):
        save(render.__name__, render())
