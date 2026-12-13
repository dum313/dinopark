'use strict';
const $=id=>document.getElementById(id), ui=$('app');
const friends=english?englishNames:{rex:'Тираннозавр',tri:'Трицератопс',steg:'Стегозавр',brach:'Брахиозавр',anky:'Анкилозавр',para:'Паразауролоф',spino:'Спинозавр',raptor:'Велоцираптор',diplo:'Диплодок',pachy:'Пахицефалозавр'};
const names=Object.keys(friends),skies=['#ffbc53','#71d4df','#ff977b','#8abefb','#bddf6e','#f3b2f6','#f89579','#9fddbc','#f2b677','#76c7ef'];
const foodOf=id=>id==='spino'?'fish':['rex','raptor'].includes(id)?'meat':'leaf';
const huntFoods=id=>shuffle([foodOf(id),foodOf(id)==='leaf'?'meat':'leaf']);
let trip=null;
const android=location.href.startsWith('file:///android_asset/');
const art=(id,type='portrait')=>'data:image/webp;base64,'+stills[id+'-'+type];
const clip=k=>'data:audio/mpeg;base64,'+voices[k];
const shuffle=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(1+i));[a[i],a[j]]=[a[j],a[i]]}return a};
const saved=(key,val)=>{try{if(val!==undefined)localStorage.setItem(key,val);return localStorage.getItem(key)}catch{return null}};
document.querySelectorAll('[data-ico]').forEach(el=>el.innerHTML=icon(el.dataset.ico));
const voice=new Audio(),park=makeSoundStage();
let walkTimer,callTimer,clipEpoch=0,lightURL='',stepSerial=0;
const stopAnimal=()=>{
 clearTimeout(callTimer);clearTimeout(walkTimer);clearTimeout(stepNoise);++clipEpoch;
 park.stop('animal');park.stop('feet');
 $('stage').classList.remove('calling');
};
function stopTalking(){
 clearHints();++serial;voice.pause();voice.onended=null;
}
function animalVoice(id,done){
 stopTalking();stopAnimal();pending='call_'+id;
 if(muted||paused)return;
 park.trigger('call_'+id,callLevels[id]);
 if(done)callTimer=setTimeout(done,callSeconds[id]*1000+210);
}
function callDino(greet=false){
 if(mode!=='field')return;
 const id=active;
 animalVoice(id,greet?()=>{if(active===id&&mode==='field')playLine('welcome')}:offerHelp);
 pose('call');
}
function stepLoop(id,epoch){
 const [period,...beats]=contacts[id],start=performance.now();
 let k=0;
 const next=()=>{
  if(epoch!==clipEpoch||mode!=='field'||active!==id||paused||!$('stage').classList.contains('lite'))return;
  const i=k%beats.length,when=start+Math.floor(k/beats.length)*period+beats[i];
  const delay=when-performance.now();
  if(delay>160){stepNoise=setTimeout(next,delay-155);return}
  if(delay>-70)window.onDinoStep(id,i,Math.max(0,delay/1000-.072));
  k++;stepNoise=setTimeout(next,16);
 };
 next();
}
function resetLoop(k){
 const img=$('fallback');img.onload=null;
 if(lightURL){URL.revokeObjectURL(lightURL);lightURL=''}
 const encoded=loops[active+'-'+k];
 if(k==='idle')img.src='data:image/webp;base64,'+encoded;
 else{
  const data=atob(encoded),bytes=new Uint8Array(data.length);
  for(let i=0;i<data.length;i++)bytes[i]=data.charCodeAt(i);
  if(k==='walk'){
   const id=active,epoch=clipEpoch;
   img.onload=()=>{img.onload=null;stepLoop(id,epoch)};
  }
  lightURL=URL.createObjectURL(new Blob([bytes],{type:'image/webp'}));img.src=lightURL;
 }
}

let active='rex',mode='field',last='rex_intro',pending='welcome',muted=false,paused=false,interacted=false;
let serial=0,after=0,advance=0,holding=false,repeatAfterPause=false,view=null;
let round=[],correct=0,misses=0,focusId='',kind='q',question='',guided=0;
const quizMedia=()=>mode==='quiz'||mode==='win';
let lite=false,liteTimer,stepNoise,loopKind='idle',loopStart=0;
const hasLow=(k)=>typeof loops!=='undefined'&&loops[k];
function light(show,k='idle'){
 ++clipEpoch;clearTimeout(stepNoise);
 $('stage').dataset.species=active;
 $('stage').classList.remove('lookcard');
 // Pre-rendered loops have a fixed camera. Keep 3D after a manual turn.
 const use=show&&view?.angle()==null&&!!hasLow(active+'-'+k);
 const need=mode==='field'||mode==='meal';
 if(use){
  resetLoop(k);
  loopKind=k;loopStart=performance.now();
  $('stage').classList.add('lite');
  $('stage').style.setProperty('--pad',({rex:18.3,tri:6.3,brach:10.3,steg:10.8,anky:11.1,para:11.1,raptor:14.1,spino:9.8,diplo:15.8,pachy:10.1}[active])+'%');
  view?.pause(true);
 }else{
  $('stage').classList.remove('lite');
  view?.pause(!need||paused);
 }
}
function idleIn(ms){
 clearTimeout(liteTimer);
 liteTimer=setTimeout(()=>{if(lite)light(true)},ms);
}
window.onLightMode=()=>{
 lite=true;if(!trip?.screen&&view?.angle()==null&&mode==='field'&&!holding&&!document.querySelector('#tools .active'))idleIn(750);
};
window.onSpin=()=>{
 clearTimeout(liteTimer);
 if($('stage').classList.contains('looking')){
   clearTimeout(activeTime);setFocus('');view.pose('idle');
 }
 if($('stage').classList.contains('lite')){
   view.resumeClip(loopKind,(performance.now()-loopStart)/1000);
   light(false);
 }
};
const clearHints=()=>{clearTimeout(after);document.querySelectorAll('.pulse').forEach(e=>e.classList.remove('pulse'))};
function fx(key,gain){park.trigger(key,gain,1,0,0,key==='pop'?'ui':'animal')}
function playLine(key,chain=null){
 clearHints();clearTimeout(walkTimer);clearTimeout(callTimer);park.stop('animal');pending=key;
 const now=++serial;
 voice.pause();voice.onended=null;
 if(muted||paused)return;
 $('live').textContent=lines[key];
 const playNext=()=>{
  if(now!==serial)return;
  if(chain)chain();
  else if(mode==='field')offerHelp();
 };
 voice.src=clip(key);voice.onended=playNext;
 voice.play().catch(()=>{if(now===serial&&mode==='field')$('name').querySelector('i').classList.add('pulse')});
}
function offerHelp(){
 if(muted||paused||mode!=='field'||trip?.screen)return;
 const suggestions=[['mapGuide','adventure'],['showGuide','parade'],['turn','name'],['foodGuide','food'],['stepGuide','walk'],['lookGuide','fact'],['guide','play']];
 if(guided>=suggestions.length)return;
 if(!view&&guided===2)guided++;
 const [key,target]=suggestions[guided];
 after=setTimeout(()=>{
   if(holding||mode!=='field'||paused||muted)return;
   guided++;playLine(key,()=>{clearHints();offerHelp()});
   (target==='name'?$('name').querySelector('i'):$(target)).classList.add('pulse');
 },interacted?7500:12500);
}
function notify(key){last=key;playLine(key)}
function enable(){
 if(!muted)return;
 muted=false;$('sound').innerHTML=icon('sound');$('sound').setAttribute('aria-label',L('Выключить звук','Mute'));
}
function mute(){
 if(muted){enable();if(trip?.screen)return trip.sound();if(mode==='quiz'&&kind==='hear'&&!holding)return repeatQuestion();if(mode==='field'&&pending.startsWith('call_'))return callDino();playLine(quizMedia()?(mode==='win'?'win':question):mode==='meal'?active+'_food':last);return}
 muted=true;stopTalking();stopAnimal();park.stop();
 $('sound').innerHTML=icon('mute');$('sound').setAttribute('aria-label',L('Включить звук','Unmute'));
}
ui.addEventListener('click',e=>{
 interacted=true;park.warm();
 const btn=e.target.closest('button');
 if(btn&&!['stage','roar','walk','sound','name','question'].includes(btn.id))fx('pop',.16);
},true);
const timeOf=key=>durations[key]||3;
const replay=()=>{enable();if(mode==='meal'){playLine(active+'_food');return}stopAnimal();pose('intro');notify(active+'_intro')};
function show(id,ok){$(id).hidden=!ok}
function setMode(m){
 stopAnimal();
 $('stage').classList.remove('looking','lookcard');
 if(m==='quiz'||m==='about'||m==='win'){clearInterval(stepNoise);clearTimeout(liteTimer);clearTimeout(activeTime);view?.pose('idle')}
 mode=m;
 const here=mode==='field'||mode==='meal';
 show('field',here);show('quiz',quizMedia());show('shelf',mode==='field');
 show('trips',mode==='field');show('meal',mode==='meal');show('play',here);show('home',quizMedia());show('byVoice',mode==='quiz');
 show('options',mode==='quiz');show('question',mode==='quiz');show('surprise',m==='win');
 show('info',mode==='about');view?.pause(!here||paused||$('stage').classList.contains('lite'));
 clearHints();clearTimeout(advance);holding=false;
 $('burst').replaceChildren();
 document.querySelectorAll('.active').forEach(e=>e.classList.remove('active'));
}
const setFocus=(e)=>{$('stage').classList.toggle('looking',e==='fact'&&!!view);document.querySelectorAll('#tools button').forEach(el=>el.classList.toggle('active',e===el.id))};
let activeTime,modelTick=0;
function pose(k){
 clearTimeout(activeTime);clearTimeout(liteTimer);
 $('stage').classList.toggle('calling',k==='call');
 setFocus(k==='call'?'roar':k);
 const dur=k==='call'?callSeconds[active]:k==='walk'?6.65:k==='fact'?timeOf(active+'_fact')+.3:k==='intro'?3.75:3.1;
 if(!view||(lite&&view.angle()===null)){
  if(k==='call'&&hasLow(active+'-call')){light(true,'call');idleIn(dur*1000)}
  else if(k==='walk'){light(true,'walk');idleIn(dur*1000)}
  else if(!view){light(true);
   if(k==='fact'){
     $('stage').classList.add('lookcard');
     $('fallback').src=art(active,active==='steg'||active==='anky'?'card':'portrait');
     idleIn(dur*1000);
   }
  }
  else{light(false);idleIn(dur*1000+200)}
 }
 view?.pose(k,dur);
 activeTime=setTimeout(()=>{setFocus('');$('stage').classList.remove('calling')},dur*1000);
}
async function select(id,quiet=false){
 stopAnimal();clearTimeout(activeTime);clearTimeout(liteTimer);
 const old=active;active=id;trip?.place(id);last=active+'_intro';
 if(mode!=='field')setMode('field');
 $('stage').dataset.species=id;
 $('title').textContent=friends[id];$('name').setAttribute('aria-label',L('Повторить рассказ. ','Hear the story again. ')+friends[id]);
 $('stage').setAttribute('aria-label',L('Послушать голос. ','Hear the call. ')+friends[id]);
 $('fallback').onload=null;$('fallback').src=art(id,'card');
 document.querySelectorAll('.portrait').forEach(el=>el.setAttribute('aria-pressed',el.dataset.id===id));
 setFocus('');
 if(!quiet)playLine(last,()=>{if(active===id&&mode==='field')callDino()});
 if(old===id && view?.state()?.id===id&&$('stage').classList.contains('ready')){
   if(!quiet)view.resetRotation();
   if(!quiet&&pending===id+'_intro')pose('intro');else if(lite)light(true);return;
 }
 clearTimeout(liteTimer);clearInterval(stepNoise);
 $('stage').classList.remove('ready','lite','looking');
 const token=++modelTick;
 if(!view){lite=true;light(true);return}
 try{
   if(await view.load(id)&&token===modelTick){
     $('stage').classList.add('ready');
     if(mode==='field'&&pending==='call_'+id)pose('call');
     else if(mode==='field'&&pending===id+'_walk')pose('walk');
     else if(mode==='field'&&pending===id+'_fact')pose('fact');
     else if(!quiet&&pending===id+'_intro')pose('intro');else if(lite)light(true);
   }
 }catch(e){console.error('Модель',id,String(e));lite=true;light(true)}
}
function cycle(n){select(names[(names.indexOf(active)+n+names.length)%names.length])}
$('shelf').innerHTML='<button class="round" id="prev" aria-label="'+L('Предыдущий динозавр','Previous dinosaur')+'">'+icon('back')+'</button>'+names.map((k,i)=>'<button class="portrait" aria-label="'+friends[k]+'" style="--sky:'+skies[i]+'" data-id="'+k+'"><img src="'+art(k)+'" alt=""></button>').join('')+'<button class="round" id="next" aria-label="'+L('Следующий динозавр','Next dinosaur')+'">'+icon('next')+'</button>';
$('shelf').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.id)select(b.dataset.id);else cycle(b.id==='prev'?-1:1);
};
$('stage').onclick=()=>{
 if(trip?.screen)return;
 if(mode==='meal'){playLine(active+'_food');return}
 callDino();
};
$('roar').onclick=()=>{if(mode==='meal')setMode('field');callDino()};
$('name').onclick=()=>trip?.screen?trip.sound():replay();
$('walk').onclick=()=>{
 setMode('field');stopTalking();
 const id=active;
 last=pending=id+'_walk';stepSerial=0;pose('walk');
 park.trigger('rustle',.22,.89);
 walkTimer=setTimeout(()=>{if(!paused&&mode==='field'&&active===id)playLine(id+'_walk')},6980);
};
$('fact').onclick=()=>{setMode('field');pose('fact');notify(active+'_fact')};
window.onDinoStep=(id,leg=0,delay=0)=>{
 if(mode!=='field'||id!==active||paused)return;
 const [palette,speed,vol]=footSounds[id],n=stepSerial++;
 const rate=speed*[1.008,.969,.986,1.023,1.009,.977][n%6];
 const left=(['rex','para','spino','pachy','raptor'].includes(id))?leg===0:leg<2;
 const key=palette[leg%palette.length];
 park.trigger(key,vol*(n%2?.94:1),rate,delay,left?-.18:.18,'feet');
};
function starsAt(x,y,n=12){
 for(let i=0;i<n;i++){
  const t=i/n*2*Math.PI,d=Math.min(innerWidth,innerHeight)*(.11+Math.random()*.22);
  const st=document.createElement('b');st.style.cssText='left:'+x+'px;top:'+y+'px;--x:'+Math.cos(t)*d+'px;--y:'+Math.sin(t)*d+'px;animation-delay:'+Math.random()*.13+'s';
  st.innerHTML=icon('star');$('burst').append(st);setTimeout(()=>st.remove(),1600);
 }
}
function wiggle(el){
 el.classList.remove('oops');void el.offsetWidth;el.classList.add('oops');
}
function feed(){
 if(mode==='meal'){playLine(active+'_food');return}
 setMode('meal');setFocus('food');clearTimeout(liteTimer);if(view)light(false);view?.pose('feed');
 $('treats').innerHTML=huntFoods(active).map(k=>'<button class="round" data-food="'+k+'" aria-label="'+foodName(k)+'">'+foodIcon(k)+'</button>').join('');
 notify(active+'_food');
}
$('food').onclick=feed;
$('treats').onclick=e=>{
 const b=e.target.closest('button');if(!b||holding)return;
 const choice=b.dataset.food,right=foodOf(active);
 if(choice!==right){wiggle(b);$('treats').querySelector('[data-food="'+right+'"]').classList.add('hint');playLine(foodHint(active));return}
 holding=true;
 const r=b.getBoundingClientRect(),target=$('stage').getBoundingClientRect(), [mX,mY]=view?.mouth()||[.75,.5];
 const x=target.left+target.width*mX,y=target.top+target.height*mY;
 const treat=document.createElement('i');treat.className='fly';treat.innerHTML=foodIcon(choice);
 treat.style.cssText='top:'+r.top+'px;left:'+r.left+'px;width:'+r.width+'px;height:'+r.height+'px;--x:'+(x-r.left-r.width*.5)+'px;--y:'+(y-r.top-r.height*.5)+'px';
 $('burst').append(treat);pose('yum');notify(active+'_yum');
 advance=setTimeout(()=>{setMode('field');fx('crunch',.24);starsAt(x,y,6)},710);
};
function leaveMeal(){setMode('field');if(lite)light(true);last=active+'_intro';playLine('cancel')}
$('closeFood').onclick=leaveMeal;
function points(){
 $('stars').innerHTML=round.map((k,i)=>'<i class="'+(i<correct?'earned':'')+'">'+icon('star')+'</i>').join('');
}
function ask(first=false){
 holding=false;misses=0;focusId=round[correct];question=kind==='hear'?'soundGuess':focusId+'_'+kind;
 const choices=shuffle([focusId,...shuffle(names.filter(k=>k!==focusId)).slice(0,2)]);
 $('byVoice').setAttribute('aria-pressed',kind==='hear');
 $('byVoice').setAttribute('aria-label',kind==='hear'?L('Угадывать по приметам','Guess by clue'):L('Угадывать по голосу','Guess the call'));
 $('byVoice').innerHTML=icon(kind==='hear'?'game':'ear');
 $('question').querySelector('span').textContent=lines[question];
 $('options').innerHTML=choices.map(k=>'<button class="answer" data-match="'+k+'" aria-label="'+friends[k]+'" style="--sky:'+skies[names.indexOf(k)]+'"><img src="'+art(k,'card')+'" alt=""></button>').join('');
 points();
 if(kind==='hear')playLine(first?'soundGame':'soundGuess',()=>animalVoice(focusId));
 else if(first)playLine(kind==='q'?'game':'names',()=>playLine(question));else playLine(question);
}
function repeatQuestion(){if(kind==='hear')animalVoice(focusId);else playLine(question)}
$('byVoice').onclick=()=>{
 if(holding)return;
 kind=kind==='hear'?'q':'hear';ask(true);
};
function quiz(){
 setMode('quiz');round=shuffle(names).slice(0,6);correct=0;kind=saved('next-kind')==='find'?'find':'q';ask(true);
}
function finish(){
 setMode('win');points();saved('next-kind',kind==='q'?'find':'q');
 $('baby').src=art('brach','portrait');
 playLine('win');park.trigger('hatch',.32,1,.25);park.trigger('baby',.3,1,1.18);
 advance=setTimeout(()=>{starsAt(innerWidth*.5,innerHeight*.4,25);fx('pop',.26)},1030);
}
$('options').onclick=e=>{
 const b=e.target.closest('button');if(!b||holding||mode!=='quiz')return;
 if(b.dataset.match!==focusId){
   misses++;wiggle(b);
   if(misses>1){$('options').querySelector('[data-match="'+focusId+'"]').classList.add('hint');playLine('hint')}
   else playLine(kind==='hear'?'soundAgain':'miss',repeatQuestion);
   return;
 }
 holding=true;correct++;points();
 b.classList.remove('hint');b.classList.add('got');
 const r=b.getBoundingClientRect();starsAt(r.left+r.width/2,r.top+r.height/2);
 playLine(focusId+'_yes');
 advance=setTimeout(()=>correct===6?finish():ask(),muted?1190:timeOf(focusId+'_yes')*1000+280);
};
$('question').onclick=()=>{enable();if(holding)playLine(focusId+'_yes');else repeatQuestion()};
$('home').onclick=()=>{trip?.close();setMode('field');select(active,true);playLine('learn')};
$('play').onclick=$('again').onclick=quiz;
$('logo').onclick=()=>{trip?.close();setMode('about');playLine('about')};
$('return').onclick=$('home').onclick;
$('sound').onclick=mute;
if(!android&&document.fullscreenEnabled){
 show('full',true);
 $('full').onclick=async()=>{
   const big=!document.fullscreenElement;
   try{if(big)await document.documentElement.requestFullscreen();else await document.exitFullscreen();playLine(big?'bigger':'smaller')}catch{}
 };
}
window.dinoBack=()=>{
 if(trip?.screen){trip.back();return true}
 if(mode==='field')return false;
 if(mode==='meal')leaveMeal();else $('home').click();
 return true;
};
window.dinoPause=()=>{
 if(paused)return;
 repeatAfterPause=!voice.paused;trip?.suspend();paused=true;stopTalking();stopAnimal();park.stop();view?.pause(true);clearTimeout(liteTimer);
};
window.dinoResume=()=>{
 if(!paused)return;
 paused=false;view?.pause(!(mode==='field'||mode==='meal')||$('stage').classList.contains('lite'));
 if(trip?.screen){trip.resume();return}
 if(mode==='field'){
  clearTimeout(activeTime);setFocus('');view?.pose('idle');if(lite)light(true);
 }
 if(!muted&&mode==='quiz'&&!holding)repeatQuestion();
 else if(!muted&&mode==='win')playLine('win');
 else if(!muted&&repeatAfterPause&&lines[pending])playLine(pending);
};
document.addEventListener('visibilitychange',()=>document.hidden?window.dinoPause():window.dinoResume());
document.addEventListener('keydown',e=>{
 if(e.key==='Escape')window.dinoBack();
 if(mode==='field'&&!trip?.screen){
  if(e.key==='ArrowRight')cycle(1);
  if(e.key==='ArrowLeft')cycle(-1);
 }
});
const canvas=$('stage').querySelector('canvas');
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();view?.resetRotation();lite=true;light(true)});
try{view=Dino3D.create(canvas)}catch(err){console.warn('3D недоступно',String(err))}
function launchPark(){
park.warm();
select('rex',true).then(()=>{
 if(!interacted&&!paused&&!trip?.screen){
  if(park.status().state==='running'&&!muted)callDino(true);
  else playLine('welcome');
 }
});
}
