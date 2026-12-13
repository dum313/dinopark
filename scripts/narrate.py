"""Render the Russian narration with the stock local voice. No network or voice samples used."""
from pathlib import Path
import torch, json, os, subprocess, sys, numpy as np
base = Path(__file__).resolve().parents[1]
lines=json.loads((base/'src/lines.json').read_text())
model=Path(os.environ.get('SILERO_MODEL',str(Path.home()/'.cache/assistant-tts/v5_6_ru.pt')))
torch.set_num_threads(4)
torch.manual_seed(7)
tts=torch.package.PackageImporter(str(model)).load_pickle("tts_models", "model")
(base/'voice').mkdir(exist_ok=True)
for key, phrase in lines.items():
    if len(sys.argv)>1 and key not in sys.argv[1:]: continue
    # Silero reads «его» inside this name as «ево». Keep г in the spoken form.
    phrase = phrase.replace('стегоз+авр', 'стегаз+авр').replace('Стегоз+авр', 'Стегаз+авр')
    wave=tts.apply_tts(text=phrase,speaker='xenia',sample_rate=48000,put_accent=True,put_yo=True).numpy()
    peak=np.max(np.abs(wave))
    assert 0.001 < peak and np.isfinite(wave).all()
    # Keep a short lead and a quiet tail to preserve soft syllables on mobile devices.
    start,end=np.nonzero(np.abs(wave)>peak*.004)[0][[0,-1]]
    wave=wave[max(0,start-3500):end+9000]
    wave=np.clip(wave*(.85/peak),-1,1).astype('<f4')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-f','f32le','-ar','48000','-ac','1','-i','pipe:0','-af','loudnorm=I=-17:LRA=8:TP=-1.5,aresample=32000','-b:a','80k','-map_metadata','-1',str(base/'voice'/f'{key}.mp3')],input=wave.tobytes(),check=True)
    print(key,round(len(wave)/48000,2),flush=True)
