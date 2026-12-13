import * as T from "three";
import {GLTFLoader} from 'three/examples/jsm/loaders/GLTFLoader.js';
import {rig} from './rig.js';
import {tyrantLids,blink} from './face.js';
const {sin,cos,PI}=Math,clamp=(v,min,max)=>Math.max(min,Math.min(max,v)),ease=v=>{v=clamp(v,0,1);return v*v*(3-2*v)};
const bytes=id=>(()=>{const raw=atob(window.models[id]),out=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)out[i]=raw.charCodeAt(i);return out.buffer})();
const yaw={rex:.46,tri:.62,steg:.375,brach:.47,anky:.58,para:.43,
           spino:.375,raptor:.41,pachy:.46,diplo:.29};
const biped=[.4,.9],stride=[.11,.4,.61,.9],rexStride=[.5,1];
const bipeds=new Set(['para','spino','raptor','pachy']);
const phasesFor=id=>id==='rex'?rexStride:bipeds.has(id)?biped:stride;
function rexRig(g){
  const root=g.scene, group=new T.Group();
  const mixer=new T.AnimationMixer(root);
  const idle=mixer.clipAction(g.animations.find(c=>c.name.endsWith('Idle'))).play();
  const walk=mixer.clipAction(g.animations.find(c=>c.name.endsWith('Walk'))).setEffectiveWeight(0).play();
  walk.paused=true;
  const head=root.getObjectByName('DEF-head'),jaw=root.getObjectByName('DEF-jaw'),neck=root.getObjectByName('DEF-neck04');
  const focus=new T.Vector3(0,2.05,2.04),mouth=new T.Object3D();
  group.scale.setScalar(10);group.add(root);group.updateMatrixWorld(true);
  mouth.position.copy(head.worldToLocal(new T.Vector3(0,2.93,4.8)));head.add(mouth);
  const lids=tyrantLids(root,head);
  const soles=['R','L'].map(side=>root.getObjectByName('DEF-toeIII01'+side));
  const tracked=[head,jaw,neck].filter(Boolean),saved=tracked.map(o=>o.quaternion.clone());
  const teeth=new T.Object3D();
  teeth.position.copy(head.worldToLocal(new T.Vector3(-.31,3.04,4.52)));head.add(teeth);
  function tick(time,dt,W,E,V,F,walkSec,C=0,lift=0,meal=E?walkSec:0){
    tracked.forEach((o,i)=>o.quaternion.copy(saved[i]));
    idle.weight=1-W;walk.weight=W;walk.time=walkSec%3;
    mixer.update(dt);
    tracked.forEach((o,i)=>saved[i].copy(o.quaternion));
    // Only the calm clips are used. Layer curious looks and short bites on top.
    const bite=Math.exp(-(((meal-.49)/.145)**2));
    const chew=meal<.7?0:(1-cos(9.4*(meal-.7)))*.5*Math.exp(-.47*(meal-.7));
    const landing=(walkSec%1.5)*10;
    const jolt=walkSec<1.5?0:W*landing*Math.exp(1-landing);
    head.rotateX(.055*V*sin(time*2.62)+E*(.057-.064*chew)+.096*lift+.045*C-.026*jolt);
    if(neck)neck.rotateX(E*(.061-.103*bite)+.037*V+.078*lift-.016*jolt);
    head.rotateZ(.075*V*sin(time*1.74)+.085*lift+.051*E*sin(meal*4));
    blink(lids,time,E);
    jaw.rotateX(E*(.085-.31*bite-.194*chew)-.04*V*(1+.5*sin(time*2.8))-.48*C-.045*lift);
  }
  return {group,tick,focus,mouth,soles,landmark:p=>teeth.getWorldPosition(p),H:4.2,L:10,center:new T.Vector3(0,2.06,0),cycle:3};
}
function resonance(id,sec){
 const env=window.motion?.[id];if(!env)return 0;
 const p=sec*40,k=Math.floor(p);
 return ((env[k]||0)*(1-(p-k))+(env[k+1]||0)*(p-k))/255;
}
// Contact phases sampled at the toes on the sand plane. The buffered sound leads
// the transient by 60 ms, so send a marker shortly before each landing.
function footfalls(id,cycle,from,to,span){
 const phases=phasesFor(id);
 for(let i=Math.floor(from/cycle);i<=Math.floor((to+.155)/cycle);i++){
  phases.forEach((phase,leg)=>{
   const hit=(i+phase)*cycle;
   if(hit>from+.155&&hit<=to+.155&&hit>to-.25&&hit<span-.16)window.onDinoStep?.(id,leg,Math.max(0,hit-to-.072));
  });
 }
}
// A single pooled point batch for all feet. Each contact is evaluated from its
// elapsed time, so neither particle count nor travel depends on frame rate.
function makeSand(scene,mobile){
 const n=mobile?16:24,capacity=4*(n+1),geometry=new T.BufferGeometry();
 const coords=new T.BufferAttribute(new Float32Array(capacity*3),3).setUsage(T.DynamicDrawUsage);
 const sizes=new T.BufferAttribute(new Float32Array(capacity*3),3).setUsage(T.DynamicDrawUsage);
 geometry.setAttribute('position',coords);geometry.setAttribute('stamp',sizes);
 const pixels={value:1};
 const material=new T.ShaderMaterial({
   depthWrite:false,transparent:true,uniforms:{pixels},
   vertexShader:`
    uniform float pixels;
    attribute vec3 stamp;
    varying vec2 paint;
    void main(){
      vec4 eye=modelViewMatrix*vec4(position,1.);
      gl_Position=projectionMatrix*eye;
      gl_PointSize=max(1.,pixels*stamp.x*projectionMatrix[1][1]/max(.2,-eye.z));
      paint=stamp.yz;
    }`,
   fragmentShader:`
    varying vec2 paint;
    void main(){
      vec2 p=2.*gl_PointCoord-1.;
      float k=paint.y;
      if(k<0.)p.y*=4.9;
      float r=dot(p,p);
      if(r>=1.)discard;
      vec3 tint=k<0.?vec3(.19,.095,.04):mix(vec3(.98,.815,.59),vec3(.51,.283,.11),k);
      float softness=k>.5?1.-smoothstep(.32,1.,r):(1.-r)*(1.-r);
      gl_FragColor=vec4(tint,paint.x*softness);
    }`
 });
 const cloud=new T.Points(geometry,material);
 cloud.renderOrder=3;cloud.frustumCulled=false;cloud.visible=false;scene.add(cloud);
 const point=new T.Vector3();
 const seed=Array.from({length:n*4},(_,i)=>{
   const angle=i*2.39996,noise=sin(i*82.733)*.5+.5;
   return {x:cos(angle),z:sin(angle),speed:.58+.42*noise,height:.74+.26*sin(i*13.64),
     size:.67+.33*cos(i*41.15),shade:.5+.5*sin(i*17.33)};
 });
 let used=0;
 function emit(x,y,z,diameter,alpha,tint){
   coords.setXYZ(used,x,y,z);sizes.setXYZ(used,diameter,alpha,tint);used++;
 }
 return function update(cur,s,span,W,enabled,height){
   cloud.visible=enabled;
   if(!enabled)return;
   const {id,cycle,soles}=cur,phases=phasesFor(id);
   const scale=id==='brach'?1.32:id==='rex'?.9:id==='raptor'||id==='diplo'?.76:id==='para'?.94:1;
   pixels.value=height*.5;used=0;
   for(let leg=0;leg<phases.length;leg++){
     const sole=soles[leg];
     if(!sole)continue;
     sole.getWorldPosition(point);
     const {x,y,z}=point;
     const air=Math.max(0,y-(id==='rex'?.21:.016));
     emit(x,.026,z,scale*(1.41+air),.43/(1+air*12),-1);
     if(!W)continue;
     const index=Math.floor(s/cycle-phases[leg]+1e-7);
     const contact=(index+phases[leg])*cycle,t=s-contact;
     if(index<0||contact>=span-.16||t<0||t>.79)continue;
     const strength=(.46+.54*W)*(leg%2?.94:1);
     for(let j=0;j<n;j++){
       const p=seed[(j+leg*n+index*7)%seed.length];
       const haze=j<(mobile?6:9);
       const age=t-(haze?.037:.018)*p.shade;
       if(age<0)continue;
       if(haze){
         const u=age/(.47+.29*p.speed);
         if(u>=1)continue;
         const radius=scale*(.43+.94*p.speed*(1-Math.exp(-age*4.5)));
         emit(x+radius*p.x,.047+scale*age*p.height*.68,z+radius*p.z,
          scale*(.43+1.14*Math.sqrt(u))*(.61+.42*p.size),
          .48*strength*ease(age/.08)*(1-u)*(1-u),.06+.25*p.shade);
       }else{
         const h=age*(2.43*p.height-4.9*age);
         if(h<0)continue;
         const radius=scale*(.45+age*p.speed*2.64);
         emit(x+radius*p.x,.04+h*scale,z+radius*p.z,
           scale*(.021+.052*p.size),.86*strength*ease(h/.047),.55+.44*p.shade);
       }
     }
   }
   geometry.setDrawRange(0,used);coords.needsUpdate=sizes.needsUpdate=true;
 };
}
function create(canvas){
 const mobile=/Android|iPhone|iPad/.test(navigator.userAgent);
 const renderer=new T.WebGLRenderer({canvas,antialias:!mobile,alpha:true,powerPreference:'high-performance'});
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(25,1,.1,130),pivot=new T.Group();
 renderer.setClearColor(0,0);scene.add(pivot);
 const sun=new T.DirectionalLight(0xffedd2,2.42),rim=new T.DirectionalLight(0xffe7ba,2.1);
 sun.position.set(-3,9,5);rim.position.set(6,5,-2);
 scene.add(new T.HemisphereLight(0xddefff,0xffd7a0,1.65),sun,rim);
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
 sun.castShadow=true;sun.shadow.mapSize.set(mobile?512:1024,mobile?512:1024);sun.shadow.bias=-.00024;sun.shadow.normalBias=.018;
 Object.assign(sun.shadow.camera,{left:-6.8,right:6.8,top:9,bottom:-6,near:.5,far:32});sun.shadow.camera.updateProjectionMatrix();
 const floor=new T.Mesh(new T.PlaneGeometry(50,50),new T.ShadowMaterial({opacity:.41,color:0x392310}));
 floor.material.depthWrite=false;floor.rotation.x=-PI/2;floor.receiveShadow=true;floor.position.y=.025;scene.add(floor);
 const pixels=document.createElement('canvas');pixels.width=128;pixels.height=128;
 const ctx=pixels.getContext('2d'),grad=ctx.createRadialGradient(64,64,4,64,64,64);
 grad.addColorStop(0,'rgba(43,23,9,.6)');grad.addColorStop(.62,'rgba(46,26,12,.29)');grad.addColorStop(1,'rgba(70,37,14,0)');
 ctx.fillStyle=grad;ctx.fillRect(0,0,128,128);
 const grounding=new T.Mesh(new T.PlaneGeometry(4.3,7.6),new T.MeshBasicMaterial({map:new T.CanvasTexture(pixels),transparent:true,depthWrite:false,opacity:.84}));
 grounding.rotation.x=-PI/2;grounding.position.y=.026;scene.add(grounding);
 const sand=makeSand(scene,mobile);
 const loader=new GLTFLoader(),cache=new Map();
 let who,cur,paused=false,prev=0,clock=0;
 let action='',elapsed=0,span=1,walkSec=0;
 let heldYaw=null,displayedYaw=0,pointer=null,suppressClick=false;
 function cancelDrag(){
   if(pointer){suppressClick=true;pointer=null}
 }
 function resetRotation(){cancelDrag();heldYaw=null}
 const pick=(id)=>{
   if(!cache.has(id))cache.set(id,loader.parseAsync(bytes(id),'').then(g=>{
     let obj;
     g.scene.traverse(o=>{
       if(o.isMesh){obj=o;o.castShadow=true;o.receiveShadow=true;o.frustumCulled=false;o.material.metalness=0;
         if(id==='rex')o.material.shadowSide=T.FrontSide;
       }
     });
     return Object.assign(id==='rex'?rexRig(g):rig(id,obj),{id});
   }));
   return cache.get(id);
 };
 let w,h,budget=mobile?1100:1800,slow=0,count=0;
 const motor=renderer.getContext(),debugInfo=motor.getExtension('WEBGL_debug_renderer_info');
 const emulated=debugInfo&&/SwiftShader|llvmpipe/i.test(motor.getParameter(debugInfo.UNMASKED_RENDERER_WEBGL));
 if(emulated&&mobile)budget=740;
 function resize(){
  const rect=canvas.getBoundingClientRect();
  if(w!==rect.width||h!==rect.height)cancelDrag();
  w=rect.width;h=rect.height;
  if(!w||!h)return;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2.25,budget/w,(budget*.76)/h));
  renderer.setSize(w,h,false);camera.aspect=w/h;camera.updateProjectionMatrix();
 }
 resize();if(window.ResizeObserver)new ResizeObserver(resize).observe(canvas);
 window.addEventListener('resize',resize);
 async function load(id){
   who=id;resetRotation();action='';elapsed=0;
   const next=await pick(id);
   if(who!==id)return false;
   if(cur)pivot.remove(cur.group);
   cur=next;pivot.add(cur.group);
   draw(.005);return true;
 }
 function pose(kind,duration=4){
   action=kind;elapsed=0;span=duration;walkSec=0;prev=performance.now();
 }
 // While a low-power clip is on screen the 3D timeline is paused.
 // Resume at the same instant without triggering past footfalls.
 function resumeClip(kind,seconds){
   if(kind==='idle'||kind!==action||seconds>=span){pose('idle');return}
   elapsed=walkSec=seconds;
 }
 let portrait=false,card=false;
 const portraits={rex:[3.43,3.17,3.42],tri:[2.96,3.86,5.71],steg:[3.25,3.11,4.4],brach:[3.35,8.86,3.33],anky:[3.06,2.39,4.41],para:[2.47,5.03,5.11],
    spino:[3.24,3.13,3.96],raptor:[3.57,3.84,3.08],pachy:[3.32,5.65,4.54],diplo:[4.32,4.26,1.66]};
 const pos=new T.Vector3(),look=new T.Vector3();
 function draw(dt){
   if(!cur||!w||!h)return;
   const {H,L,tick,focus,group,center}=cur;
   const id=cur.id||Object.keys(yaw).find(i=>i===who);
   clock+=dt;elapsed+=dt;
   const s=elapsed,env=ease(s/.62)*ease((span-s)/.65);
   const W=action==='walk'?env:0,V=action==='intro'?env:0,E=action==='yum'?env:0,F=action==='fact'?env:0;
   const lift=action==='call'?ease(s/.51)*ease((span-s)/.75):0;
   const sound=action==='call'?resonance(id,s):0;
   if(action==='walk'&&s<=span&&!card)footfalls(id,cur.cycle,walkSec,s,span);
   if(action==='walk'||action==='yum')walkSec=s;
   tick(clock,dt,W,E,V,F,walkSec,sound,lift);
   const move=1.52*W*(ease(s/span)-.22)*.58;
   group.position.z=move;grounding.position.z=move+.52;
   const automaticYaw=yaw[id]+.039*sin(clock*.58)+.124*V+.14*W+.11*F+(card?0:.09)*lift;
   // Only the magnifier temporarily reframes a manually rotated animal.
   // Blend along the short arc, including after several complete turns.
   let a=heldYaw??automaticYaw;
   if(heldYaw!==null&&F>0){
     const delta=yaw[id]+.11-heldYaw;
     a+=F*Math.atan2(sin(delta),cos(delta));
   }
   displayedYaw=a;
   const elev=(id==='anky'?.146:.095)+.036*F+.014*sin(clock*.85);
   const close=F;
   const tight=ease((1.64-camera.aspect)/.72);
   const height=Math.max((L+(id==='anky'?1.8:1.06-.61*tight))/camera.aspect,H*(id==='rex'?1.34:1.399));
   const vf=2*Math.tan(camera.fov*PI/360);
   let dist=height*1.089/vf;
   const rise=H*.49;
   look.set(0,rise,center.z+move*.32);
   look.lerp(focus,close*.96);
   dist*=1-(id==='raptor'||id==='diplo'?.685:camera.aspect<1?.6:id==='brach'?.66:.47)*close;
   if(!card&&!portrait&&lift>0){
      // Shift the framing toward the throat without cropping the crown.
      const edge=id==='rex'?1.3:id==='brach'?.65:.48;
      const framing=lift*(1-.79*tight);
      look.z+=edge*framing; look.y+=lift*H*(id==='rex'?.091:id==='tri'?.046:id==='diplo'||id==='raptor'?.058:.028);
      dist*=1-framing*(id==='rex'?.119:id==='tri'?-.039:id==='anky'?-.021:.026);
   }
   if(close>.01)look.y+=close*(id==='anky'?.35:id==='tri'?.1:id==='para'?-.35:id==='rex'?.05:0);
   const shift=sin(a)*cos(a)*(id==='anky'?.055:.14-.084*tight);
   const vertical=camera.aspect<1.05;
   const baseY=.5+rise/(height*1.089)-(vertical?.814:.79);
   camera.setViewOffset(w,h,w*shift*(1-close),h*baseY*(1-close),w,h);
   if(portrait){
    const [cz,cy,width]=portraits[id];look.set(0,cy,cz);
    dist=width/vf;camera.clearViewOffset();
   }
   if(card){camera.clearViewOffset();dist=Math.max((L+.45)/camera.aspect,H*1.29)*1.05/vf;look.y=H*.48;camera.setViewOffset(w,h,w*shift,0,w,h)}
   floor.visible=grounding.visible=!portrait&&!card;
   pos.set(-cos(a)*dist*cos(elev),sin(elev)*dist,sin(a)*dist*cos(elev)).add(look);
   camera.position.copy(pos);camera.lookAt(look);
   sand(cur,s,span,W,!portrait&&!card,canvas.height);
   renderer.render(scene,camera);
 }
 function loop(now){
   if(!paused&&!document.hidden&&now-prev>=(1000/50-1)){
     if(mobile&&cur&&prev>0&&now-prev<800){
       count++;if(now-prev>62)slow++;
       if(count===24){
         if(slow>13){
           if(budget>740){budget=740;resize()}
           else if(budget===740){
              budget=670;renderer.shadowMap.enabled=false;resize();
              window.onLightMode?.();
           }
         }
         count=slow=0;
       }
     }
     // A slow redraw may miss frames, but the next pose still belongs to the
     // same wall-clock time as its recorded sound. Pauses reset prev explicitly.
     draw(prev?(now-prev)/1000:0);prev=now;
   }
   requestAnimationFrame(loop);
 }
 requestAnimationFrame(loop);
 const parent=canvas.parentElement;
 parent.addEventListener('pointerdown',e=>{
   if(e.button!==0||!e.isPrimary||pointer||!w||!cur||cur.id!==who||motor.isContextLost())return;
   suppressClick=false;
   pointer={id:e.pointerId,x:e.clientX,y:e.clientY,width:w,yaw:null};
   parent.setPointerCapture(e.pointerId);
 });
 function movePointer(e){
   if(pointer?.id!==e.pointerId)return;
   const dx=e.clientX-pointer.x;
   if(Math.abs(e.clientY-pointer.y)>=6)suppressClick=true;
   const first=pointer.yaw===null;
   if(first){
     if(Math.abs(dx)<6)return;
     suppressClick=true;
     pointer.yaw=parent.classList.contains('lite')?yaw[who]:
       heldYaw!==null&&action!=='fact'?heldYaw:displayedYaw;
   }
   // The camera orbits the animal, so it moves against the finger.
   heldYaw=pointer.yaw-dx*4.5/pointer.width;
   if(first)window.onSpin?.();
 }
 parent.addEventListener('pointermove',movePointer);
 parent.addEventListener('pointerup',e=>{
   if(pointer?.id!==e.pointerId)return;
   movePointer(e);
   pointer=null;
 });
 for(const type of ['pointercancel','lostpointercapture']){
   parent.addEventListener(type,e=>{if(pointer?.id===e.pointerId)cancelDrag()});
 }
 window.addEventListener('blur',cancelDrag);
 parent.addEventListener('click',e=>{if(suppressClick&&e.detail)e.stopImmediatePropagation()},true);
 return {load,draw,pose,resumeClip,mode(s){portrait=s==='portrait';card=s==='card'},resize,rotate(a){heldYaw=yaw[who]+a},
   angle:()=>heldYaw,resetRotation,pause(v){if(v)cancelDrag();paused=v;prev=performance.now()},state(){return cur},
   landmark(){
     if(!cur)return [.5,.5];
     const p=cur.landmark(new T.Vector3()).project(camera);
     return [.5*p.x+.5,.5-.5*p.y];
   },
   mouth(){
     if(!cur)return [.8,.45];
     const p=cur.mouth.getWorldPosition(new T.Vector3()).project(camera);
     return [clamp(.5*p.x+.5,.08,.92),clamp(.5-.5*p.y,.1,.9)]
   }
 };
}
window.Dino3D={create};
