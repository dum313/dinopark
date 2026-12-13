'use strict';
// All clips are embedded. A fresh source per contact preserves the decay of the other foot.
function makeSoundStage(){
 const cache=new Map(),playing=new Set();
 let ctx,master;
 function warm(){
  if(!ctx){
   try{
    const AC=window.AudioContext||window.webkitAudioContext;
    ctx=new AC({latencyHint:'interactive'});
    master=ctx.createGain();master.gain.value=1;master.connect(ctx.destination);
    ['pop','breath','rustle','crunch','hatch','baby',...names.map(id=>'call_'+id),...new Set(Object.values(footSounds).flatMap(row=>row[0]))].forEach(key=>decode(key));
   }catch{ctx=null;return}
  }
  if(ctx.state!=='running')ctx.resume().catch(()=>{});
 }
 function decode(key){
  if(!cache.has(key)){
   const b=atob(voices[key]),buf=new Uint8Array(b.length);
   for(let i=0;i<b.length;i++)buf[i]=b.charCodeAt(i);
   cache.set(key,ctx.decodeAudioData(buf.buffer).catch(()=>null));
  }
  return cache.get(key)
 }
 function stop(group){
  for(const p of [...playing]){
   if(group&&group!==p.group)continue;
   playing.delete(p);
   if(p.audio){clearTimeout(p.timeout);p.audio.pause()}
   if(p.source){
    const t=ctx.currentTime;p.level.gain.cancelScheduledValues(t);
    p.level.gain.setTargetAtTime(0,t,.009);p.source.stop(t+.045);
   }
  }
 }
 function trigger(key,gain,rate=1,delay=0,pan=0,group='animal'){
  if(muted||paused||!voices[key])return;
  warm();
  window.onParkSound?.(key,gain,rate,delay,pan);
  const p={group};playing.add(p);
  const release=()=>playing.delete(p);
  function simple(){
   if(!playing.has(p)||paused||muted)return release();
   const a=p.audio=new Audio(clip(key));a.volume=gain;a.playbackRate=rate;a.preservesPitch=false;
   a.onended=release;
   const start=()=>a.play().catch(release);
   if(delay>0)p.timeout=setTimeout(start,delay*1000);else start();
  }
  if(!ctx){simple();return}
  const target=ctx.currentTime+delay;
  decode(key).then(data=>{
    if(!playing.has(p)||paused||muted)return release();
    if(!data||ctx.state==='closed')return simple();
    const src=p.source=ctx.createBufferSource();src.buffer=data;src.playbackRate.value=rate;
    const amp=p.level=ctx.createGain();amp.gain.value=gain;
    src.connect(amp);
    if(ctx.createStereoPanner&&pan!==0){
      const stereo=ctx.createStereoPanner();stereo.pan.value=pan;
      amp.connect(stereo);stereo.connect(master)
    }else amp.connect(master);
    src.onended=release;src.start(Math.max(ctx.currentTime,target));
  });
 }
 return {warm,trigger,stop,status:()=>({state:ctx?.state,count:playing.size})};
}
const callSeconds={rex:3.65,tri:2.87,steg:2.83,brach:3.96,anky:2.64,para:3.34};
const callLevels={rex:.84,tri:.72,steg:.7,brach:.89,anky:.72,para:.79};
for(const [id,[seconds,volume]] of Object.entries(extraCalls)){callSeconds[id]=seconds;callLevels[id]=volume}
// Measured instants of contact in the short pre-rendered, 20 fps WebP clips.
const contacts={
 spino:[2400,250,1450],raptor:[1350,500,1200],pachy:[1800,100,1000],diplo:[3300,600,1300,2250,2950],
 rex:[3000,750,2250],tri:[2100,150,600,1200,1650],brach:[3050,500,1150,2050,2700],
 para:[1650,800,1600],steg:[2550,300,850,1600,2150],anky:[2250,200,650,1350,1800]
};
