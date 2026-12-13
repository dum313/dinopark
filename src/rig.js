import * as T from 'three';
import {openMuzzle,hingeFor,jawAngle,eyelids,blink} from './face.js';
const {sin,cos,PI}=Math;
const smooth=(a,b,x)=>{let v=Math.min(1,Math.max(0,(x-a)/(b-a)));return v*v*(3-2*v)};
// Measured anchors in the rest pose. Tail base, head joint, rear hip, shoulder,
// eye, characteristic point of interest and height adjustment, in fractions of the model.
const anchors={
 tri:[.27,.698,.292,.575,.49,.71,.84,.655,.87,.735,.84],
 steg:[.396,.832,.46,.53,.71,.44,.93,.665,.067,.425,.95],
 brach:[.417,.777,.487,.277,.74,.224,.914,.962,.91,.942,.92],
 anky:[.323,.777,.43,.52,.687,.46,.91,.61,.054,.561,.91],
 para:[.341,.703,.457,.475,.692,.42,.856,.748,.725,.937,.81],
 spino:[.448,.788,.531,.484,.669,.419,.868,.652,.53,.823,.96],
 raptor:[.462,.817,.568,.653,.721,.543,.909,.913,.621,.057,.95],
 pachy:[.412,.758,.541,.474,.746,.507,.894,.832,.836,.94,.845],
 diplo:[.409,.906,.461,.428,.608,.431,.981,.961,.254,.316,1.04]
};
// Relative lip height, stride during support, toe clearance,
// and compression under a planted foot. Lengths are in the game's world space.
const gait={
 tri:[.478,.94,.306,.065],
 steg:[.58,.91,.286,.051],
 brach:[.943,1.13,.331,.073],
 anky:[.437,.76,.224,.062],
 para:[.642,1.24,.413,.078],
 spino:[.513,1.13,.348,.074],
 raptor:[.833,1.18,.393,.043],
 pachy:[.703,.99,.302,.063],
 diplo:[.931,.75,.202,.052]
};
const xAxis=new T.Vector3(1,0,0);
export function rig(id,original){
 const [lip,stride,clearance,compression]=gait[id];
 const long=id==='brach'||id==='diplo';
 const hindOnly=['para','spino','raptor','pachy'].includes(id);
 // Long hind claws project beneath the hands on bipedal animals.
 const armFloor={spino:.098,raptor:.18,para:.12,pachy:.22}[id]||0;
 const [tailAt,headAt,hind,hHip,fore,hFore,eyeZ,eyeY,fz,fy,stretch]=anchors[id];
 const geo=original.geometry;geo.computeBoundingBox();
 const box=geo.boundingBox.clone(), size=box.getSize(new T.Vector3()),pos=geo.getAttribute('position');
 const H=stretch*size.y/size.z*10, vert=new T.Vector3();
 const body=new T.Bone(),bones=[body];
 function bone(name,x,y,z,parent=body){
   const b=new T.Bone();b.name=name;b.position.set(x,y*H,(z-.5)*10);
   let n=parent;while(n){b.position.sub(n.position);n=n.parent}
   parent.add(b);bones.push(b);return b;
 }
 const neck=bone('neck',0,id==='brach'?.415:id==='diplo'?.597:eyeY-.095,id==='diplo'?.676:headAt-(id==='para'?.09:.055));
 const head=bone('head',0,eyeY-.04,headAt+(long?.037:.015),neck);
 const tail=bone('tail',0,id==='anky'?.46:.35,tailAt),tip=bone('tip',0,.35,tailAt*.52,tail);
 const pairs=[];
 for(let pair=0;pair<2;pair++){
   const front=pair===1,z=front?fore:hind, hipY=front?hFore:hHip;
   for(const sign of [-1,1]){
     const x=sign*size.x/size.z*2.95;
     const hip=bone('hip',x,hipY,z);
     const knee=bone('knee',x,hipY*.48,z+(front?-.018:.014),hip);
     const foot=bone('foot',x,hipY*.18,z,knee);
     const sole=new T.Object3D();
     foot.add(sole);
     pairs.push({hip,knee,foot,z,hipY,front,sign,sole,samples:0,
       center:new T.Vector3(),upper:knee.position.clone(),lower:foot.position.clone()});
   }
 }
 const [hingeZ,offsetY]=hingeFor(id);
 const jaw=bone('mandible',0,lip+offsetY/H,.5+hingeZ/10,head);
 const jawIndex=bones.indexOf(jaw);
 const idx=[],weights=[];
 for(let k=0;k<pos.count;k++){
   vert.fromBufferAttribute(pos,k);
   const u=vert.x/size.z*10,v=(vert.y-box.min.y)/size.y,z=(vert.z-box.min.z)/size.z;
   const foreLeg=z>(hind+fore)*.5&&v>=armFloor;
   const leg=pairs[(foreLeg?2:0)+(u>0?1:0)];
   const footDist=Math.abs(z-leg.z);
   const soleWeight=smooth(.4,.12,v*H);
   const strength=Math.max(soleWeight,smooth(.151,.081,footDist)*smooth(leg.hipY+.089,leg.hipY*.45,v)
    * Math.max(smooth(.24,.11,v),smooth(.04,.62,Math.abs(u))));
   if(v*H<.08){
     leg.center.x+=u;leg.center.z+=(z-.5)*10;leg.samples++;
   }
   const wtTail=smooth(tailAt+.024,tailAt-.085,z);
   const wtHead=long?smooth(.35,.55,v)*smooth(.5,.77,z):id==='para'?Math.max(smooth(.58,.78,z)*smooth(.35,.62,v),smooth(.59,.783,v)):smooth(headAt-.1,headAt+.035,z);
   const cranium=id==='brach'?smooth(.66,.92,v):id==='diplo'?smooth(.826,.946,z):id==='para'?smooth(.52,.72,v):smooth(headAt-.018,headAt+.085,z);
   // The broad duckbill belongs entirely to the skull before splitting the lip.
   const wtCranium=id==='para'?Math.max(cranium,smooth(.815,.875,z)):cranium;
   let labels,ww;
   if(wtHead>.01 && wtHead>strength){
     labels=[0,1,2,jawIndex];
     ww=[1-wtHead,wtHead*(1-wtCranium),wtHead*wtCranium,0];
   }
   else if(wtTail>.01 && wtTail>strength){
     let tipW=smooth(tailAt*.73,tailAt*.24,z);
     labels=[0,3,4,0];ww=[1-wtTail,wtTail*(1-tipW),wtTail*tipW,0];
   }else{
     const knee=Math.max(soleWeight,smooth(.71,.32,v/leg.hipY)),toe=Math.max(soleWeight,smooth(.32,.095,v/leg.hipY));
     labels=[0,bones.indexOf(leg.hip),bones.indexOf(leg.knee),bones.indexOf(leg.foot)];
     ww=[1-strength,strength*(1-knee),strength*knee*(1-toe),strength*knee*toe];
   }
   idx.push(...labels);weights.push(...ww);
   // Extend the short tail, while preserving the tip and the planted feet.
   const ext=({anky:1.18,tri:.85,para:1.05,steg:.3,brach:.46}[id]||0)*smooth(tailAt,.053,z)*wtTail;
   const club=id==='anky'?smooth(.105,.015,z):0;
   pos.setXYZ(k,u*(1+.76*club),H*v+club*(v-.56)*1.6,(z-.5)*10-ext);
 }
 geo.setAttribute('skinIndex',new T.Uint16BufferAttribute(idx,4));
 geo.setAttribute('skinWeight',new T.Float32BufferAttribute(weights,4));
 const palate=openMuzzle(id,geo,H,lip,bones.indexOf(head),jawIndex);
 geo.computeBoundingBox();geo.computeBoundingSphere();
 const mat=original.material;mat.metalness=0;mat.roughness=.84;mat.normalScale.set(.74,.74);
 const skin=new T.SkinnedMesh(geo,mat);skin.castShadow=true;skin.receiveShadow=true;
 skin.add(body);skin.updateMatrixWorld(true);skin.bind(new T.Skeleton(bones));
 for(const l of pairs){
   if(!l.samples)continue;
   l.center.divideScalar(l.samples);
   l.sole.position.copy(l.foot.worldToLocal(l.center.clone()));
 }
 const lids=[];
 const probe=new T.Mesh(geo,mat);
 const radius={tri:.103,steg:.072,para:.119,anky:.083,brach:.082,raptor:.083,pachy:.103,spino:.077,diplo:.048}[id];
 for(const sign of [-1,1]){
   const ray=new T.Raycaster(new T.Vector3(sign*6,H*eyeY,(eyeZ-.5)*10),new T.Vector3(-sign,0,0));
   const hit=ray.intersectObject(probe)[0];if(!hit)continue;
   const eye=new T.Group();eye.position.copy(head.worldToLocal(hit.point.clone())); eye.position.x+=sign*radius*.018;
   eye.scale.setScalar(radius);eye.rotateY(-sign*.16);
   eye.name="eyeSocket";head.add(eye);
   function oval(x,y,z,a,b,c,color,rough){
     const m=new T.Mesh(new T.SphereGeometry(1,16,12),rough?new T.MeshStandardMaterial({color,roughness:rough}):new T.MeshBasicMaterial({color}));
     m.position.set(sign*x,y,z);m.scale.set(a,b,c);eye.add(m);
   }
   oval(-.18,0,0,.62,.94,1.15,0x332518,.53);
   oval(.13,-.01,.08,.49,.76,.82,0xc08439,.28);
   oval(.3,.02,.15,.47,.61,.63,0x201c18,.19);
   oval(.76,.26,.23,.117,.14,.14,0xfff2d4);
   eyelids(id,eye,sign,lids);
 }
 const group=new T.Group();group.add(skin,palate);palate.bind(skin.skeleton,skin.bindMatrix);
 const focus=new T.Vector3(id==='raptor'?-.74:0,H*fy,(fz-.5)*10-(id==='anky'?1.05:0));
 const mouth=new T.Object3D();mouth.position.copy(head.worldToLocal(new T.Vector3(0,H*lip,id==='tri'?4.56:4.82)));head.add(mouth);
 // Track one real vertex on the near horn, plate, neck, club or crest.
 // Sampling its deformed position also follows breathing and tail movement.
 const mark={tri:[-.93,.855,3.87],steg:[-.82,.861,.58],brach:[-.32,.68,3.42],
             anky:[-.95,.63,-5.57],para:[-.2,.949,2.05],spino:[-.22,.822,.29],
             raptor:[-.54,.04,1.28],pachy:[-.45,.952,3.4],diplo:[-.32,.31,-2.46]}[id];
 const anchor=new T.Vector3(mark[0],H*mark[1],mark[2]);
 let nearest=0,best=Infinity;
 for(let i=0;i<pos.count;i++){
   const d=vert.fromBufferAttribute(pos,i).distanceToSquared(anchor);
   if(d<best){best=d;nearest=i}
 }
 function landmark(out){return skin.getVertexPosition(nearest,out).applyMatrix4(skin.matrixWorld)}
 const cycle=({anky:2.25,tri:2.1,para:1.65,steg:2.55,brach:3.05,spino:2.4,raptor:1.35,pachy:1.8,diplo:3.3})[id],baseY=body.position.y;
 const contacts=hindOnly?[.4,.9]:[.11,.4,.61,.9];
 const soles=(hindOnly?[0,1]:[2,0,3,1]).map(i=>pairs[i].sole);
 const local=new T.Matrix4(),invBody=new T.Quaternion(),invJoint=new T.Quaternion();
 const target=new T.Vector3(),offset=new T.Vector3(),toeAngle=new T.Quaternion();
 function tick(time,dt,W,E,V,F,walkSec,C=0,lift=0,meal=E?walkSec:0){
   const phase=walkSec*2*PI/cycle;
   const slow=sin(time*1.4),breath=sin(time*2.32);
   // Fast compression at contact, slower recovery as weight passes over the foot.
   let weight=0;
   for(const beat of contacts){
     const age=((walkSec/cycle+1-beat)%1)*cycle;
     weight+=age*13*Math.exp(1-age*13);
   }
   const bite=Math.exp(-(((meal-.53)/.15)**2));
   const chew=meal>.69?(.5-.5*cos((meal-.69)*10.4))*Math.exp(-.33*(meal-.69)):0;
   const swallow=Math.exp(-(((meal-2.38)/.26)**2));
   const dip=E*(.85*bite+.58*chew-.57*swallow);
   body.position.y=baseY+.014*breath+W*(.029*cos(phase*2-.18)-compression*weight);
   body.position.x=W*(hindOnly?.14:.069)*sin(phase+.28);
   body.rotation.z=.004*slow+W*(hindOnly?.039:.024)*sin(phase+.13);
   body.rotation.x=W*(.012*cos(phase-.8)+.007*weight);
   body.rotation.y=.015*sin(time*.77)+W*.026*sin(phase+.52);
   neck.rotation.y=-.115-.09*sin(time*.93)-.19*V-.11*F-lift*(long?.064:.125);
   neck.rotation.x=.036*sin(time*1.83)+W*(.029*cos(phase*2-.3)+.018*weight)
     +dip*(long?.051:.086)+.071*V*sin(time*3);
   head.rotation.y=-.10-.125*cos(time*1.54)-.16*V;
   head.rotation.x=.044*sin(time*2.19+.8)+dip*.111+.048*V-.021*W*cos(phase*2-.88);
   head.rotation.z=.045*slow+.057*lift*sin(time*3.1)+.048*E*sin(meal*5.2);
   jaw.rotation.x=jawAngle(id,C,lift,E,bite,chew);
   jaw.rotation.y=.03*E*chew*sin(meal*5.2);palate.visible=jaw.rotation.x>.003;
   // Lower calls use a nod. The long neck tilts more gently.
   neck.rotation.x-=(long?.035:.068)*lift+.016*C;
   head.rotation.x-=({tri:.117,brach:.108,steg:.15,anky:.10,para:.134,spino:.154,raptor:.16,pachy:.083,diplo:.054}[id])*C+.037*lift;
   head.rotation.y-=.048*C;
   body.scale.x=1+.015*breath+.026*lift;
   const showTail=id==='anky'||id==='steg'||id==='diplo';
   const inertia=id==='anky'?.56:long?.81:1;
   tail.rotation.y=inertia*(.133*sin(time*1.48)+.153*W*sin(phase+.8))+(showTail?.36:0)*F*sin(time*3.6);
   tip.rotation.y=inertia*(.195*sin(time*1.48-.75)+.149*W*sin(phase))+(showTail?.3:0)*F*sin(time*3.6-.68);
   tail.rotation.x=.04*cos(time*1.45)+.039*W*cos(phase*2+.86);
   tip.rotation.x=.067*cos(time*1.45-.8)+.04*W*cos(phase*2);
   blink(lids,time,E);
   body.updateMatrix();
   local.copy(body.matrix).invert();
   invBody.copy(body.quaternion).invert();
   for(const l of pairs){
     const p=(walkSec/cycle+(l.sign>0?.5:0)+(l.front?.29:0))%1;
     if(hindOnly&&l.front){
       l.hip.rotation.x=.058*slow+.23*W*cos(phase*l.sign+.7)+.044*V;
       l.knee.rotation.x=-.14*W*cos(phase*l.sign+.28);
       continue;
     }
     const swing=p<.4;
     const u=p/.4,step=swing?sin(PI*u)**2:0;
     const z=(swing?smooth(0,1,u)-.5:.5-(p-.4)/.6)*stride*W;
     const curl=step*W*(l.front?-.37:.39);
     l.hip.rotation.x=-z/(l.hipY*H*.83)-curl*.44;
     l.knee.rotation.x=curl;
     // Constrain the actual sole to the sand even while the shoulders roll.
     // Split the residual correction over the two limb segments to avoid knee pops.
     toeAngle.setFromAxisAngle(xAxis,swing?.098*W*sin(2*PI*u)*step:0);
     target.copy(l.center);
     target.z+=z;target.y=.016+clearance*W*step*(l.front?.91:1);
     target.sub(offset.copy(l.sole.position).applyQuaternion(toeAngle));
     target.applyMatrix4(local).sub(l.hip.position);
     invJoint.copy(l.hip.quaternion).invert();
     target.applyQuaternion(invJoint).sub(l.upper);
     offset.copy(l.lower).applyQuaternion(l.knee.quaternion);
     target.sub(offset);
     l.knee.position.copy(l.upper).addScaledVector(target,.56);
     l.foot.position.copy(l.lower).addScaledVector(target.applyQuaternion(invJoint.copy(l.knee.quaternion).invert()),.44);
     l.foot.quaternion.copy(invJoint).multiply(invJoint.copy(l.hip.quaternion).invert()).multiply(invBody).multiply(toeAngle);
   }
 }
 return {group,focus,mouth,tick,soles,landmark,H,L:geo.boundingBox.max.z-geo.boundingBox.min.z,center:geo.boundingBox.getCenter(new T.Vector3()),cycle};
}
