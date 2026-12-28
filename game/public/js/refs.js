// צוות השופטים: שופט ראשי שרץ באלכסון של המגרש, שני קוונים על קו הנבדל, ושופט רביעי בין הספסלים.
// הצבע נבחר כך שיהיה רחוק מהחולצות של שתי הקבוצות ושל שני השוערים
import*as T from'../vendor/three.module.js';import{Player,clamp,lerp}from'./body.js';import{L,W}from'./stadium.js';
const KITS=['#f3e14b','#15171c','#e2322c','#25b7d9','#ff7a1a','#7a3fc4','#39d36b','#f06bb2'],rgb=h=>[1,3,5].map(i=>parseInt(h.slice(i,i+2),16)),lum=c=>c[0]*.3+c[1]*.59+c[2]*.11;
// מרחק צבע כמו שהעין רואה אותו בקירוב
const far=(a,b)=>{const x=rgb(a),y=rgb(b),r=(x[0]+y[0])/2;return Math.sqrt((2+r/256)*(x[0]-y[0])**2+4*(x[1]-y[1])**2+(2+(255-r)/256)*(x[2]-y[2])**2)};
export const refColor=(used,grass='#4c7a38')=>KITS.map(k=>[Math.min(...used.map(u=>far(k,u)),far(k,grass)*1.3),k]).sort((a,b)=>b[0]-a[0])[0][1];
const HX=L/2,HZ=W/2;
export class Crew{
 constructor(v){this.v=v;const c=this.color=refColor([v.kit[0].shirt,v.kit[1].shirt,v.kit[0].shirt2,v.kit[1].shirt2].slice(0,2).concat(v.gkk.map(k=>k.shirt))),dk=c==='#15171c',tr=lum(rgb(c))>90?'#15171c':'#e9ecef',kit={c:[c,tr],shirt:c,shirt2:tr,pat:0,numc:tr,short:'#15171c',sock:'#15171c',sock2:dk?'#e9ecef':c};
  const mk=(i,x,z)=>{const p=new Player({id:3000+i,num:'',h:[183,179,180,181][i]},kit,false,v.s,{tex:512,hands:1});p.fid=1;return{p,x,z,vx:0,vz:0,q:[],i}};
  this.ref=mk(0,-6,9);this.ar=[mk(1,10,HZ+.95),mk(2,-10,-HZ-.62)];this.four=mk(3,0,-HZ-2.2);this.l=[this.ref,...this.ar,this.four];
  const fl=new T.MeshLambertMaterial({color:'#ffe11a',side:T.DoubleSide,emissive:'#5a4a00'}),st=new T.MeshLambertMaterial({color:'#e8e8e8'});
  for(const a of this.ar){const g=new T.Group(),s=new T.Mesh(new T.CylinderGeometry(.011,.011,.62,6),st),f=new T.Mesh(new T.PlaneGeometry(.36,.32,6,1),fl);s.position.y=-.36;f.position.set(.18,-.5,0);s.castShadow=f.castShadow=true;g.add(s,f);a.p.hand[0].add(g);a.flag=f}
  const cd=this.card=new T.Mesh(new T.BoxGeometry(.12,.17,.008),new T.MeshBasicMaterial({color:'#ffd800',toneMapped:false}));cd.position.set(0,-.2,.02);cd.visible=false;this.ref.p.hand[0].add(cd);this.kind='kickoff';this.team=0;this.t=0}
 // לאיזה כיוון קבוצה תוקפת: השוער שלה עומד בצד השני
 atk(t){const P=this.v.P,g=P.slice(t*11,t*11+11).find(p=>p.info.role==='GK'&&p.root.visible);return g?g.root.position.x<0?1:-1:t?-1:1}
 side(x){return x>=0?this.ar[0]:this.ar[1]}
 say(w,...a){w.q.length=0;w.q.push(...a)}
 // אירוע מהמשחק, והתנועה הרשמית שלו
 ev(e){const b=this.v.ball.position,r=this.ref,dir=s=>s>0?Math.PI/2:-Math.PI/2,W_={s:'wh',d:.75,stop:1},t=e.team;const P=e.pid!=null?this.v.P.find(p=>p.id===e.pid):null;switch(e.type){
  case'foul':case'hand':this.say(r,W_,{s:'side',f:dir(this.atk(1-t)),d:2});break;
  case'penalty':{const s=this.atk(t);this.say(r,W_,{s:'spot',at:[s*(HX-11),0],go:[s*(HX-17),4],d:2.6});break}
  case'advantage':this.say(r,{s:'adv',f:dir(this.atk(t)),d:1.8});break;
  case'offside':this.say(r,{d:.35},W_,{s:'up',d:3.4});this.say(this.side(b.x),{s:'up',d:1.9,stop:1},{s:'side',in:1,d:1.8,stop:1});break;
  case'yellow':case'red':if(P){const c=(col,d)=>({s:'card',col,at:P,near:P,d,stop:1});r.q=r.q.filter(q=>q.s==='wh');if(e.type==='red'&&e.second)r.q.push(c('#ffd800',1.3),{d:.25},c('#e3202a',2.4));else r.q.push(c(e.type==='red'?'#e3202a':'#ffd800',2.2));if(e.type==='red')r.q.push({s:'side',f:Math.PI,d:1.4})}break;
  case'cyel':case'cred':{const x=t?13:-13,q={go:[x,-HZ+2.2],at:[x,-HZ-3],near:1,stop:1};if(e.type==='cred'&&e.second)r.q.push({...q,s:'card',col:'#ffd800',d:1.3},{d:.2});r.q.push({...q,s:'card',col:e.type==='cred'?'#e3202a':'#ffd800',d:2.4});if(e.type==='cred')r.q.push({...q,s:'side',d:1.4});break}
  case'goal':this.say(r,W_,{s:'side',at:[0,0],d:2.2});break;
  case'corner':{const s=this.atk(t),z=Math.sign(b.z)||1;this.say(r,{s:'side',at:[s*HX,z*HZ],d:1.6});if(this.side(s)===(z>0?this.ar[0]:this.ar[1]))this.say(this.side(s),{s:'spot',at:[s*HX,z*HZ],d:1.6});break}
  case'injury':this.say(r,W_,{s:'up',near:P,at:P,d:1.2});break;
  case'ht':case'ft':case'ft90':case'eth':this.say(r,W_,{s:'side',f:Math.PI,d:2.4});break;
  case'board':case'sub':this.say(this.four,{s:'up',d:2.2});break}}
 // סוג המצב הנייח ומי מחדש
 sp(k,t){k=k||null;if(k===this.kind&&t===this.team)return;const was=this.kind;this.kind=k;this.team=t??0;const b=this.v.ball.position;if(k==='throw'&&was!=='throw'){const a=b.z>0?this.ar[0]:this.ar[1],f=this.atk(this.team)>0?Math.PI/2:-Math.PI/2;if(a===this.side(b.x))this.say(a,{s:'side',f,d:1.7});this.say(this.ref,{s:'side',f,d:1.2})}
  if(k==='goalkick'){const a=this.side(b.x);this.say(a,{s:'side',in:1,d:1.5});this.say(this.ref,{s:'spot',at:[b.x,b.z],d:1.3})}
  if(k==='kickoff')this.wt=1;if(!k&&was==='kickoff')this.wt=0}
 // איפה השופט צריך להיות עכשיו
 spot(b){const k=this.kind,s=Math.sign(b.x)||1,a=this.atk(this.team),z=Math.sign(b.z)||1;if(k==='kickoff')return[-a*7,8];if(k==='corner')return[s*(HX-14.5),-z*7.5];if(k==='pen')return[s*(HX-10.5),9.6];if(k==='goalkick')return[s*14,7];if(k==='throw')return[clamp(b.x-a*3,-46,46),b.z-z*15];if(k==='free')return a*b.x>HX-34?[b.x+a*5,b.z-z*8.5]:[b.x+a*9,b.z-z*9];if(k==='celebrate')return[b.x*.35,6];
  // במשחק פתוח: על האלכסון, מאחורי המהלך ולצידו, כ-12 מטר מהכדור ומחוץ לקווי המסירה
  const D=clamp(b.x*.36,-17,17);let x=b.x*.84-Math.sign(this.bv||1)*5,y=D*.55+b.z*.45,dx=x-b.x,dy=y-b.z,d=Math.hypot(dx,dy);if(d<9.5){if(d<.5){dx=-s;dy=-z*.8;d=Math.hypot(dx,dy)}x=b.x+dx/d*9.5;y=b.z+dy/d*9.5}return[clamp(x,-HX+9,HX-9),clamp(y,-HZ+7,HZ-7)]}
 // קו הנבדל: השחקן השני מאחור, או הכדור אם הוא קרוב יותר לשער
 line(s,b){const P=this.v.P,X=[];for(const p of P)if(p.root.visible&&this.atk(p.info.team)===-s)X.push(p.root.position.x*s);X.sort((a,b)=>b-a);return clamp(Math.max(X[1]??0,b.x*s),0,HX)}
 update(dt,b){const v=this.v;if(!dt)return;this.t+=dt;this.bv=lerp(this.bv||0,(b.x-(this.bx??b.x))/dt,1-Math.exp(-dt*1.5));this.bx=b.x;if(v.P.frozen)return;const lost=v.P.some(p=>p.info.role==='GK');
  for(const w of this.l){const p=w.p,A=w.q[0];let tx=w.x,tz=w.z,vm=5.6,f=Math.atan2(b.x-w.x,b.z-w.z),hold=false,sg=null;
   if(w===this.ref){[tx,tz]=this.spot(b);vm=clamp(2.4+Math.hypot(tx-w.x,tz-w.z)*.55,2.4,7.6)}
   else if(w===this.four){tx=clamp(b.x*.05,-3,3);vm=1.4}
   else{const s=w.i===1?1:-1;tx=lost?s*this.line(s,b):w.x;vm=7.4}
   if(A){A.t??=0;A.w??=0;let ok=true;const at=A.at&&(A.at.root?[A.at.root.position.x,A.at.root.position.z]:A.at);if(at)f=Math.atan2(at[0]-w.x,at[1]-w.z);if(A.f!=null)f=A.f;if(A.in)f=w.z>0?Math.PI:0;
    if(A.go||A.near&&at){const g=A.go||[at[0]+(w.x-at[0])/Math.max(.1,Math.hypot(w.x-at[0],w.z-at[1]))*1.9,at[1]+(w.z-at[1])/Math.max(.1,Math.hypot(w.x-at[0],w.z-at[1]))*1.9],d=Math.hypot(g[0]-w.x,g[1]-w.z);[tx,tz]=g;vm=7;if(A.near&&d>.9&&A.w<4.2&&!A.t){ok=false;A.w+=dt}else if(A.near)hold=true}
    if(A.stop&&!A.near)hold=true;if(ok){A.t+=dt;if(A.t<A.d)sg=A.s||null;else w.q.shift()}
    if(w===this.ref){const c=ok&&A.s==='card'&&A.t>.18;this.card.visible=!!c;if(c)this.card.material.color.set(A.col)}}
   else if(w===this.ref)this.card.visible=false;
   let dx=tx-w.x,dz=tz-w.z;const d=Math.hypot(dx,dz);let sp=hold||d<(w===this.ref?.9:.25)?0:Math.min(vm,d*1.5);let gx=d>.01?dx/d*sp:0,gz=d>.01?dz/d*sp:0;
   if(w===this.ref&&!A?.near){// לא מפריע: מתרחק משחקנים ומהכדור
    for(const o of v.P){const q=o.root.position,x=w.x-q.x,z=w.z-q.z,e=Math.hypot(x,z);if(o.root.visible&&e<2&&e>.01){gx+=x/e*(2-e)*2.4;gz+=z/e*(2-e)*2.4}}const x=w.x-b.x,z=w.z-b.z,e=Math.hypot(x,z);if(!this.kind&&e<6&&e>.01&&!hold){gx+=x/e*(6-e)*1.1;gz+=z/e*(6-e)*1.1}}
   const k=1-Math.exp(-dt*(hold?7:3.2));w.vx=lerp(w.vx,gx,k);w.vz=lerp(w.vz,gz,k);if(w!==this.ref)w.vz=0;w.x+=w.vx*dt;w.z+=w.vz*dt;p.sig=sg;p.update(dt,w.x,w.z,w.vx,w.vz,f);if(w.flag)w.flag.rotation.y=Math.sin(this.t*7+w.i)*.25*Math.min(1,.2+p.spd*.2)}}
}
