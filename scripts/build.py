from pathlib import Path
import json,base64,subprocess,html,os
base=Path(__file__).resolve().parents[1]
os.chdir(base)
src=base/'src'; build=base/'build';build.mkdir(exist_ok=True)
def encode(p):return base64.b64encode(Path(p).read_bytes()).decode('ascii')
def read(p):return (src/p).read_text()
def files(folder,ext):return {p.stem:encode(p) for p in sorted(Path(folder).glob('*.'+ext)) if ' ' not in p.stem}
def js(key,val):return 'window.'+key+'='+json.dumps(val,ensure_ascii=False,separators=(',',':'))+';\n'
subprocess.run(['node_modules/.bin/esbuild','src/viewer.js','--bundle','--target=chrome90','--minify','--outfile=build/viewer.js'],check=True)
lines={k:v.replace('+','') for k,v in json.loads(read('lines.json')).items()}
voices=files('voice','mp3')|files('effects','mp3')
assert not lines.keys()-voices.keys()
durations={k:round(Path('voice',k+'.mp3').stat().st_size/10000,2) for k in lines}
keys={'rex','tri','brach','steg','para','anky','spino','raptor','diplo','pachy'}
assert all('call_'+key in voices and key+'_seek' in voices and all('foot_'+key+'_'+str(n) in voices for n in (0,1)) for key in keys)
assert {p.stem for p in Path('models/final').glob('*.glb') if ' ' not in p.stem}==keys
assert all((src/'low'/f'{k}-{t}.webp').is_file() for k in keys for t in ('idle','walk','call'))
assert all((src/'stills'/f'{k}-{t}.webp').is_file() for k in keys for t in ('portrait','card'))
motion=json.loads(Path('sounds/envelopes.json').read_text()) | json.loads(Path('sounds/extra_envelopes.json').read_text())
assert set(motion)==keys
assets=js('motion',motion)+js('lines',lines)+js('loops',files('src/low','webp'))+js('durations',durations)+js('voices',voices)+js('stills',files('src/stills','webp'))+js('models',files('models/final','glb'))
en=json.loads(read('lines.en.json'))
english=files('voice-en','mp3')
assert set(en)==set(lines)==set(english)
assets+=js('enLines',en)+js('enVoice',english)+js('enDurations',{k:round(Path('voice-en',k+'.mp3').stat().st_size/10000,2) for k in en})
credits=html.escape(read('credits.txt')+'\n\n'+Path('node_modules/three/LICENSE').read_text()+'\n'+read('OFL.txt'))
css=(read('style.css')+'\n'+read('expedition.css')).replace('__FONT__',encode(src/'nunito.ttf')).replace('__BG__',encode('output/imagegen/clearing.png'))
for site in ('forest','valley','island'):
 css=css.replace('__'+site.upper()+'__',encode('src/places/'+site+'.webp'))
page=read('index.html').replace('__CREDITS__',credits).replace('__ICONS__',read('icons.js')+'\n'+read('park-icons.js')).replace('__CSS__',css).replace('__VIEWER__',(build/'viewer.js').read_text()).replace('__GAME__','\n'.join(read(k+'.js') for k in ('language','footsteps','acoustics','game','expedition'))).replace('__DATA__',assets)
dest=base/'ДиноПарк.html'
dest.write_text(page)
print(dest.name,dest.stat().st_size)
