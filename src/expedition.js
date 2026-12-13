// The island, the dinosaur detail hunt and the self-playing walk share the
// same speaker, 3D stage and offline animations as the main meadow.
function foodName(k){return (english?{leaf:'Leaf',meat:'Meat',fish:'Fish'}:{leaf:'Листик',meat:'Мясо',fish:'Рыбка'})[k]}
function foodHint(id){return {leaf:'meat',meat:'meatHint',fish:'eatFish'}[foodOf(id)]}
function foodIcon(k){
 if(k!=='fish')return icon(k);
 return '<svg viewBox="0 0 100 100" aria-hidden="true" stroke-linejoin="round" stroke-linecap="round" stroke="#104c71" stroke-width="4"><path fill="#ff954b" d="M37 36Q39 9 64 17L67 35M41 67Q46 89 62 83L65 69M71 50Q81 31 95 31Q96 41 90 50Q96 57 95 69Q81 70 71 50Z"/><path fill="#35cef0" d="M6 50Q26 7 78 50Q26 93 6 50Z"/><path fill="#198ce0" stroke="none" d="M11 53Q46 63 73 49Q39 85 11 53Z"/><path d="M35 30Q25 51 35 69M12 56Q21 59 24 54" fill="none" stroke-width="3"/><circle cx="22" cy="44" r="6" fill="#fff" stroke-width="2"/><circle cx="20" cy="44" r="2" fill="#11364e"/><path d="M41 50L54 44Q54 55 46 56Z" fill="#ffd064" stroke-width="3"/><path stroke="white" d="M43 36L54 38"/></svg>'
}
function createExpedition(){
 let screen='',phase='',stamp=0,timer=0,wait=0,pointTimer=0,wrong=0;
 let list=[],slot=0,stopped=false,asleep=false,reply='',target=null;
 const medallions=new Set((saved('dino-island-2')||'').split(',').filter(id=>names.includes(id)));
 const complete=()=>medallions.size===names.length;
 const habitats={rex:'lake',tri:'valley',steg:'forest',brach:'forest',anky:'valley',para:'lake',spino:'lake',raptor:'valley',diplo:'forest',pachy:'valley'};
 const wide=[[13,64],[18,33],[33,45],[42,73],[52,44],[63,26],[80,35],[86,65],[68,72],[55,81]];
 const tall=[[24,22],[70,18],[76,35],[29,37],[23,52],[68,49],[76,65],[30,67],[22,82],[62,84]];
 const portrait=matchMedia('(max-aspect-ratio: 9/10)');
 const spots={rex:[.84,.38],tri:[.66,.21],steg:[.59,.22],brach:[.59,.4],anky:[.15,.45],para:[.56,.17],spino:[.53,.23],raptor:[.57,.79],diplo:[.23,.55],pachy:[.73,.18]};
 const byName=id=>'<img draggable="false" alt="" src="'+art(id)+'">';
 const symbol=(key)=>'<i>'+parkIcon(key)+'</i>';
 const playSVG='<svg viewBox="0 0 100 100"><path d="M29 14Q23 10 22 20V80Q23 90 29 86L84 55Q90 50 84 45Z" fill="#36b557" stroke="#15563b" stroke-width="6"/></svg>';
 const pauseSVG='<svg viewBox="0 0 100 100" fill="#1ba7ee" stroke="#124872" stroke-width="5"><rect x="21" y="15" rx="7" width="21" height="70"/><rect x="58" y="15" rx="7" width="21" height="70"/></svg>';
 function place(id){
   $('scene').dataset.place=habitats[id];
   ui.dataset.long=String(friends[id].length>=13);
 }
 function reset(){
   stamp++;clearTimeout(timer);clearTimeout(wait);clearInterval(pointTimer);
   clearTimeout(advance);clearTimeout(activeTime);clearTimeout(liteTimer);
   stopTalking();stopAnimal();park.stop();setFocus('');$('burst').replaceChildren();
   $('stage').classList.remove('still','looking','lookcard','calling');
   $('stage').disabled=false;
   $('seek').className='';$('beacon').className='';
   $('elapsed').firstElementChild.style.animation='none';
   phase='';reply='';target=null;asleep=false;
 }
 function later(delay,fn){
   const token=stamp;
   clearTimeout(timer);timer=setTimeout(()=>{if(token===stamp&&!paused)fn()},delay);
 }
 function open(next){
   reset();screen=next;ui.dataset.trip=screen;
   const field=!screen||screen==='hunt'||screen==='cinema';
   setMode(field?'field':screen);
   for(const id of ['atlas','hunt','tickets','cinema','nest'])show(id,id===screen);
   show('home',!!screen);
   show('play',!screen);
   $('stage').disabled=!!screen;
   $('logo').disabled=!!screen;
   if(!screen)place(active);
 }
 function close(){
   if(!screen)return;
   open('');view?.pose('idle');if(lite)light(true);
 }
 function say(key){reply=key;playLine(key)}
 function decorate(){
   document.querySelectorAll('#shelf .portrait').forEach(el=>{
     const marked=medallions.has(el.dataset.id);
     el.classList.toggle('won',marked);
     el.setAttribute('aria-label',friends[el.dataset.id]+(marked?L(', медаль получена',', medal earned'):''));
   });
   $('adventure').dataset.count=medallions.size||'';
 }
 function drawPath(){
   const points=portrait.matches?tall:wide;
   const route=points.map(([x,y],i)=>{
     const [px,py]=points[i-1]||[x,y];
     return i===0?'M'+x*10+' '+y*6:' Q'+((px+x)*5+(i%2?-32:32))+' '+((py+y)*3+(i%2?24:-24))+' '+x*10+' '+y*6;
   }).join('');
   $('pathLine').innerHTML='<path d="'+route+'" fill="none" stroke="#50360db0" stroke-width="11" stroke-linecap="round"/><path d="'+route+'" fill="none" stroke="#ffe8a1" stroke-width="6.5" stroke-dasharray="5 12" stroke-linecap="round"/>';
   const first=names.find(id=>!medallions.has(id));
   $('pins').innerHTML=names.map((id,i)=>{
     const done=medallions.has(id);
     return '<button class="pin'+(done?' found':'')+(id===first?' now':'')+'" style="left:'+points[i][0]+'%;top:'+points[i][1]+'%;--sky:'+skies[i]+'" data-stop="'+id+'" aria-label="'+friends[id]+(done?L(', медаль получена',', medal earned'):'')+'">'+byName(id)+(done?symbol('sticker'):'')+'</button>';
   }).join('');
   $('treasure').innerHTML=symbol('egg')+'<b>'+medallions.size+' / '+names.length+'</b>';
   $('treasure').classList.toggle('ready',complete());
 }
 function map(){
   open('atlas');drawPath();
   say(complete()?'homeIsland':medallions.size?'moreFriends':'island');
 }
 if(portrait.addEventListener)portrait.addEventListener('change',()=>{if(screen==='atlas')drawPath()});
 else portrait.addListener(()=>{if(screen==='atlas')drawPath()});
 $('adventure').innerHTML=parkIcon('adventure');$('adventure').onclick=map;
 $('mapBack').innerHTML=$('babyMap').innerHTML=parkIcon('adventure');
 $('mapBack').onclick=$('babyMap').onclick=map;
 $('mapTitle').onclick=()=>say(complete()?'homeIsland':'island');
 $('pins').onclick=e=>{const b=e.target.closest('[data-stop]');if(b)hunt(b.dataset.stop)};
 $('treasure').onclick=()=>{if(complete())nest();else say('island')};
 function locate(){
   if(phase!=='seek')return;
   const frame=$('stage').getBoundingClientRect();
   let x,y;
   if($('stage').classList.contains('still')){
     const w=Math.min(frame.width,frame.height*760/530),h=w*530/760;
     const [u,v]=spots[active];
     x=frame.left+frame.width*.5+(u-.5)*w;
     y=frame.top+frame.height*.5+(v-.5)*h;
   }else{
     const [u,v]=view.landmark();
     x=frame.left+frame.width*u;y=frame.top+frame.height*v;
   }
   target=[x,y];$('beacon').style.left=x+'px';$('beacon').style.top=y+'px';
 }
 function promptSeek(){
   clearTimeout(wait);say(active+'_seek');
   wait=setTimeout(()=>{if(phase==='seek')$('beacon').className='lit'},muted?900:3700);
 }
 async function hunt(id){
   open('hunt');const tag=stamp;
   $('challengeBar').replaceChildren();show('souvenir',false);show('seek',false);
   view?.resetRotation();pending='';await select(id,true);
   if(tag!==stamp)return;
   view?.pose('idle');clearTimeout(liteTimer);
   if(view&&$('stage').classList.contains('ready')&&!canvas.getContext('webgl2')?.isContextLost()){
     light(false);view.resize();view.draw(0);
   }else{
     $('stage').classList.add('still');
     $('fallback').src=art(active,'card');
   }
   phase='seek';wrong=0;show('seek',true);
   $('seek').setAttribute('aria-label',lines[active+'_seek']);
   $('challengeBar').innerHTML='<i class="lens">'+icon('fact')+'</i>';
   locate();pointTimer=setInterval(locate,110);promptSeek();
 }
 $('seek').onclick=e=>{
   if(phase!=='seek'||!target)return;
   const [x,y]=target;
   const size=Math.min(innerHeight,innerWidth);
   const r=Math.max(42,size*(wrong?.218:.15));
   if(e.detail&&Math.hypot(e.clientX-x,e.clientY-y)>r){
     ++wrong;$('beacon').className='lit';say('spotHint');return;
   }
   clearTimeout(wait);clearInterval(pointTimer);starsAt(x,y,13);
   show('seek',false);$('stage').classList.remove('still');
   phase='call';answer();
 };
 function answer(){
   $('challengeBar').innerHTML='<i class="lens">'+icon('roar')+'</i>';
   animalVoice(active);pose('call');
   later(1000*callSeconds[active]+110,dinner);
 }
 function dinner(){
   phase='meal';show('seek',false);
   const bar=$('challengeBar');
   bar.innerHTML=huntFoods(active).map(k=>'<button class="round snack" aria-label="'+foodName(k)+'" data-snack="'+k+'">'+foodIcon(k)+'</button>').join('');
   say(active+'_food');
   wait=setTimeout(()=>bar.querySelector('[data-snack="'+foodOf(active)+'"]')?.classList.add('hint'),muted?1100:6300);
 }
 $('challengeBar').onclick=e=>{
   if(e.target.closest('#toNext')){if(complete())nest();else map();return}
   const b=e.target.closest('[data-snack]');
   if(!b||phase!=='meal')return;
   const k=b.dataset.snack;
   if(k!==foodOf(active)){
     wiggle(b);say(foodHint(active));$('challengeBar').querySelector('[data-snack="'+foodOf(active)+'"]').classList.add('hint');return;
   }
   phase='bite';clearTimeout(wait);stopTalking();
   const r=b.getBoundingClientRect(),s=$('stage').getBoundingClientRect();
   const [u,v]=view&&!$('stage').classList.contains('lite')?view.mouth():[.68,.45];
   const fly=document.createElement('i');fly.className='fly';fly.innerHTML=foodIcon(k);
   fly.style.cssText='top:'+r.top+'px;left:'+r.left+'px;width:'+r.width+'px;height:'+r.height+'px;--x:'+(s.left+u*s.width-r.left-r.width/2)+'px;--y:'+(s.top+v*s.height-r.top-r.height/2)+'px';
   $('burst').appendChild(fly);$('challengeBar').replaceChildren();pose('yum');
   later(680,award);
 };
 function award(){
   const fresh=!medallions.has(active);medallions.add(active);
   saved('dino-island-2',[...medallions].join(','));decorate();
   phase='medal';fx('crunch',.34);show('souvenir',true);
   $('souvenir').innerHTML=symbol('sticker')+'<span>'+medallions.size+' / '+names.length+'</span>';
   $('challengeBar').innerHTML='<button class="round" id="toNext" aria-label="'+(complete()?L('К яйцу','Go to the egg'):L('Вернуться к карте','Back to the map'))+'">'+(complete()?parkIcon('egg'):icon('next'))+'</button>';
   const box=$('souvenir').getBoundingClientRect();
   starsAt(box.left+box.width/2,box.top+box.height/2,21);
   later(360,()=>say(complete()?'allFound':!fresh?'againMedal':medallions.size===1?'medal':'anotherMedal'));
 }
 function nest(){
   open('nest');phase='egg';
   $('bigEgg').className='';$('bigEgg').innerHTML=parkIcon('egg');
   $('bigEgg').setAttribute('aria-label',L('Открыть яйцо','Open the egg'));say('allFound');
 }
 $('bigEgg').onclick=()=>{
   if(phase==='egg'){
     phase='hatch';stopTalking();fx('hatch',.52);$('bigEgg').className='breaking';
     later(600,hatch);
   }else if(phase==='baby'){
     stopTalking();fx('baby',.6);starsAt(innerWidth*.5,innerHeight*.52,9);
     $('bigEgg').animate([{scale:'1'},{scale:'1.1',rotate:'-5deg'},{scale:'1'}],420);
   }
 };
 function hatch(){
   phase='baby';$('bigEgg').className='hatched';
   $('bigEgg').innerHTML='<span>'+byName(active)+'</span>'+symbol('sticker');
   $('bigEgg').setAttribute('aria-label',L('Позвать малыша','Call the baby'));
   starsAt(innerWidth*.5,innerHeight*.46,32);fx('baby',.56);
   later(890,()=>say('hatched'));
 }
 $('nestTitle').onclick=()=>say(phase==='baby'?'hatched':'allFound');
 function tickets(){
   open('tickets');$('reels').innerHTML=[6,10].map(n=>'<button class="ticket" aria-label="'+L('Показать '+n+' динозавров','Watch '+n+' dinosaurs')+'" data-count="'+n+'"><span style="--cols:'+n/2+'">'+names.slice(0,n).map((id,i)=>'<i style="--sky:'+skies[i]+'">'+byName(id)+'</i>').join('')+'</span><b>'+playSVG+n+'</b></button>').join('');
   say('chooseShow');
 }
 $('parade').innerHTML=parkIcon('parade');$('parade').onclick=tickets;
 $('pickTitle').onclick=()=>say('chooseShow');
 $('reels').onclick=e=>{
   const b=e.target.closest('[data-count]');if(!b)return;
   list=names.slice(0,Number(b.dataset.count));screening(0);
 };
 function player(){
   $('transport').innerHTML=phase==='done'?icon('again'):stopped?playSVG:pauseSVG;
   $('transport').setAttribute('aria-label',phase==='done'?L('Смотреть сначала','Watch again'):stopped?L('Продолжить','Resume'):L('Пауза','Pause'));
   $('chapter').innerHTML='<i>'+icon(phase==='call'?'roar':'walk')+'</i><b>'+(slot+1)+' / '+list.length+'</b>';
 }
 async function screening(index){
   open('cinema');stopped=false;slot=(index+list.length)%list.length;
   phase='load';player();
   const tag=stamp;view?.resetRotation();pending='';
   await select(list[slot],true);
   if(tag!==stamp)return;
   phase='walk';if(!paused&&!stopped)showAction();
 }
 function showAction(){
   stopped=false;player();stopTalking();stopAnimal();stepSerial=0;
   const bar=$('elapsed').firstElementChild;
   const walking=phase==='walk',duration=walking?6880:callSeconds[active]*1000+330;
   bar.style.animation='none';void bar.offsetWidth;
   bar.style.animation='goThrough '+duration+'ms linear both';
   if(walking){
     pending=active+'_walk';pose('walk');park.trigger('rustle',.22,.89);
   }else{animalVoice(active);pose('call')}
   later(duration,()=>{
     if(walking){phase='call';showAction()}
     else if(slot+1<list.length)screening(slot+1);
     else{phase='done';player();say('lastShow')}
   });
 }
 function stopShow(){
   stopped=true;clearTimeout(timer);clearTimeout(activeTime);clearTimeout(liteTimer);stopAnimal();stopTalking();
   $('elapsed').firstElementChild.style.animationPlayState='paused';
   view?.pose('idle');if(lite)light(true);view?.pause(true);player();
 }
 function toggle(){
   if(phase==='done'){screening(0);return}
   if(phase==='load')return;
   if(!stopped)stopShow();
   else{view?.pause(false);showAction()}
 }
 $('clipPrev').onclick=()=>screening(slot-1);
 $('clipNext').onclick=()=>screening(slot+1);
 $('transport').onclick=toggle;
 function sound(){
   enable();
   if(screen==='cinema'){
     if(!stopped&&phase!=='done'&&phase!=='load')showAction();
     if(phase==='done')say('lastShow');
   }else if(phase==='call')answer();
   else if(phase==='seek')promptSeek();
   else if(reply)say(reply);
 }
 function suspend(){
   clearTimeout(timer);clearTimeout(wait);
   if(screen==='cinema'&&phase!=='done'&&!stopped){stopShow();asleep=true}
 }
 function resume(){
   if(screen==='cinema'){
     if(asleep&&phase!=='load'){asleep=false;stopped=false;view?.pause(false);showAction()}
   }else if(phase==='bite')award();
   else if(phase==='hatch')hatch();
   else if(phase==='call')answer();
   else if(phase==='medal')say(complete()?'allFound':'againMedal');
   else if(phase==='baby')say('hatched');
   else if(phase==='seek')promptSeek();
   else if(phase==='meal')dinner();
   else if(reply)say(reply);
 }
 function back(){if(screen==='hunt'||screen==='nest')map();else if(screen==='cinema')tickets();else $('home').click()}
 decorate();place(active);
 return {get screen(){return screen},get phase(){return phase},get progress(){return medallions.size},get stopped(){return stopped},get total(){return list.length},place,sound,back,resume,suspend,close};
}
trip=createExpedition();
launchPark();
