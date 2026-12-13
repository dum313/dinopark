import * as T from 'three';

// The z/y coordinates are sampled along each model's resting lip line.
// The y offset is relative to the snout height, in the same units as the rig.
const profiles={
  tri:[[3.52,.02],[3.91,-.005],[4.26,-.08],[4.32,-.15],[4.49,-.45],[5,-.62]],
  steg:[[3.88,.11],[4.09,.09],[4.43,.145],[4.59,.132],[4.77,.006],[4.86,-.032],[5,-.15]],
  anky:[[3.81,.13],[4.15,.158],[4.49,-.024],[4.68,-.11],[4.762,-.205],[4.805,-.42],[5,-.58]],
  brach:[[4.31,.086],[4.47,.08],[4.83,.043],[5,.024]],
  para:[[3.76,.15],[4.25,.061],[4.61,-.084],[5,-.117]],
  spino:[[3.22,.39],[3.61,.344],[3.84,.31],[4.18,.13],[4.66,.012],[5,-.014]],
  raptor:[[3.88,.084],[4.22,.053],[4.55,-.012],[5,-.026]],
  pachy:[[3.82,.39],[4.15,.438],[4.35,.406],[4.68,.191],[5,.093]],
  diplo:[[4.57,.092],[4.81,.05],[5,.014]]
};
const limits={tri:.54,steg:.455,anky:.41,brach:.52,para:.44,spino:.43,raptor:.60,pachy:.45,diplo:.55};
const smooth=(a,b,x)=>{const u=T.MathUtils.clamp((x-a)/(b-a),0,1);return u*u*(3-2*u)};
function line(profile,z){
 for(let i=1;i<profile.length;i++){
   const [z0,y0]=profile[i-1],[z1,y1]=profile[i];
   if(z<=z1)return y0+(y1-y0)*Math.max(0,(z-z0)/(z1-z0));
 }
 return profile[profile.length-1][1];
}
export function hingeFor(id){return profiles[id][0]}

// Split crossed triangles at the lip, keeping each copy's UV, normal and
// independent jaw weights. Build a shaded palate and cheek between the rims.
// Runs once on load. All subsequent movement uses ordinary bone transforms.
export function openMuzzle(id,geo,H,lip,headIndex,jawIndex){
 const path=profiles[id],start=path[0][0],length=5-start;
 const pos=geo.attributes.position, count=pos.count,orig=geo.index.array;
 const height=z=>lip*H+line(path,z);
 const d=new Float32Array(count);
 const blend=z=>smooth(start,start+length*.21,z);
 const triangles=[],lining=[],colors=[],joints=[],weights=[];
 const n=[...geo.attributes.normal.array],p=[...pos.array],uv=[...geo.attributes.uv.array];
 const skin=[...geo.attributes.skinIndex.array],w=[...geo.attributes.skinWeight.array];
 for(let i=0;i<count;i++){
   const z=p[i*3+2],y=p[i*3+1];
   d[i]=y-height(z);
   if(z<=start||skin[i*4+3]!==jawIndex)continue;
   const share=w[i*4+2]+w[i*4+3],m=d[i]<0?blend(z):0;
   w[i*4+2]=share*(1-m);w[i*4+3]=share*m;
 }
 function along(a,b,u,arr,size){
   for(let k=0;k<size;k++)arr.push(arr[a*size+k]*(1-u)+arr[b*size+k]*u);
 }
 function edge(a,b,below){
   const t=d[a]/(d[a]-d[b]);
   const j=p.length/3;
   along(a,b,t,p,3);along(a,b,t,n,3);along(a,b,t,uv,2);
   const weight=below?blend(p[3*j+2]):0;
   skin.push(headIndex,jawIndex,0,0);w.push(1-weight,weight,0,0);
   return j;
 }
 const dark=new T.Color(0x190b10),rose=new T.Color(0xa4524a),pink=new T.Color(0xaf5f57);
 const color=new T.Color();
 const depth=({tri:.80,anky:1.04,spino:1.59}[id]||length);
 const center=id==='diplo'?-.084:id==='spino'?.03:0;
 const samples=[];
 function inside(v,below,mid,cheek=false){
   const x=p[3*v],y=p[3*v+1],z=p[3*v+2];
   const scale=blend(z),progress=(z-start)/depth;
   const tongue=below&&mid>0?smooth(.15,.5,progress)*smooth(.96,.67,progress)*smooth(.21,.75,mid):0;
   // Vary the blend towards the tongue's centre so that it rises as the jaw opens.
   const factor=below?scale*(1-.22*tongue):0;
   lining.push(x*(1-mid)+center*mid,y*(1-mid)+height(z)*mid,z);
   const light=smooth(.04,.98,progress);
   const rim=.028+.14*smooth(.4,.03,mid);
   color.copy(dark).lerp(rose,cheek?.035+.085*scale:light*rim*(below?1.25:.62));
   color.lerp(pink,tongue*(.4+.4*light));
   colors.push(color.r,color.g,color.b);
   joints.push(headIndex,jawIndex,0,0);weights.push(1-factor,factor,0,0);
 }
 function bridge(a,b){
   samples.push([p[3*a+2],p[3*a]]);
   for(const lower of [0,1]){
     const ribs=lower?[0,.22,.65,1]:[0,.22,1];
     for(let i=1;i<ribs.length;i++){
       const l=ribs[i-1],h=ribs[i];
       inside(a,lower,l);inside(b,lower,l);inside(b,lower,h);
       inside(a,lower,l);inside(b,lower,h);inside(a,lower,h);
     }
   }
   // Soft tissue joins the upper and lower jaw at the corners.
   const t=((p[a*3+2]+p[b*3+2])*.5-start)/depth;
   if(t<.31){
     inside(a,0,0,true);inside(b,0,0,true);inside(b,1,0,true);
     inside(a,0,0,true);inside(b,1,0,true);inside(a,1,0,true);
   }
 }
 for(let j=0;j<orig.length;j+=3){
   const a=orig[j],b=orig[j+1],c=orig[j+2];
   if(Math.max(p[a*3+2],p[b*3+2],p[c*3+2])<=start||
       ((d[a]<0)===(d[b]<0)&&(d[b]<0)===(d[c]<0))){
     triangles.push(a,b,c);continue
   }
   const face=[a,b,c],upper=[],lower=[],cuts=[];
   for(let k=0;k<3;k++){
     const i=face[k],next=face[(k+1)%3];
     (d[i]<0?lower:upper).push(i);
     if((d[i]<0)!==(d[next]<0)){
       const top=edge(i,next,false);
       cuts.push(top);upper.push(top);lower.push(edge(i,next,true));
     }
   }
   for(const poly of [upper,lower]){
     for(let i=1;i<poly.length-1;i++)triangles.push(poly[0],poly[i],poly[i+1]);
   }
   bridge(cuts[0],cuts[1]);
 }
 // Small inward-leaning teeth are integrated into the same skinned buffer.
 if(id==='raptor'||id==='spino'){
   for(const sign of [-1,1]){
     for(let k=0;k<9;k++){
       const z=start+depth*(.41+.063*k),y=height(z);
       const widths=samples.filter(([zz,x])=>sign*(x-center)>0&&Math.abs(zz-z)<.06).map(([zz,x])=>sign*(x-center));
       const span=Math.max(...widths);
       if(!Number.isFinite(span))continue;
       const r=Math.min(span*.14,depth*.021);
       for(const lower of [0,1]){
         const x=center+sign*(span*.83-r),len=(lower?.054:.083)*depth*(.85+.16*Math.sin(4.7*k));
         const joint=lower?jawIndex:headIndex;
         const lean=lower?.034:-.012;
         for(let i=0;i<7;i++){
           for(let j=0;j<3;j++){
             const tip=j===2,a=(i+j)*Math.PI*2/7;
             const dy=tip?len:-r;
             lining.push(x+(tip?-sign*r*.52:r*Math.sin(a)),y+(lower?dy:-dy),z+lean+(tip?-.48*r:r*Math.cos(a)));
             color.set(tip?0xe0c894:0xb2936c).multiplyScalar(.67+.25*Math.cos(a));
             colors.push(color.r,color.g,color.b);
             joints.push(joint,0,0,0);weights.push(1,0,0,0);
           }
         }
       }
     }
   }
 }
 geo.setIndex(triangles);
 geo.setAttribute('position',new T.Float32BufferAttribute(p,3));
 geo.setAttribute('normal',new T.Float32BufferAttribute(n,3));
 geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));
 geo.setAttribute('skinIndex',new T.Uint16BufferAttribute(skin,4));
 geo.setAttribute('skinWeight',new T.Float32BufferAttribute(w,4));
 const insideGeo=new T.BufferGeometry();
 insideGeo.setAttribute('position',new T.Float32BufferAttribute(lining,3));
 insideGeo.setAttribute('color',new T.Float32BufferAttribute(colors,3));
 insideGeo.setAttribute('skinIndex',new T.Uint16BufferAttribute(joints,4));
 insideGeo.setAttribute('skinWeight',new T.Float32BufferAttribute(weights,4));
 const palate=new T.SkinnedMesh(insideGeo,new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide}));
 palate.name='palate';palate.frustumCulled=false;
 return palate;
}

export function jawAngle(id,call,lift,meal,bite,chew){
 const loudness=Math.pow(call,.76);
 return limits[id]*(.93*loudness+.095*lift+meal*(.57*bite+.295*chew));
}

// Two curved shells turn around the eyeball. The eye itself never changes size.
const shade={rex:0x745439,tri:0x896c4c,steg:0x625a41,anky:0x8a613e,brach:0x89847a,para:0x3c5423,
    spino:0x524b43,raptor:0x574941,pachy:0x7a634c,diplo:0x655a4f};
export function eyelids(id,socket,sign,control,scale=1){
 const frame=new T.Group();frame.name='lids';frame.scale.setScalar(scale);
 if(id!=='rex'){frame.scale.z*=1.24;frame.scale.x*=.94}
 socket.add(frame);
 const mat=new T.MeshStandardMaterial({color:shade[id],roughness:.86,side:T.DoubleSide,vertexColors:true});
 const half=new T.SphereGeometry(1.05,22,10,0,2*Math.PI,0,Math.PI*.507);
 const c=[];
 for(let i=0;i<half.attributes.position.count;i++){
   const y=half.attributes.position.getY(i);
   const f=.21+.79*smooth(-.015,.148,y);
   c.push(f,f,f);
 }
 half.setAttribute('color',new T.Float32BufferAttribute(c,3));
 const top=new T.Mesh(half,mat),bottom=new T.Mesh(half,mat);
 bottom.scale.y=-1;frame.add(top,bottom);
 control.push({top,bottom,sign,frame});
}
export function tyrantLids(root,head){
 const result=[];
 for(const sign of [-1,1]){
   const eye=root.getObjectByName(sign===1?'EyeL':'EyeR');
   if(!eye)continue;
   const socket=new T.Group();
   socket.position.copy(head.worldToLocal(eye.getWorldPosition(new T.Vector3())));
   // Orient against the eyes' common axis in bind pose.
   const q=head.getWorldQuaternion(new T.Quaternion()).invert();
   socket.quaternion.copy(q).multiply(new T.Quaternion().setFromAxisAngle(new T.Vector3(0,1,0),-.41));
   head.add(socket);eyelids('rex',socket,sign,result,.0085);
 }
 return result;
}
export function blink(lids,time,feeding){
 const t=time%8.65;
 // Short closure, a beat with both lids shut, then a gentler reveal.
 const pulse=s=>smooth(-.12,-.022,s)*(1-smooth(.018,.169,s));
 const shut=Math.max(pulse(t-1.23),pulse(t-4.59),pulse(t-7.22),feeding*pulse(t-1.55));
 for(const {top,bottom,sign,frame} of lids){
   frame.visible=shut>.001;
   if(!frame.visible)continue;
   top.rotation.z=sign*(1.58-1.68*shut);
   bottom.rotation.z=-sign*(1.58-1.48*shut);
 }
}
