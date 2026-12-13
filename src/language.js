'use strict';
// Select the language before the first 3D scene and the first sound.
const preferredLanguage=()=>{
  try{return localStorage.getItem('park-lang')}catch{return null}
};
const english=(preferredLanguage() || (['#en','#ru'].includes(location.hash)?location.hash.slice(1):'') || (navigator.language||'ru').split('-')[0])==='en';
const L=(ru,en)=>english?en:ru;
const englishNames={rex:'Tyrannosaurus rex',tri:'Triceratops',steg:'Stegosaurus',brach:'Brachiosaurus',anky:'Ankylosaurus',para:'Parasaurolophus',spino:'Spinosaurus',raptor:'Velociraptor',diplo:'Diplodocus',pachy:'Pachycephalosaurus'};
if(english){
 document.documentElement.lang='en';document.title='DinoPark · Meet the dinosaurs';
 window.lines=window.enLines;
 window.durations=window.enDurations;
 Object.assign(window.voices,window.enVoice);
 const texts={mapTitle:'Dinosaur Island',pickTitle:"Who's walking?",nestTitle:'Surprise!'};
 for(const id in texts)document.getElementById(id).textContent=texts[id];
 document.getElementById('logo').innerHTML='<span>Dino</span>Park';
 document.getElementById('play').lastChild.nodeValue='Guess!';
 document.getElementById('baby').alt='Baby dinosaur';
 const labels={stage:'Meet a dinosaur',name:'Hear the story again',roar:'Hear the call',food:'Feed the dinosaur',walk:'Go for a walk',fact:'Take a closer look',adventure:'Dinosaur Island',parade:'Watch the dinosaurs walk and call',closeFood:'Back to the meadow',again:'Play again',treasure:'An egg in a nest',mapBack:'Back to the map',seek:'Find a feature',clipPrev:'Previous dinosaur',clipNext:'Next dinosaur',transport:'Pause',bigEgg:'Help the baby hatch',babyMap:'Back to the island',logo:'About DinoPark',byVoice:'Guess the call',home:'Back to the meadow',sound:'Mute',full:'Full screen',return:'Back to the meadow'};
 for(const id in labels)document.getElementById(id).setAttribute('aria-label',labels[id]);
 const info=[
  'Tap a dinosaur or the roaring head to hear its call. Tap the name to hear the story. Swipe left or right to turn the 3D model. Tap the same portrait to reset the view.',
  'Use the food button to feed a dinosaur. Tap the tracks to hear its footsteps, followed by a short fact. Use the magnifier to see a special feature. In Guess!, find six dinosaurs using clues. The ear button switches to calls. Turn the phone sideways for a bigger view.',
  'The map leads to Dinosaur Island. Find a special feature and feed each dinosaur to earn a medal. Medals stay on this device. Collect ten to open the egg. The green play button shows six or ten dinosaurs. After a pause, playback restarts the current action.',
  'These dinosaurs lived in different places and times. The sounds are artistic reconstructions made from animal recordings and effects. Their exact calls are unknown. Colors, movement and scenery are interpretations. The animals are shown at different scales.'
 ];
 document.querySelector('article h2').textContent='DinoPark';
 document.querySelectorAll('article>p').forEach((p,i)=>p.textContent=info[i]);
 document.querySelector('article summary').textContent='Credits, sources and licenses';
}
function installSettings(){
 const mobile=!!window.DinoUpdates;
 const change=()=>{
   const next=english?'ru':'en';
   try{localStorage.setItem('park-lang',next)}catch{}
   if(preferredLanguage()===next){location.reload();return}
   // A restricted browser can still change language for this tab.
   location.hash=next;location.reload();
 };
 const lang=document.getElementById('language');
 lang.textContent=english?'Русский':'English';
 lang.onclick=change;
 const fast=document.getElementById('langShortcut');
 fast.onclick=change;fast.textContent=english?'RU':'EN';
 fast.setAttribute('aria-label',lang.textContent);
 const up=document.getElementById('updates');up.hidden=!mobile;
 up.textContent=L('Обновления · GitHub','Updates · GitHub');
 up.onclick=()=>window.DinoUpdates.settings(english);
 const privacy=document.getElementById('offlineNote');
 privacy.textContent=mobile?L('Игра работает без сети. Проверка обновлений обращается к GitHub. Её можно отключить кнопкой выше.','The game works offline. The updater contacts GitHub. You can turn it off above.'):L('Игра работает без сети.','The game works offline.');
}
installSettings();
