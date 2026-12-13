"""Build the English narration locally with Piper and FFmpeg.

Use Python with piper-tts 1.8.0 and NumPy. Download en_US-ljspeech-high.onnx
and en_US-ljspeech-high.onnx.json from the Piper Voices repository at
https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/ljspeech/high
and set PIPER_EN_MODEL to the local .onnx file. No model or synthesis
runtime is shipped in the game. Optional arguments are individual line IDs.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

import numpy as np
from piper import PiperVoice, SynthesisConfig

ROOT = Path(__file__).resolve().parents[1]
MODEL = Path(os.environ.get('PIPER_EN_MODEL', ROOT / 'build/v2/piper/en_US-ljspeech-high.onnx'))
DEST = ROOT / 'voice-en'
SHA256 = '5d4f08ba6a2a48c44592eed3ce56bf85e9de3dd4e20df90541ae68a8310c029a'
# Keep the scientific spellings on screen. Give the voice the intended vowels
# and syllable stress for names it would otherwise guess incorrectly.
SAY = {
    'Spinosaurus': 'spˌaɪnəsˈɔːɹəs',
    'Diplodocus': 'dˌɪpləʊdˈɒkəs',
    'Parasaurolophus': 'pˌaɹəsɔːɹˈɒləfəs',
    'Brachiosaurus': 'bɹˌakɪəsˈɔːɹəs',
    'Dino': 'dˈaɪnəʊ',
    'Triceratops': 'tɹˌaɪsˈɛɹətˌɒps',
}


def render(voice, key, words):
    sr = voice.config.sample_rate
    phrase = words.replace('T. rex', 'Tee Rex')
    # Preserve sentence punctuation when replacing a name. Passing eSpeak a
    # fragment starting with '!' would make it say the word 'exclamation'.
    sentences = [''.join(part) for part in voice.phonemize(phrase)]
    for name, phonemes in SAY.items():
        if name in phrase:
            original = ''.join(voice.phonemize(name)[0])
            sentences = [part.replace(original, phonemes) for part in sentences]
    # The spoken clue is the only way for a non-reader to solve this round.
    # Give the listener a little more time to follow the words.
    pace = 1.26 if key.endswith('_q') else 1.02
    settings = SynthesisConfig(length_scale=pace, noise_scale=.55, noise_w_scale=.29)
    blocks = []
    for sentence in sentences:
        part = next(voice.synthesize("[[" + sentence + "]]", syn_config=settings))
        signal = part.audio_float_array
        peak = np.max(np.abs(signal))
        if peak < .01 or not np.isfinite(signal).all():
            raise ValueError(key)
        start, end = np.where(np.abs(signal) > peak * .002)[0][[0, -1]]
        # Preserve unvoiced consonants at both ends. Leave breathing room
        # between sentences but no long pause when the child taps a button.
        if blocks:
            blocks.append(np.zeros(round(sr * .11)))
        blocks.append(signal[max(0, start-round(sr*.075)):end+round(sr*.12)])
    if not blocks:
        raise ValueError('Empty line ' + key)
    wave = np.concatenate(blocks + [np.zeros(round(sr*.08))]).astype('<f4')
    subprocess.run([
        'ffmpeg', '-loglevel', 'error', '-y', '-f', 'f32le', '-ar', str(sr),
        '-ac', '1', '-i', 'pipe:0', '-af', 'loudnorm=I=-17:LRA=8:TP=-1.5,aresample=32000',
        '-b:a', '80k', '-map_metadata', '-1', str(DEST/(key+'.mp3'))
    ], input=wave.tobytes(), check=True)
    print(key, round(len(wave)/sr, 2), flush=True)


if __name__ == '__main__':
    lines = json.loads((ROOT / 'src/lines.en.json').read_text(encoding='utf-8'))
    if lines.keys() != json.loads((ROOT / 'src/lines.json').read_text(encoding='utf-8')).keys():
        raise ValueError('The English and Russian line IDs do not match.')
    if hashlib.sha256(MODEL.read_bytes()).hexdigest() != SHA256:
        raise ValueError('Unexpected en_US-ljspeech-high model checksum.')
    voice = PiperVoice.load(MODEL)
    DEST.mkdir(exist_ok=True)
    for name in (sys.argv[1:] or lines):
        render(voice, name, lines[name])
