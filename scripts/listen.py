"""Export the six in-game animal voices at playback levels for quick audition."""
from pathlib import Path
import numpy as np,subprocess
root=Path(__file__).resolve().parents[1]
all_clips=[]
for id,gain in [('rex',.84),('tri',.72),('steg',.70),('brach',.89),('anky',.72),('para',.79)]:
    pcm=subprocess.check_output(['ffmpeg','-v','error','-i',str(root/'effects'/('call_'+id+'.mp3')),'-ar','44100','-ac','1','-f','f32le','-'])
    all_clips.extend([np.frombuffer(pcm,dtype='<f4')*gain,np.zeros(13230)])
target=root/'output/sound/Голоса шести динозавров.mp3';target.parent.mkdir(exist_ok=True,parents=True)
subprocess.run(['ffmpeg','-v','error','-y','-ar','44100','-ac','1','-f','f32le','-i','-','-metadata','title=Тираннозавр, трицератопс, стегозавр, брахиозавр, анкилозавр, паразауролоф','-b:a','160k',str(target)],input=np.concatenate(all_clips).astype('<f4').tobytes(),check=True)
