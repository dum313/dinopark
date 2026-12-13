"""Sound design from nonmusical, freely reusable animal calls and foley.
No music or external services. Sources and licence notes in sounds/SOURCES.md."""
from pathlib import Path
import subprocess, functools, sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
RAW=ROOT/'sounds'/'sources'
OUT=ROOT/'effects'
R=44100
rng=np.random.default_rng(461)
paths={'rasp':'alessandrobraz-dino-727775.mp3','grit':'helenkiller666-roar-540500.mp3','alligator':'27alligator2bellow.ogg','gator':'Alligatorbellow1.ogg','lion':'Lion_raring-sound1TamilNadu178.ogg','elephant':'Elephant_voice_-_trumpeting.ogg','bison':'Bison.ogg','elk':'Elkbellow.ogg','cave':'caveboytup-t-rex-calls.mp3','foot':'yoyamen1212-stomp-812538.mp3','deep':'trazzz123-monster-roar.wav'}
def n(t):return round(R*t)
def norm(x):return x/(np.max(np.abs(x))+1e-9)
def shape(x,low=40,high=5000,mids=1):
    size=len(x)
    f=np.fft.rfftfreq(size,1/R)
    mask=(1-np.exp(-(f/low)**4))*np.exp(-(f/high)**4)
    mask*=1+(mids-1)*np.exp(-((f-460)/395)**2)
    return np.fft.irfft(np.fft.rfft(x)*mask,n=size)
@functools.lru_cache(None)
def read(k):
    p=RAW/paths[k] if k in paths else OUT/(k+'.mp3')
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-ac','1','-ar',str(R),'-f','f32le','-']),'<f4').astype(float)
def fragment(k,start,end,speed=1,lo=42,hi=7000,attack=.026,release=.11,bend=0):
    a=read(k)[n(start):n(end)]
    u=np.linspace(0,1,round(len(a)/speed))
    # Continuous change of speed through an exhalation.
    idx=(u+bend*u*(1-u))*(len(a)-1)
    y=shape(np.interp(idx,np.arange(len(a)),a),lo,hi)
    t=np.arange(len(y))/R
    y*=np.clip(t/attack,0,1)*np.clip((t[-1]-t)/release,0,1)
    return norm(y)
def lay(dest,at,vol,*args,**kwargs):
    y=fragment(*args,**kwargs)
    start=n(at);length=min(len(y),len(dest)-start)
    dest[start:start+length]+=y[:length]*vol
def scene(dur):return np.zeros(n(dur))
def save(k,x,room=.13,tone=1.22,drive=1.85,peak=-3):
    x=norm(shape(x,41,7800,tone))
    x=np.tanh(drive*x)
    # A quiet, diffuse reflection from the trees, with an unobstructed direct sound.
    ir=np.zeros(n(.44))
    ir[n(.043)]=.49; ir[n(.089)]=.31;ir[n(.17)]=.16
    t=np.arange(ir.size)/R
    haze=shape(rng.normal(size=ir.size),150,4300)*np.exp(-t*11)*(t>.035)
    ir+=.78*haze/np.linalg.norm(haze)
    z=len(ir)+len(x)
    x+=room*np.fft.irfft(np.fft.rfft(x,z)*np.fft.rfft(ir,z),n=z)[:len(x)]
    x[-n(.083):]*=np.linspace(1,0,n(.083))
    x=norm(x)*10**(peak/20)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ar',str(R),'-f','f32le','-ac','1','-i','pipe:0','-b:a','128k','-map_metadata','-1',str(OUT/(k+'.mp3'))],input=x.astype('<f4').tobytes(),check=True)
    print(k,round(len(x)/R,3),'peak/rms db',round(20*np.log10(max(abs(x))),1),round(20*np.log10(x.std()),1))
# Rex: inhalation, rough upper throat, chest bellow and a quieter breath.
x=scene(3.65)
lay(x,.0,.23,'breath',0,.61,1.18,120,2600,release=.18)
lay(x,.075,.85,'cave',4.38,8.55,1.34,46,920,attack=.245,release=.62)
lay(x,.27,.53,'lion',.417,2.55,.702,52,2250,attack=.13,release=.53,bend=.195)
lay(x,.32,.65,'cave',37.61,40.12,.94,66,3300,attack=.22,release=.71,bend=.17)
lay(x,.36,.55,'lion',5.38,6.9,.69,96,3140,attack=.33,release=.53,bend=.15)
lay(x,.27,.38,'deep',.11,3.25,1.01,53,770,release=.49)
lay(x,.245,1.13,'rasp',.062,2.5,.805,90,4700,attack=.14,release=.64,bend=.09)
lay(x,.21,.94,'grit',.38,3.97,1.21,53,2600,attack=.31,release=.57,bend=.11)
lay(x,1.39,.78,'alligator',.96,2.58,1.04,63,1550,release=.18)
lay(x,2.51,.23,'breath',.15,1.18,1.17,150,2600)
save('call_rex',x,room=.23,tone=1.32,drive=2.3)
# Horned dinosaur: a brassy, double nasal snort.
x=scene(2.87)
lay(x,0,.23,'breath',.15,.84,.91)
lay(x,.1,.9,'bison',0,1.12,.80,84,1900,release=.26,bend=.17)
lay(x,.16,.51,'elephant',.1,.87,.56,100,1800,release=.28,bend=.14)
lay(x,.06,.43,'cave',.13,1.55,1.03,72,950)
lay(x,1.42,.68,'bison',1.52,2.33,.92,84,1600,release=.21)
lay(x,1.437,.38,'elephant',.49,.99,.55,126,1550,release=.23)
lay(x,1.38,.48,'alligator',.96,2.61,1.27,65,1450,bend=.13)
save('call_tri',x,.16,1.13,1.87)
# Stegosaurus: rounded rolling call.
x=scene(2.83)
lay(x,.0,.27,'breath',.08,.68,.87)
lay(x,.09,.92,'cave',19.48,21.96,1.17,75,2150,bend=.1)
lay(x,.24,.57,'alligator',.99,2.65,.95,54,1600,bend=.17)
lay(x,.73,.26,'gator',1.26,3.39,1.24,62,680,release=.25)
lay(x,1.68,.24,'breath',.09,1.08,1.09)
save('call_steg',x,.125,1.25,1.92)
# Brachiosaurus: a long, spacious, distant call with a low end.
x=scene(3.96)
lay(x,.0,.29,'breath',0,.82,.93)
lay(x,.1,.64,'cave',15.64,18.72,.94,60,1100,release=.25,bend=.05)
lay(x,.24,.65,'cave',26.38,30.73,1.29,68,920,attack=.4,release=.99,bend=.12)
lay(x,.08,.27,'deep',.2,4.08,1.07,50,680,release=.44)
lay(x,1.13,.26,'elk',1.93,3.11,.5,151,1120,release=.52)
save('call_brach',x,.31,1.24,1.49)
# Ankylosaurus: two short, gravelly grunts.
x=scene(2.64)
lay(x,0,.36,'breath',.02,.71,.98)
lay(x,.03,.86,'alligator',4.76,6.36,1.48,60,1200)
lay(x,.04,.55,'cave',2.32,3.48,1.08,53,1900)
lay(x,1.14,.83,'alligator',.99,2.58,1.26,54,1480,bend=.09)
lay(x,1.13,.69,'cave',.17,1.67,1.2,76,2000)
save('call_anky',x,.11,1.48,1.9)
# Parasaurolophus: resonant air call with a second, weaker echo.
x=scene(3.34)
lay(x,.0,.19,'breath',0,.86,1.3)
lay(x,.12,.68,'elephant',.05,1.24,.433,63,2040,attack=.085,release=.23,bend=.075)
lay(x,.21,.67,'elk',.12,2.02,.717,85,1740,attack=.2,release=.36,bend=.09)
lay(x,.08,.83,'cave',22.91,25.42,.92,76,980,bend=.053)
lay(x,.49,.24,'elephant',.16,.97,.36,98,1180,release=.58)
save('call_para',x,.27,1.16,1.78)
# Steps, each impact centered at 60 ms. Direct grit plus a differently weighted body hit.
for j,(start,end,f,m,amp) in enumerate([(.09,.76,'stomp',.117,.74),(.765,1.54,'stomp2',.105,.69),(1.59,2.87,'stomp3',.07,.55)]):
    x=scene([.82,.97,.74][j])
    lay(x,.0,1.,'foot',start,end,1,47,4350,attack=.006,release=.15)
    lay(x,.0,amp,f,m-.06,1.08,1,60,6300,attack=.008)
    lay(x,.05,.105,'rustle',.22,.78,1.18,750,6400)
    save('land'+str(j),x,.125,1.24,1.58,-2.35)

# RMS profile at 40 Hz. The 3D animal moves with this exact recording.
import json
out={}
for species in ('rex','tri','steg','brach','anky','para'):
    y=read('call_'+species)
    env=np.array([np.sqrt(np.mean(y[n(max(0,k/40-.045)):n(k/40+.045)]**2)) for k in range(int(len(y)/R*40)+1)])
    env=np.convolve(env,np.hanning(9)/4,'same')
    out[species]=np.clip((env/env.max())**.78*255,0,255).round().astype(int).tolist()
(ROOT/'sounds'/'envelopes.json').write_text(json.dumps(out,separators=(',',':')))
