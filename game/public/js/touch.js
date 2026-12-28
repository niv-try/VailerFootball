// קו המגרש: שני המאמנים (אני, חבר אמיתי ברשת, או מאמן מחשב) והצוות הרפואי
import*as T from'../vendor/three.module.js';import{Player,kitOf,GEST,clamp,lerp}from'./body.js';import{W,canvasTex}from'./stadium.js';
// המלבן: 12 מטר לאורך הקו, ומטר מהקו ועד הספסל. x ו־z יחסיים לפינה שלו
const BX=5.7,OX=6,OZ=-.2,Z0=-W/2-1.2,BZ=3.3,ang=a=>Math.atan2(Math.sin(a),Math.cos(a)),cx=i=>i?13:-13;
export class Coaches{
 constructor(v){this.v=v;this.side=v.mi.side;this.me={x:0,z:1.3,vx:0,vz:0};this.g=0;this.tp=localStorage.vfTp==='1';this.bob=0;this.snd=0;this.ls='';
  this.r=[0,1].map(i=>({i,hum:!!v.mi.hm?.[i],q:[],x:0,z:1.3,r:0,tx:0,tz:1.3,w:2,gt:5+Math.random()*8}));for(const i of[0,1]){const c=v.mi.co?.[i];if(c)this.r[i].q.push([performance.now(),...c]);if(i!==this.side&&v.mi.hm?.[i])this.tag(i,v.mi.hm[i])}}
 // שם מעל הראש של מאמן אמיתי, ומה שהוא מסמן עכשיו
 tag(i,n){const c=document.createElement('canvas');c.width=512;c.height=160;const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;const s=new T.Sprite(new T.SpriteMaterial({map:t,transparent:true,depthWrite:false,fog:false,toneMapped:false}));s.scale.set(1.5,.47,1);s.renderOrder=5;this.v.s.add(s);this.r[i].tag={s,c,t,n};this.word(i,'')}
 word(i,w){const g=this.r[i].tag;if(!g||g.w===w)return;g.w=w;const x=g.c.getContext('2d');x.clearRect(0,0,512,160);x.textAlign='center';x.textBaseline='middle';x.direction='rtl';const box=(y,h,s,bg,fg,f)=>{x.font=`700 ${f}px Rubik,Arial`;const k=Math.min(500,x.measureText(s).width+44);x.fillStyle=bg;x.beginPath();x.roundRect(256-k/2,y,k,h,h/2);x.fill();x.fillStyle=fg;x.fillText(s,256,y+h/2+2,460)};if(w)box(4,78,w,'#ffd84d','#14181d',50);box(96,58,g.n,'rgba(12,17,23,.82)','#e6ecf2',36);g.t.needsUpdate=true}
 // הודעה מהמאמן השני
 net(o){const r=this.r[o.i];if(!r||o.i===this.side)return;r.hum=true;const n=performance.now();if(o.p){r.q.push([n,...o.p]);if(r.q.length>30)r.q.shift()}if(o.g)this.play(o.i,o.g)}
 play(i,g){const d=GEST.find(x=>x[0]===g);if(!d)return;this.v.co[i].play(g);if(this.r[i].tag){this.word(i,d[2]);this.r[i].wt=2.6}}
 gesture(g){if(this.side<0||!GEST.some(x=>x[0]===g))return;this.v.co[this.side].play(g);this.g=2.5;this.push(g)}
 // מבט על המאמן השני
 lookAt(on){this.lk=on?5:0}
 push(g){const m=this.me,a=[m.x,m.z,this.v.co[this.side].rot,Math.hypot(m.vx,m.vz)].map(x=>Math.round(x*100)/100),k=a.join();if(!g&&k===this.ls)return;this.ls=k;this.v.o.onCoach?.({x:a[0],z:a[1],r:a[2],s:a[3],g:g||0})}
 // הורחק: הולך לכיוון המנהרה ונעלם
 leave(i){this.r[i].gone??=performance.now();if(this.r[i].tag)this.r[i].tag.s.visible=false}
 // לאן צריך ללכת כדי לחזור למלבן, ביחס לכיוון שאליו מסתכלים: 0 קדימה, חיובי שמאלה
 back(){const m=this.me,dx=clamp(m.x,-4.4,4.4)-m.x,dz=m.z-clamp(m.z,.7,2.6);return ang(Math.atan2(dx,dz)-(this.v.yaw||0))}
 home(){this.me.x=clamp(this.me.x,-BX,BX);this.me.z=clamp(this.me.z,0,BZ);this.edge=0}
 goal(t){for(const r of this.r){if(r.i===this.side||r.hum||r.gone)continue;r.gt=9;setTimeout(()=>!this.v.gone&&this.v.co[r.i].play(t===r.i?26:27),500+Math.random()*500)}}
 // העין שלי, ומהלך ההליכה: חופשי בתוך המלבן, לפי הכיוון שאליו מסתכלים
 eye(dt){const v=this.v,K=v.keys,m=this.me,P=v.pad||[0,0],f=((K.KeyW||K.ArrowUp)?1:0)-((K.KeyS||K.ArrowDown)?1:0)+P[1],s=((K.KeyA||K.ArrowLeft)?1:0)-((K.KeyD||K.ArrowRight)?1:0)-P[0],y=v.yaw||0,l=Math.max(1,Math.hypot(f,s)),sp=(K.ShiftLeft||K.ShiftRight)?4.2:2.1,k=1-Math.exp(-dt*8);
  const i=this.side<0?0:this.side;m.vx=lerp(m.vx,(Math.sin(y)*f+Math.cos(y)*s)/l*sp,k);m.vz=lerp(m.vz,(Math.cos(y)*f-Math.sin(y)*s)/l*sp,k);const wx=m.x+m.vx*dt,wz=m.z-m.vz*dt,ins=Math.abs(m.x)<=OX&&m.z>=OZ;let nx=clamp(wx,-24,24),nz=clamp(wz,-34,BZ);if(ins&&(Math.abs(nx)>OX||nz<OZ)){this.edge=(this.edge||0)+dt;if(this.edge<(v.mi.cy?.[i]?.95:.45)||this.lock){nx=clamp(nx,-OX,OX);nz=Math.max(OZ,nz)}else{this.edge=0;nx+=Math.sign(nx)*(Math.abs(nx)>OX?.3:0);if(nz<OZ)nz-=.4}}else this.edge=0;if(nx!==m.x+m.vx*dt)m.vx=0;if(nz!==m.z-m.vz*dt)m.vz=0;m.x=nx;m.z=nz;
  const q=Math.hypot(m.vx,m.vz);this.bob+=q*dt*3.1;const X=cx(i)+m.x,Z=Z0-m.z,up=1.735+Math.sin(this.bob*2)*.022*Math.min(1,q);if(this.tp&&this.side>=0){const a=y+.26,z=Math.max(-W/2-6.3,Z-Math.cos(a)*2.7);return[X-Math.sin(a)*2.7,2.12,z]}return[X+Math.sin(y)*.17,up,Z+Math.cos(y)*.17]}
 update(dt,b){const v=this.v,n=performance.now();if(this.g>0)this.g-=dt;for(const r of this.r){const p=v.co[r.i];if(r.gone){const a=(n-r.gone)/1000;if(a>9){p.root.visible=false;continue}const q=p.root.position,zz=-W/2-4.7;if(p.fpv&&v.cam!=='coach')p.eyes(false);p.update(dt,q.x-Math.sign(cx(r.i))*1.9*dt,q.z+clamp(zz-q.z,-1,1)*dt,-Math.sign(cx(r.i))*1.9,0,null);continue}if(r.i===this.side){const m=this.me,X=cx(r.i)+m.x,Z=Z0-m.z,fc=v.cam==='coach'?v.yaw||0:Math.atan2(b.x-X,b.z-Z);p.update(dt,X,Z,m.vx,m.vz,fc);{const on=v.lc==='coach'&&v.cam==='coach'&&!this.tp;if(on!==!!p.fpv)p.eyes(on)}if(v.cam!=='coach'){m.vx=m.vz=0}if((this.snd+=dt)>.09){this.snd=0;this.push(0)}continue}
   let vx=0,vz=0,fc;if(r.hum){// משחזרים את התנועה של המאמן השני 160 אלפיות אחורה, כדי שתהיה חלקה
     const t=n-160,q=r.q;while(q.length>2&&q[1][0]<t)q.shift();const a=q[0],c=q[1];let x=r.x,z=r.z;if(a){if(c&&c[0]>t&&c[0]-a[0]<600){const k=clamp((t-a[0])/(c[0]-a[0]||1),0,1);x=lerp(a[1],c[1],k);z=lerp(a[2],c[2],k);fc=a[3]+ang(c[3]-a[3])*k}else{const e=c&&c[0]<=t?c:a;x=lerp(r.x,e[1],1-Math.exp(-dt*9));z=lerp(r.z,e[2],1-Math.exp(-dt*9));fc=e[3]}}vx=(x-r.x)/Math.max(dt,.004);vz=-(z-r.z)/Math.max(dt,.004);r.vx=lerp(r.vx||0,clamp(vx,-5,5),1-Math.exp(-dt*12));r.vz=lerp(r.vz||0,clamp(vz,-5,5),1-Math.exp(-dt*12));vx=r.vx;vz=r.vz;r.x=x;r.z=z}
   else{r.w-=dt;if(r.w<0){r.w=2.5+Math.random()*6;r.tx=(Math.random()-.5)*2*BX*.85;r.tz=.2+Math.random()*2}const dx=r.tx-r.x,dz=r.tz-r.z,d=Math.hypot(dx,dz),s=Math.min(1.5,d*1.5);if(d>.05){vx=dx/d*s;vz=-dz/d*s;r.x+=vx*dt;r.z-=vz*dt}r.gt-=dt;if(r.gt<0){r.gt=6+Math.random()*11;const e=v.exT?.[r.i]??.2,l=e>.5?[21,24,26]:[21,22,23,24,28,25];p.play(l[Math.floor(Math.random()*l.length)])}}
   const X=cx(r.i)+r.x,Z=Z0-r.z;p.update(dt,X,Z,vx,vz,fc??Math.atan2(b.x-X,b.z-Z));const g=r.tag;if(g){g.s.position.set(X,2.34,Z);const d=v.c.position.distanceTo(g.s.position),k=clamp(d*.075*(v.c.fov/50),.8,3.2);g.s.scale.set(1.5*k,.47*k,1);if(r.wt>0&&(r.wt-=dt)<=0)this.word(r.i,'')}}}
}
// שני אנשי צוות: רצים מהספסל, כורעים ליד הפצוע, מטפלים, וחוזרים. אם הוא מוחלף הם מלווים אותו החוצה
export class Medics{constructor(v){this.v=v;this.l=[]}
 call(pl,e){const v=this.v,t=pl.info.team,x=cx(t);for(const s of[-1,1]){const p=new Player({id:6100+s+t*10,num:'',h:177+s*3},{...kitOf(['#f2552c','#ffffff',0]),short:'#1b2230',sock:'#1b2230',sock2:'#1b2230'},false,v.s,{tex:512});p.fid=1;if(s>0)p.root.add(bag(p));this.l.push({p,s,pl,x:x+s*.9,z:-W/2-4.6,home:x,t:0,end:e.run+e.tm,out:0})}}
 update(dt){this.l=this.l.filter(m=>{m.t+=dt;const p=m.p,g=m.pl.root,q=g.position,h=m.pl.rot||0,here=m.pl.root.parent&&m.pl.root.visible;let tx,tz,v=6.2,near=0;if(m.t<m.end&&here){const c=Math.cos(h),s=Math.sin(h),lx=m.s*.8,lz=m.s>0?-.15:-.7;tx=q.x+c*lx+s*lz;tz=q.z-s*lx+c*lz;near=1}else if(here&&m.t<m.end+12&&m.pl.info&&this.v.mi.pend?.[m.pl.info.team]?.some(x=>x[0]===m.pl.id)){tx=q.x+m.s*.8;tz=q.z-.3;v=3}else{p.kneel=0;tx=m.home+m.s*.9;tz=-W/2-4.8;v=3.2;m.out=1}
  const dx=tx-m.x,dz=tz-m.z,d=Math.hypot(dx,dz),sp=Math.min(v,d*3);if(d>.03){m.x+=dx/d*sp*dt;m.z+=dz/d*sp*dt}p.kneel=near&&d<.3&&m.pl.down>.5?1:0;p.update(dt,m.x,m.z,d>.15?dx/d*sp:0,d>.15?dz/d*sp:0,near?Math.atan2(q.x-m.x,q.z-m.z):null);if(m.out&&d<.3||m.t>70){p.dispose();return false}return true})}
}
function bag(){const c=canvasTex(64,64,g=>{g.fillStyle='#d9dde1';g.fillRect(0,0,64,64);g.fillStyle='#2f8f5b';g.fillRect(26,12,12,40);g.fillRect(12,26,40,12)}),b=new T.Mesh(new T.BoxGeometry(.36,.26,.17),new T.MeshLambertMaterial({map:c}));b.position.set(.34,.72,-.02);b.castShadow=true;return b}
