// מנוע המשחק של VailerFootball: סימולציה מרחבית של 22 שחקנים וכדור.
// שנייה אחת של סימולציה = 8.6 שניות בשעון המשחק, כך ש־90 דקות נמשכות כ־10.5 דקות במהירות רגילה.
import {KI,rate,compat,DEF_TAC,STYLES,TKEYS,styleOf} from '../public/js/shared.js';import{Talk}from'./talk.js';
export const L=105,W=68,DT=.1,CLOCK=8.6;
const GOALW=7.32,G=9.8,FR=4.2;
const clamp=(v,a,b)=>v<a?a:v>b?b:v,hyp=Math.hypot,lerp=(a,b,t)=>a+(b-a)*t;
export function rng32(a){return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
export const TUNE={xg:1.5,shoot:1.95,gap:.14,sk:.012,foul:2.75,yellow:.155,tackle:.62,inter:.35,home:1.085};
const ANIM={kick:1,diveL:2,diveR:3,slide:4,head:5,cheer:6,fall:7,throw:8,sad:9,shot:10,long:11,trap:12,place:13,step:30,roul:31,cut:32,roll:33};
// זינוק של שוער נשלח עם המקום המדויק של הכדור: צד, מרחק מהשוער וגובה, כדי שהידיים באמת יגיעו אליו
const dive=(lat,z,right)=>1000+(right?4000:0)+clamp(Math.round(z*10),1,29)*100+clamp(Math.round(Math.abs(lat)*10),0,40);
export class Match extends Talk{
 // opts: {home,away,seed,neutral,ko:false|'et'|'pens',agg:[h,a]|null,live}
 // team: {id,name,xi:[player x11],bench:[...],tac:{form,slots,...},takers,human}
 // player: {id,name,a:[19 attrs],pos:[],cond:0-100,morale:0-100,num}
 constructor(o){super();
  this.o=o;this.r=rng32(o.seed||1);this.t=0;this.clock=0;this.half=1;this.score=[0,0];this.pens=null;
  this.events=[];this.newEvents=[];this.anims=[];this.phase='pre';this.wait=1.5;this.done=false;this.stop=[0,0,0,0];
  this.T=[o.home,o.away].map((t,i)=>this.mkTeam(t,i));
  for(const T of this.T)T.q=T.p.reduce((s,p)=>s+rate(p.d.a,p.slot.role)*compat(p.d.pos,p.slot.role),0)/11;for(const T of this.T)T.gap=clamp((T.q-this.T[1-T.i].q)*TUNE.gap,-14,14);for(const T of this.T)T.p.forEach(p=>this.eff(p,T));
  this.P=[...this.T[0].p,...this.T[1].p];
  this.ball={x:L/2,y:W/2,z:.11,vx:0,vy:0,vz:0};this.own=null;this.last=null;this.prev=null;this.tgt=null;this.kickT=0;this.shot=null;
  this.kickTeam=this.r()<.5?0:1;this.setup('kickoff',this.kickTeam,L/2,W/2,1.5);this.phase='play';
  for(const p of this.P){const q=this.home(p);p.x=q[0];p.y=q[1]}
 }
 g(s=1){return Math.sqrt(-2*Math.log(1-this.r()))*Math.cos(6.283185*this.r())*s}
 mkP(d,team,i,slot){return{d,team,i,slot,x:0,y:0,vx:0,vy:0,en:d.cond??100,dec:0,stun:0,run:0,mark:null,fail:-1,off:false,yel:0,on:0,anim:0,st:{g:0,as:0,sh:0,sot:0,xg:0,pa:0,pk:0,tk:0,in:0,sv:0,fo:0,y:0,rd:0,kp:0,min:0,rat:6.4,og:0,dr:0},e:{}}}
 mkTeam(t,i){const o={...t,i,tac:{...DEF_TAC,...t.tac},subs:0,win:0,winId:null,pend:[],ins:{},tkN:0,tkP:{},shout:null,off:[],mom:0,st:{sh:0,sot:0,xg:0,pos:0,co:0,fo:0,y:0,rd:0,pa:0,pk:0,os:0,z:[0,0,0],hr:0,cs:0,cr:0,th:0,lb:0,ln:0,lnN:0,wd:0,wdN:0,dp:0}};
  o.base={...o.tac};o.psy=t.psy;o.p=t.xi.map((d,k)=>this.mkP(d,i,k,o.tac.slots[k]));o.bench=[...t.bench];o.p.forEach(p=>this.eff(p,o));return o}
 eff(p,t){t=t||this.T[p.team];const c=compat(p.d.pos,p.slot.role),en=.8+.2*Math.min(1,p.en/85),mo=.951+.07*((p.d.morale??70)/100);
  let f=c*en*mo*(t.i===0&&!this.o.neutral?TUNE.home:1)*(1+t.mom*.006)*(p.d.famil??1)*(1+(p.tm||0));if(t.shout&&t.shout.t>this.t)f*=t.shout.f;
  p.f=f;const a=p.d.a,e=p.e;for(const k in KI)e[k]=a[KI[k]]*f+(t.gap||0);p.max=5.1+4.1*Math.min(99,a[KI.pac]*(.72+.28*en))/99}
 dir(team){return (team===0)===(this.half%2===1)?1:-1}
 // המרה לקואורדינטות התקפיות של הקבוצה
 ux(team,x){return this.dir(team)===1?x:L-x} uy(team,y){return this.dir(team)===1?y:W-y}
 fx(team,u){return this.dir(team)===1?u:L-u} fy(team,v){return this.dir(team)===1?v:W-v}
 act(t){return this.T[t].p.filter(p=>!p.off)}
 ev(type,team,p,x={}){const e={m:this.min(),type,team,pid:p?.d.id,name:p?.d.name,score:[...this.score],...x};this.events.push(e);this.newEvents.push(e);return e}
 min(){if(this.half>4)return this.endMin||'120';const base=[0,45,90,105][this.half-1],len=this.half<=2?45:15,m=Math.floor(this.clock/60)+1;return m>len?`${base+len}+${m-len}`:`${base+m}`}
 anim(p,a){this.anims.push([this.P.indexOf(p),a])}
 home(p,poss){ // יעד בסיסי לפי מבנה הקבוצה
  const t=this.T[p.team],b=this.ball,tac=t.tac,bu=this.ux(p.team,b.x),bv=this.uy(p.team,b.y),s=p.slot,line=tac.line-1,ment=tac.ment-2+2;
  if(s.role==='GK'){const d=clamp(bu*.16+(line*1.5),1.2,16);const gy=W/2+(bv-W/2)*clamp(d/(bu+4),.05,.5);return[this.fx(p.team,bu<30?clamp(d,1,5):d),this.fy(p.team,clamp(gy,W/2-9,W/2+9))]}
  let lo,hi,wf,sh;const wide=/^(LW|RW)$/.test(s.role),back=/^(LB|RB)$/.test(s.role),ins=t.ins;
  if(poss){const k=tac.direct===0?1:0;lo=clamp(bu-27+ment*2+line*3+k*4,24,64);hi=clamp(bu+24+ment*2.5-k*5+(tac.direct===2?6:0),56,97);wf=.92+(tac.width-1)*.11;sh=.12+k*.12}
  else{lo=clamp(bu-22+line*5+ment*1.5,9,46+line*7);hi=clamp(bu+9+ment*2+(tac.press-1)*6,32,76);wf=(tac.ment===0?.56:.65)+(tac.width-1)*.05;sh=.36;if(ins.close)wf*=.86}
  if(poss&&bu>60)lo+=3;let u=lo+(clamp(s.x,.14,.95)-.16)/.77*(hi-lo),v=W/2+(s.y-.5)*W*wf+(bv-W/2)*sh;
  const du=s.duty||0;u+=du*(poss?6:2);
  if(poss){ // רוחב ועליות מגנים
   if(tac.width===2&&(wide||back&&bu>52))v=lerp(v,s.y<.5?4:W-4,.6);if(tac.width===0&&wide)v=lerp(v,W/2+(s.y-.5)*34,.55);
   if(back&&bu>48&&(bv-W/2)*(s.y-.5)>0)u+=(tac.width===2?11:0)+Math.max(0,ment)*3.5+(tac.width===0?6:0)}
  else{if(wide)u-=5;if(tac.ment===0&&s.x>.6&&s.x<.86)u-=5}
  return[this.fx(p.team,clamp(u,2,L-3)),this.fy(p.team,clamp(v,2,W-2))]}
 // מעבר: כמה זמן עבר מאז שהכדור החליף ידיים
 ctr(t){const q=this.turn,a=this.T[t].tac;return q&&q.team===t&&this.t-q.t<6.5&&(a.direct===2||a.tempo===2)&&q.u<66}
 cpress(t){const q=this.turn;return q&&q.team!==t&&this.t-q.t<4&&this.T[t].tac.press===2}
 won(p){const u=this.ux(p.team,p.x);if(this.pteam!=null&&this.pteam!==p.team){this.turn={team:p.team,t:this.t,u};if(u>62)this.T[p.team].st.hr++}this.pteam=p.team}
 offLine(team){ // קו הנבדל שהקבוצה התוקפת כפופה לו (בקואורדינטות התקפיות שלה)
  let a=0,b=0;for(const q of this.T[1-team].p){if(q.off)continue;const u=this.ux(team,q.x);if(u>a){b=a;a=u}else if(u>b)b=u}return Math.max(b,this.ux(team,this.ball.x),L/2)}
 near(x,y,team,ex){let bd=1e9,bp=null;for(const p of this.P){if(p.off||p===ex||(team!=null&&p.team!==team))continue;const d=hyp(p.x-x,p.y-y);if(d<bd){bd=d;bp=p}}return[bp,bd]}
 pressure(p){let m=99;for(const q of this.T[1-p.team].p){if(q.off)continue;const d=hyp(q.x-p.x,q.y-p.y);if(d<m)m=d}return m}
 xg(team,x,y,head){const u=this.ux(team,x),v=this.uy(team,y)-W/2,dx=L-u,d=hyp(dx,v),ang=Math.atan2(GOALW*dx,dx*dx+v*v-GOALW*GOALW/4);const an=ang<0?ang+Math.PI:ang;
  const z=-3.0+2.9*an-.085*d+(head?-1.0:0)+.95;return 1/(1+Math.exp(-z))*(dx<.5?.2:1)}
 setup(kind,team,x,y,wait,taker){ // מצב נייח
  this.spN=(this.spN||0)+1;this.sp={kind,team,x,y,t:wait,taker:taker||null};this.own=null;this.shot=null;this.tgt=null;const b=this.ball;b.vx=b.vy=b.vz=0;b.z=.11;
  if(kind!=='celebrate'&&!taker){let pool=this.act(team);const field=pool.filter(p=>p.slot.role!=='GK');
   if(kind==='goalkick')this.sp.taker=pool.find(p=>p.slot.role==='GK')||field[0];
   else if(kind==='kickoff')this.sp.taker=field.slice().sort((a,b)=>b.slot.x-a.slot.x)[0];
   else if(kind==='throw')this.sp.taker=field.map(p=>[hyp(p.x-x,p.y-y)+(/B$/.test(p.slot.role)&&p.slot.role!=='CB'?-14:0),p]).sort((a,b)=>a[0]-b[0])[0][1];
   else{const k=kind==='pen'?'pen':kind==='corner'?'cor':'fk',w=this.T[team].takers?.[k];this.sp.taker=field.find(p=>p.d.id===w)||field.map(p=>[kind==='pen'?p.e.fin*.6+p.e.cmp*.5:kind==='corner'?p.e.crs+p.e.tec*.3:p.e.lng*.4+p.e.crs*.4+p.e.tec*.4,p]).sort((a,b)=>b[0]-a[0])[0][1]}}
 }
 spTarget(p){const s=this.sp,tm=s.team,att=p.team===tm;
  if(p===s.taker){const d=this.dir(tm);if(s.kind==='throw')return[s.x,s.y<W/2?-.3:W+.3];if(s.rs>1&&s.rs<4)return s.run;if(s.rs===4)return[s.x+s.dv[0]*1.5,s.y+s.dv[1]*1.5];const v=this.runUp(s);return[s.x-v[0]*.55,s.y-v[1]*.55]}
  if(s.kind==='kickoff'){const h=this.home(p);const u=this.ux(p.team,h[0]);let uu=p.slot.role==='GK'?4:Math.min(p.slot.x*50+6,50.5);let y=this.fy(p.team,W/2+(p.slot.y-.5)*W*.85);if(!att&&hyp(uu-52.5,y-W/2)<10)uu=42;return[this.fx(p.team,uu),y]}
  if(s.kind==='corner'){const role=p.slot.role;if(role==='GK')return[this.fx(p.team,att?14:.9),W/2];const i=p.i,near=s.y<W/2?-1:1;
   if(att){if((role==='LB'||role==='RB')&&p.slot.x<.5)return[this.fx(p.team,60),this.fy(p.team,p.slot.y*W)];if(role==='DM')return[this.fx(p.team,80),W/2+near*4];return[this.fx(p.team,L-5-(i*2.7)%9),W/2+near*2-((i*3.7)%11)*near+3]}
   if(p.slot.x>.88)return[this.fx(p.team,38),W/2];return[this.fx(p.team,3+(i*2.3)%9),W/2+near*2-((i*3.7)%11)*near+3.6]}
  if(s.kind==='pen'){if(p.team!==tm&&p.slot.role==='GK')return[this.fx(p.team,.3),W/2];const h=this.fx(tm,L-20.9-(p.i%4)*1.3);return[h,10+p.i*4.4+(p.team?1.8:0)]}
  if(s.kind==='free'){const h=this.home(p,att),u=this.ux(tm,s.x);this.runUp(s);
   // כדור חופשי מסוכן: ההגנה מחזיקה קו, והתוקפים עומדים עליו ולא מאחוריו. רק כשהבועט רץ כולם פורצים לשער
   if(s.big&&p.slot.role!=='GK'){const v=s.y-W/2,gd=hyp(L-u,v),wall=gd<30&&Math.abs(v)<23?[5,6,7,8]:[6],ln=Math.min(L-6,Math.max(gd>31?L-17:gd>23?L-13:L-9,u+2)),run=s.rs===4,far=-Math.sign(v)*2.5;
    if(att){const bx=q=>['CB','ST','AM','LW','RW'].includes(q.slot.role),A=this.act(tm).filter(q=>q!==s.taker&&bx(q)),k=A.indexOf(p),n=A.length;
     if(k>=0)return[this.fx(tm,run?ln-.3:ln-1.4-(k%3)*1.1),W/2+far+(k-(n-1)/2)*3.1];
     if(p.slot.role==='DM'||/B$/.test(p.slot.role))return[this.fx(tm,Math.min(u-4,58)),W/2+(p.slot.y-.5)*34];
     const C=this.act(tm).filter(q=>q!==s.taker&&!bx(q)&&q.slot.role==='CM');return C[0]===p?[this.fx(tm,u-1),clamp(s.y-Math.sign(v||1)*8,3,W-3)]:[this.fx(tm,Math.min(ln-7,L-20)),W/2+(p.slot.y-.5)*26]}
    if(!wall.includes(p.i)){if(p.slot.x>.88)return[this.fx(tm,L-42),W/2];const D=this.act(p.team).filter(q=>q.slot.role!=='GK'&&!wall.includes(q.i)&&q.slot.x<=.88),k=D.indexOf(p);let x=this.fx(tm,run?ln+1.5:ln+.2),y=W/2+far+(k-(D.length-1)/2)*3.1+1;const e=hyp(x-s.x,y-s.y);if(e<9.6){x=s.x+(x-s.x)/(e||1)*9.7;y=s.y+(y-s.y)/(e||1)*9.7}return[x,y]}
    if(wall.length===1){const gx=this.fx(tm,L),dx=gx-s.x,dy=W/2-s.y,d=hyp(dx,dy);return[s.x+dx/d*9.6,s.y+dy/d*9.6]}}
   if(att&&p.slot.role!=='GK')h[0]=this.fx(tm,Math.min(this.ux(tm,h[0]),Math.max(this.offLine(tm)-1,u)));if(!att&&u>68&&[5,6,7,8].includes(p.i)){const gx=this.fx(tm,L),dx=gx-s.x,dy=W/2-s.y,d=hyp(dx,dy),k=p.i-6.5;return[s.x+dx/d*9.2-dy/d*k*.7,s.y+dy/d*9.2+dx/d*k*.7]}
   if(!att){const d=hyp(h[0]-s.x,h[1]-s.y);if(d<9.2){return[s.x+(h[0]-s.x||1)/(d||1)*9.5,s.y+(h[1]-s.y)/(d||1)*9.5]}}return h}
  if(s.kind==='goalkick'){const h=this.home(p,att);if(att&&p.slot.role==='CB')return[this.fx(tm,12),this.fy(tm,p.slot.y<.5?18:50)];if(!att){const u=this.ux(p.team,h[0]);return[this.fx(p.team,Math.min(u,L-20)),h[1]]}return h}
  if(s.kind==='celebrate'){if(p.team===tm&&p.slot.role!=='GK'){const c=s.by;if(p===c){return[this.fx(tm,L-4),s.cy]}return[c.x-(p.i%3-1)*1.4-this.dir(tm)*1.2,c.y+((p.i*7)%5-2)*.9]}return[(p.x*3+this.fx(p.team,p.slot.x*45+5))/4,p.y]}
  const h=this.home(p,att);if(!att){const d=hyp(h[0]-s.x,h[1]-s.y);if(d<3)return[s.x+(h[0]-s.x)/(d||1)*3.2,s.y+((h[1]-s.y)/(d||1)||(s.y<W/2?1:-1))*3.2]}return h}
 // בעיטה נייחת: כיוון ההרצה, ונקודת המוצא שלה
 runUp(s){if(s.dv)return s.dv;const u=this.ux(s.team,s.x),v=Math.abs(s.y-W/2),gd=hyp(L-u,v);s.big=s.kind!=='free'||u>64||gd<34;const gx=this.fx(s.team,s.kind==='corner'?L-9:s.big?L:u+20),dx=gx-s.x,dy=W/2-s.y,d=hyp(dx,dy)||1,k=s.kind==='pen'?3.6:s.kind==='corner'?3:s.big?3.5:1.9;s.dv=[dx/d,dy/d];s.run=[clamp(s.x-dx/d*k-dy/d*.5,-2,L+2),clamp(s.y-dy/d*k+dx/d*.5,-2,W+2)];return s.dv}
 // קרן, כדור חופשי ופנדל: מניח את הכדור, הולך אחורה, מרים ראש ומחכה, ורק אז רץ ובועט. מחזיר true כשהרגל בכדור
 rite(s,ch){const p=s.taker;if(s.rw!==p){s.rw=p;s.rs=0}const d=hyp(p.x-s.x,p.y-s.y);s.rt=(s.rt||0)-DT;
  if(ch&&s.rs===4){s.rs=2;s.rt=4}
  if(!s.rs){if(d<1.1&&s.t<2.6){s.rs=1;s.rt=s.big?1:.7;this.anim(p,ANIM.place)}}
  else if(s.rs===1){if(s.rt<=0){s.rs=2;s.rt=4}}
  else if(s.rs===2){if(hyp(p.x-s.run[0],p.y-s.run[1])<.45||s.rt<=0){s.rs=3;s.rt=s.kind==='pen'?1.8+this.r()*1.2:s.big?1.3+this.r()*1.1:.4+this.r()*.5}}
  else if(s.rs===3){if(s.rt<=0&&s.t<=0&&!ch&&this.ready(s)){s.rs=4;s.rt=2.5}}
  else if(d<.85||s.rt<=0)return true;
  return s.t<-22}
 move(p,tx,ty,f=1){const dx=tx-p.x,dy=ty-p.y,d=hyp(dx,dy),m=p.max*f;let sx=0,sy=0;if(d>.15){const s=Math.min(m,d*2.2);sx=dx/d*s;sy=dy/d*s}
  if(p.stun>0){p.stun-=DT;sx*=.15;sy*=.15}
  const ac=.24;p.vx+=(sx-p.vx)*ac;p.vy+=(sy-p.vy)*ac;p.x+=p.vx*DT;p.y+=p.vy*DT;p.x=clamp(p.x,-2,L+2);p.y=clamp(p.y,-2,W+2);
  const v=hyp(p.vx,p.vy);p.en=Math.max(25,p.en-(v*v*.000165+.0014)*(1.5-p.d.a[KI.sta]/170)*[.9,1,1.28][this.T[p.team].tac.press])}
 kick(p,tx,ty,o={}){ // מסירה/הרחקה אל נקודה
  const b=this.ball,d=hyp(tx-b.x,ty-b.y)||.1,ux=(tx-b.x)/d,uy=(ty-b.y)/d;this.own=null;this.osR=null;this.last=p;this.kickT=this.t;for(const q of this.P)q.fail=-1;p.fail=this.t+.7;
  b.cx=b.cy=0;if(o.loft){const T=.75+d/24,v=d/T;b.vx=ux*v;b.vy=uy*v;b.vz=G*T/2;b.z=.3;
   // סיבוב: כדור ארוך מתעקל באוויר ונוחת באותה נקודה
   if(d>16){const c=(this.r()<.5?-1:1)*(1+this.r()*1.8);b.cx=-uy*c;b.cy=ux*c;b.vx-=b.cx*T/2;b.vy-=b.cy*T/2}}
  else{const v=Math.min(27,Math.sqrt(72*(o.soft?.5:1)+2*FR*d));b.vx=ux*v;b.vy=uy*v;b.vz=0;b.z=.11}
  this.anim(p,o.anim||(o.loft&&d>16?ANIM.long:ANIM.kick))}
 pass(p,q,kind){const loft=kind==='loft'||kind==='cross',t=this.T[p.team];const d=hyp(q.x-p.x,q.y-p.y),T=loft?.75+d/24:d/13.5;
  let lead=kind==='through'?1:.75,tx=q.x+q.vx*T*lead,ty=q.y+q.vy*T*lead;
  if(kind==='through'){tx=q.x+this.dir(p.team)*(5+q.max*.75);ty=q.y+(W/2-q.y)*.1+q.vy*.3}
  if(kind==='cross'){tx=this.fx(p.team,clamp(this.ux(p.team,q.x)+2,88,L-5));ty=q.y+q.vy*.4}
  const sk=kind==='cross'?p.e.crs:p.e.pas*.75+p.e.vis*.25,pr=this.pressure(p);let er=(loft?1:clamp(d/22,.35,1.2))*(1.16-Math.min(99,sk)/100)*(.028+(pr<2?.03:0)+(loft?.02:0))*(kind==='through'?1.3:1);
  const a=Math.atan2(ty-p.y,tx-p.x)+this.g(er),dd=hyp(tx-p.x,ty-p.y)*(1+this.g(er*1.6));tx=clamp(p.x+Math.cos(a)*dd,-3,L+3);ty=clamp(p.y+Math.sin(a)*dd,-3,W+3);
  p.st.pa++;t.st.pa++;t.st.pos++;t.st.ln+=d;t.st.lnN++;if(kind==='cross')t.st.cr++;else if(kind==='through')t.st.th++;else if(kind==='loft')t.st.lb++;this.passInfo={p,q,kind,t:this.t,pass:true};
  // נבדל נבדק ברגע המסירה
  const u=this.ux(p.team,q.x);this.osFlag=(!this.noOff&&u>this.offLine(p.team)+.35&&u>L/2)?q:null;this.noOff=false;
  this.kick(p,tx,ty,{loft});this.tgt={p:q,x:tx,y:ty}}
 // השפעת הסגנון על איכות המצבים: של התוקף ושל המגן
 sty(tm){const a=this.T[tm].tac,d=this.T[1-tm].tac;let f=1;if(a.direct===2)f*=1.17+(d.line===2||d.ment>=3?.16:0);if(a.direct===0&&a.tempo===0)f*=.86;if(a.direct===2&&a.line===0&&this.T[tm].q<this.T[1-tm].q-1)f*=1.15;if(a.width===2)f*=1.1;f*=[.76,1,1.2][d.line];f*=[.86,.97,1,1.09,1.25][d.ment];return f}
 // צפיפות: כמה מגנים עומדים בין הבועט לשער
 crowd(p){const u=this.ux(p.team,p.x);let n=0;for(const q of this.T[1-p.team].p){if(q.off||q.slot.role==='GK')continue;const w=this.ux(p.team,q.x);if(w>u-1&&hyp(q.x-p.x,q.y-p.y)<14)n++}return clamp(1.38-.1*n,.62,1.38)}
 shoot(p,head,pen){const b=this.ball,tm=p.team,op=1-tm,t=this.T[tm],gk=this.act(op).find(q=>q.slot.role==='GK');let x=pen?.78:this.xg(tm,p.x,p.y,head)*TUNE.xg;const pr=this.pressure(p);if(!pen)x*=(pr<1.5?.72:pr<2.5?.88:1.08)*this.sty(tm)*this.crowd(p);
  const far=L-this.ux(tm,p.x)>19,sk=head?p.e.hea:far?p.e.lng*.8+p.e.fin*.2:p.e.fin*.8+p.e.cmp*.2,gq=gk?gk.e.ref*.45+gk.e.gkp*.35+gk.e.han*.2:10;
  const base=clamp(x,.005,.93);let pg=base*Math.exp(((sk-80)*TUNE.sk)-((gq-79)*.02));pg=clamp(pg,.003,.95);
  let bl=0;if(!pen&&!head)for(const q of this.T[op].p){if(q.off||q===gk)continue;const gx=this.fx(tm,L),d=hyp(gx-p.x,W/2-p.y),pj=((q.x-p.x)*(gx-p.x)+(q.y-p.y)*(W/2-p.y))/d;if(pj<.5||pj>9)continue;const la=Math.abs((q.x-p.x)*(W/2-p.y)-(q.y-p.y)*(gx-p.x))/d;if(la<1.3)bl=Math.max(bl,.5)}
  p.st.sh++;t.st.sh++;if(this.turn&&this.turn.team===tm&&this.t-this.turn.t<8&&this.turn.u<62)t.st.cs++;p.st.xg+=base;t.st.xg+=base;if(this.passInfo&&this.passInfo.q===p&&this.t-this.passInfo.t<6)this.passInfo.p.st.kp++;
  const k=this.r();let out;if(k<pg)out='goal';else{const k2=this.r();if(k2<bl)out='block';else{const on=pen?.75:clamp(.36+(sk-75)*.006,.2,.55);out=this.r()<on?'save':this.r()<.05?'post':'wide'}}
  if(out==='goal'||out==='save'){p.st.sot++;t.st.sot++}
  const gx=this.fx(tm,L);let side=this.r()<.5?-1:1,ty,tz;
  // המקום שבו הכדור חוצה את קו השוער: לפיו נקבע אם זו עצירה עם הגוף, זינוק, או פינה שאי אפשר להגיע אליה
  const dx=Math.abs(gx-b.x)||.1,gu=gk?clamp(Math.abs(gx-gk.x),.3,7):1,kf=clamp(1-gu/dx,.2,.97),gky=gk?gk.y:W/2,at=y=>b.y+(y-b.y)*kf-gky,fk=!pen&&!head&&dx>14&&this.fkT===this.t;
  if(out==='goal'){let bs=-1;for(let i=0;i<7;i++){const y=W/2+(this.r()<.5?-1:1)*(.4+this.r()*2.95),q=Math.min(3,Math.abs(at(y)))+this.r()*1.1;if(q>bs){bs=q;ty=y}}tz=this.r()<.5?.15+this.r()*.45:.7+this.r()*1.5}
  else if(out==='save'){const mx=clamp(.6+(dx*kf/25-.22)*4,.5,2.7),lat=this.r()<.4?this.g(.28):(this.r()<.5?-1:1)*(.55+this.r()*Math.max(.1,mx-.55));ty=clamp(b.y+(gky+lat-b.y)/kf,W/2-3.4,W/2+3.4);tz=this.r()<.5?.15+this.r()*.6:.7+this.r()*1.45}
  else if(out==='post'){ty=W/2+side*3.66;tz=.4+this.r()*1.6}else{const o=this.r()<.4;ty=W/2+side*(o?this.r()*3.4:4.2+Math.abs(this.g(2.2)));tz=o?2.75+Math.abs(this.g(1.3)):.3+this.r()*2.4}
  if(!pen){const ol=this.offLine(tm);this.osR=t.p.filter(q=>q!==p&&!q.off&&this.ux(tm,q.x)>ol+.35)}else this.osR=null;const d=hyp(gx-b.x,ty-b.y),v=head?11.5+p.e.hea*.045:pen?24+this.r()*4:fk?21+this.r()*3:d<11?18+this.r()*5:clamp(21+p.e.lng*.09+this.g(1.5),19,32),T=Math.max(.12,d/v);side=ty<W/2?-1:1;if(fk&&tz<.8)tz+=.8;
  this.own=null;this.last=p;this.kickT=this.t;b.vx=(gx-b.x)/T;b.vy=(ty-b.y)/T;b.vz=(tz-b.z+.5*G*T*T)/T;
  this.shot={p,out,T,t:0,gx,ty,tz,gk,side,head,pen,xg:base,sx:b.x,sy:b.y,sz:b.z,blockAt:out==='block'?T*clamp(3/d,.1,.6):null,dove:false};this.tgt=null;this.anim(p,head?ANIM.head:ANIM.shot);{const S=this.shot,c=head?0:(this.r()<.5?-1:1)*(fk?2.2+this.r()*2:.6+this.r()*2.6)*Math.min(1,d/18),tk=T*kf;S.cv=c;S.kt=tk;S.end=out==='save'?tk:T;S.ky=b.y+b.vy*tk+c*tk*(T-tk);S.kz=Math.max(.11,b.z+b.vz*tk-.5*G*tk*tk);S.gy=gky}
  const big=base>.3;if(out!=='goal'&&!pen)this.pendingShot={big}}
 resolveShot(){const s=this.shot,p=s.p,tm=p.team,op=1-tm,b=this.ball,gk=s.gk,b0=[b.vx,b.vy];this.shot=null;
  if(s.out==='goal'){this.goal(p,s);return}
  if(s.out==='save'){if(gk){gk.st.sv++}this.ev('save',op,gk,{by:p.d.name,xg:+s.xg.toFixed(2),pen:s.pen});const k=this.r(),h=gk?gk.e.han/100:.3,lat=gk?Math.abs(s.ky-gk.y):0,easy=lat<.6;
   if(gk&&k<(easy?.62+h*.3:.04+h*.24)){this.own=gk;this.last=gk;this.won(gk);this.passInfo=null;this.passChain=null;gk.dec=(easy?2:3)+this.r();b.vx=b.vy=b.vz=0;gk.hold=true}
   else if(k<(easy?.93:.9)&&gk)this.tip(gk,tm,s);
   else{const d=-this.dir(tm);b.vx=d*(3+this.r()*4);b.vy=(b.y<W/2?-1:1)*(1+this.r()*4);b.vz=1.5;this.last=gk||p;this.passInfo=null;this.kickT=this.t;p.fail=Math.max(p.fail,this.t+.35)}return}
  if(s.out==='post'){this.ev('post',tm,p);const d=-this.dir(tm);b.x=s.gx+d*.4;b.vx=d*(6+this.r()*6);b.vy=this.g(5);b.vz=1;this.last=p;this.passInfo=null;this.kickT=this.t;return}
  if(s.xg>.12||this.r()<.4)this.ev('miss',tm,p,{xg:+s.xg.toFixed(2),pen:s.pen});this.setup('goalkick',op,this.fx(op,5.5),W/2+(this.r()<.5?-6:6),2.6);this.sp.roll=[clamp(b0[0],-7,7),clamp(b0[1],-4,4)]}
 // השוער הודף מעבר לקורה או מעל המשקוף. הכדור ממשיך מהידיים שלו, ורק כשהוא עובר את הקו נשרקת קרן
 tip(gk,atk,s){const b=this.ball,gx=this.fx(atk,L),dx=gx-b.x,sd=b.y<W/2?-1:1,over=s.kz>1.6||Math.abs(b.y-W/2)<1.2,t=over?.38:.42;this.own=null;this.shot=null;this.tgt=null;this.passInfo=null;this.osFlag=this.osR=null;this.last=gk;this.kickT=this.t;this.noG=this.t+3;b.vx=(dx+Math.sign(dx||this.dir(atk))*.3)/t;b.cx=b.cy=0;if(over){b.vy=sd*(1+this.r()*2);b.vz=(3-b.z)/t+.5*G*t}else{b.vy=(W/2+sd*(4.6+this.r()*1.6)-b.y)/t;b.vz=1.2+this.r()}this.fly=this.t+t+1}
 // הכדור נהדף מעבר לקו השער, מחוץ למסגרת. הקרן נשרקת רק כשהוא באמת עובר את הקו
 behind(p,atk,sp=17){const b=this.ball,gx=this.fx(atk,L+1.5),sd=b.y<W/2?-1:1,ty=Math.abs(b.y-W/2)<7?W/2+sd*(8+this.r()*7):b.y+sd*this.r()*3,dx=gx-b.x,T=clamp(hyp(dx,ty-b.y)/sp,.25,1.5);this.own=null;this.shot=null;this.tgt=null;this.passInfo=null;this.osFlag=this.osR=null;this.last=p;this.kickT=this.t;b.vx=dx/T;b.vy=(clamp(ty,2,W-2)-b.y)/T;b.vz=G*T/2+1;b.z=Math.max(b.z,.4);this.fly=this.t+T+.3}
 corner(team){this.T[team].st.co++;this.setup('corner',team,this.fx(team,L-.4),this.ball.y<W/2?.4:W-.4,4);if(this.r()<.6)this.ev('corner',team,this.sp.taker)}
 goal(p,s,og){const nb=this.ball,nv=[nb.vx,nb.vy,nb.vz-(s?.T?G*s.T:0),nb.x,nb.y,nb.z],tm=og?1-p.team:p.team;this.score[tm]++;let as=null;if(!og){p.st.g++;const i=this.passInfo;if(!s?.pen&&i&&i.p.team===tm&&i.p!==p&&this.passChain===p&&this.t-i.t<9){as=i.p;as.st.as++}}else p.st.og++;
  this.ev('goal',tm,p,{as:as?.d.name,asId:as?.d.id,og:!!og,pen:!!s?.pen,head:!!s?.head,dist:s?Math.round(hyp(s.gx-s.sx,W/2-s.sy)):0});this.stop[this.half-1]+=30;
  this.T[tm].mom=Math.min(2,this.T[tm].mom+1);this.T[1-tm].mom=Math.max(-2,this.T[1-tm].mom-1);
  const by=og?this.act(tm).filter(q=>q.slot.role!=='GK')[0]:p;this.setup('celebrate',tm,L/2,W/2,6);this.sp.by=by;this.sp.cy=p.y<W/2?6:W-6;this.anim(by,ANIM.cheer);this.sp.net=nv}
 // האם העבירה מנעה מצב הבקעה ברור
 lastMan(d,v){const u=this.ux(v.team,v.x);if(u<62||Math.abs(this.uy(v.team,v.y)-W/2)>14)return false;let n=0;for(const q of this.T[d.team].p)if(!q.off&&q!==d&&q.slot.role!=='GK'&&this.ux(v.team,q.x)>u-1.5&&Math.abs(q.y-v.y)<24)n++;return n===0}
 card(d,red,yel){const op=d.team,T=this.T[op];if(d.off)return;if(red||yel&&d.yel){d.off=true;d.offT=this.t+3.6;d.st.rd=1;d.ox=1;T.st.rd++;this.ev('red',op,d,{second:!red});this.stop[this.half-1]+=40;this.lin=true;if(d.slot.role==='GK')this.emergencyGK(op);if(this.act(op).length<7){this.score[1-op]=Math.max(3,this.score[1-op]);this.score[op]=0;this.ev('forfeit',op,null);this.finish()}}
  else if(yel){d.yel=1;d.st.y=1;T.st.y++;this.ev('yellow',op,d);this.stop[this.half-1]+=12}}
 foul(d,v){const tm=v.team,op=d.team,T=this.T,b=this.ball;d.st.fo++;T[op].st.fo++;const u=this.ux(tm,v.x),vv=Math.abs(this.uy(tm,v.y)-W/2),box=u>L-16.5&&vv<20.2;this.anim(v,ANIM.fall);v.stun=1.2;
  const dog=this.lastMan(d,v),red=this.r()<.0015||dog&&!box&&this.r()<.35;let y=TUNE.yellow*(u>70&&!box?1.5:1)*(1.3-d.e.cmp/300);if(d.yel)y*=.3;const yel=dog||this.r()<y;
  // יתרון: אם חבר לקבוצה מקבל את הכדור במצב טוב, המשחק נמשך והכרטיס מגיע בעצירה הבאה
  if(!box&&!red&&u>45&&this.r()<.45){let m=null,bd=9;for(const q of T[tm].p){if(q.off||q===v||q.slot.role==='GK'||this.ux(tm,q.x)<u-4)continue;const e=hyp(q.x-v.x,q.y-v.y);if(e<bd&&this.pressure(q)>2.2){bd=e;m=q}}
   if(m){this.ev('advantage',tm,m,{on:v.d.name});if(yel)(this.owed??=[]).push(d);if(hyp(m.x-b.x,m.y-b.y)<2.5)this.control(m);else{this.passInfo=null;this.osFlag=null;this.kick(v,m.x,m.y,{soft:1});this.anims.pop();this.tgt={p:m,x:m.x,y:m.y}}return}}
  this.stop[this.half-1]+=12;this.ev('foul',op,d,{on:v.d.name});
  if(box){this.ev('penalty',tm,v,{by:d.d.name});if(this.r()<.12){this.stop[this.half-1]+=70;this.ev('var',tm,v,{ok:false});return this.dropGK(op)}if(this.r()<.35){this.stop[this.half-1]+=60;this.ev('var',tm,v,{ok:true})}}
  this.card(d,red,yel);if(this.done)return;if(this.r()<.016)this.injure(v);
  if(box)this.setup('pen',tm,this.fx(tm,L-11),W/2,4.5);else this.setup('free',tm,v.x,v.y,(u>65?3.6:1.8)+(red||yel?3:0))}
 dropGK(t){const g=this.act(t).find(p=>p.slot.role==='GK');if(!g)return this.setup('goalkick',t,this.fx(t,5.5),W/2+6,2.4);this.shot=null;this.sp=null;this.own=g;this.won(g);g.hold=true;g.dec=2;this.last=g;this.passInfo=null;this.osFlag=null;const b=this.ball;b.vx=b.vy=b.vz=0;b.x=g.x;b.y=g.y}
 // פציעה עוצרת את המשחק: שני אנשי צוות רפואי רצים לשחקן ומטפלים בו. החידוש, וגם החילוף שלו, מחכים שיסיימו
 injure(p){const w=[3,3,5,7,10,14,18,25,35,50,80,140][Math.floor(this.r()*12)];p.inj=w;const run=hyp(p.x-(p.team?65.5:39.5),p.y+5)/6.2+.6,tm=5.5+Math.min(3,w*.12);this.med={p,end:this.t+run+tm};this.ev('injury',p.team,p,{days:w,idx:this.P.indexOf(p),run:+run.toFixed(1),tm:+tm.toFixed(1)});p.en=Math.min(p.en,45);this.T[p.team].needSub=p;if(!this.T[p.team].human)this.aiSub(p.team,p,1)}
 emergencyGK(t){const T=this.T[t],g=T.bench.find(d=>d.pos[0]==='GK'),v=this.act(t).filter(p=>p.slot.role!=='GK').sort((a,b)=>b.slot.x-a.slot.x)[0];if(!v)return;const gs=T.p.find(p=>p.slot.role==='GK').slot;v.slot=gs;if(g)this.ask(t,v.d.id,g.id)}
 lim(){return this.half>2||this.phase==='half'&&this.half===2?6:5}
 wlim(){return this.lim()-2}
 dead(){return this.phase==='half'||!!this.sp&&this.sp.kind!=='celebrate'}
 // בקשת חילוף: המחליף מחכה על הקו עד שהכדור יוצא מהמשחק. במחצית מחליפים מיד
 ask(t,o,i){const T=this.T[t];if(T.pend.some(x=>x[1]===i||x[0]===o)&&!T.p.some(p=>p.leave&&p.d.id===o))T.pend=T.pend.filter(x=>x[0]!==o&&x[1]!==i);if(T.p.some(p=>p.leave&&p.d.id===o))return'השחקן כבר יוצא מהמגרש';if(T.pend.some(x=>x[1]===i&&T.p.some(p=>p.leave&&p.d.id===x[0])))return'המחליף הזה כבר נכנס במקום שחקן אחר';if(T.subs+T.pend.length>=this.lim())return`מותר ${this.lim()} חילופים במשחק, וניצלת את כולם`;if(this.phase!=='half'&&T.win>=this.wlim()&&!(this.sp&&T.winId===this.spN))return`מותר להחליף ב־${this.wlim()} עצירות לכל היותר. במחצית אפשר להחליף בלי הגבלה`;
  if(!T.p.some(p=>p.d.id===o&&!p.off)||!T.bench.some(b=>b.id===i))return'חילוף לא אפשרי';if(this.phase==='half')return this.sub(t,o,i);T.pend.push([o,i]);this.lin=true;return{wait:true,x:this.dead()?'הכדור מחוץ למשחק. החילוף מתבצע עכשיו':'המחליף מחכה על הקו. הוא ייכנס רק כשהכדור יצא מהמשחק'}}
 flushSubs(){for(let t=0;t<2;t++){const T=this.T[t];for(const[o,i]of T.pend.splice(0))this.sub(t,o,i)}}
 // בזמן עצירה: היוצא הולך לנקודה הקרובה ביותר על הקו, ורק אחרי שיצא המחליף נכנס בקו האמצע. המשחק לא מתחדש לפני כן
 changing(){const s=this.sp;if(s.kind==='celebrate')return false;let busy=false;for(let t=0;t<2;t++){const T=this.T[t];
   for(const x of[...T.pend]){const p=T.p.find(p=>p.d.id===x[0]&&!p.off);if(!p||!T.bench.some(b=>b.id===x[1])||T.subs>=this.lim()||T.winId!==this.spN&&T.win>=this.wlim()){T.pend=T.pend.filter(y=>y!==x);if(p)p.leave=null;this.lin=true;continue}
    busy=true;if(this.med?.p===p)continue;if(!p.leave){if(T.winId!==this.spN){T.winId=this.spN;T.win++}const c=[[p.y,p.x,-1.6],[W-p.y,p.x,W+1.6],[p.x,-1.6,p.y],[L-p.x,L+1.6,p.y]].sort((a,b)=>a[0]-b[0])[0];p.leave=[c[1],c[2],this.t];const d=T.bench.find(b=>b.id===x[1]);this.ev('board',t,p,{in:d.name,num:p.d.num,inNum:d.num,idx:this.P.indexOf(p)});
     if(s.taker===p&&p.slot.role!=='GK'){const q=this.act(t).filter(q=>q!==p&&!q.leave&&q.slot.role!=='GK').sort((a,b)=>hyp(a.x-s.x,a.y-s.y)-hyp(b.x-s.x,b.y-s.y))[0];if(q)s.taker=q}}
    if(p.x<-.8||p.x>L+.8||p.y<-.8||p.y>W+.8||this.t-p.leave[2]>14){T.pend=T.pend.filter(y=>y!==x);this.sub(t,x[0],x[1])}}
   for(const p of T.p)if(p.enter){if(p.y>2.5||this.t-p.enter>4)p.enter=0;else busy=true}}
  const M=this.med;if(M){if(this.t>=M.end||M.p.off||!this.P.includes(M.p))this.med=null;else{busy=true;if(s.taker===M.p){const q=this.act(M.p.team).filter(q=>q!==M.p&&!q.leave&&q.slot.role!=='GK').sort((a,b)=>hyp(a.x-s.x,a.y-s.y)-hyp(b.x-s.x,b.y-s.y))[0];if(q)s.taker=q}}}
  if(busy){const c=DT*CLOCK*.5;this.clock-=c;this.stop[Math.min(3,this.half-1)]+=c}return busy}
 sub(t,outId,inId){const T=this.T[t];if(T.subs>=this.lim())return'ניצלת את כל החילופים';const k=T.p.findIndex(p=>p.d.id===outId&&!p.off),d=T.bench.find(b=>b.id===inId);if(k<0||!d)return'חילוף לא אפשרי';this.lin=true;
  const o=T.p[k],n=this.mkP(d,t,o.i,o.slot),live=this.phase!=='half';n.x=L/2+(t?1.2:-1.2);n.y=live?-1:4;n.enter=live?this.t:0;n.on=this.clockTotal();T.out=T.out||[];o.outAt=n.on;T.out.push(o);T.bench=T.bench.filter(b=>b!==d);T.p[k]=n;T.subs++;this.P[this.P.indexOf(o)]=n;if(this.own===o){this.own=null}if(this.sp?.taker===o)this.sp.taker=n;if(this.tgt?.p===o)this.tgt=null;if(T.needSub===o)T.needSub=null;this.eff(n);
  this.ev('sub',t,n,{out:o.d.name,outId:o.d.id,idx:this.P.indexOf(n)});return null}
 clockTotal(){return[0,45,90,105][this.half-1]+Math.min(this.clock/60,this.half<=2?45:15)}
 aiSub(t,p,hurt){const T=this.T[t],role=p.slot.role;const c=T.bench.filter(d=>!T.pend.some(x=>x[1]===d.id)&&(d.pos[0]==='GK')===(role==='GK')).map(d=>[rate(d.a,role)*compat(d.pos,role),d]).sort((a,b)=>b[0]-a[0])[0];if(c)return this.ask(t,p.d.id,c[1].id)}
 aiThink(t){const T=this.T[t],m=this.clockTotal(),df=this.score[t]-this.score[1-t];
  if(m>=57&&T.subs<5&&this.r()<.35){const c=this.act(t).filter(p=>p.slot.role!=='GK'&&p.on===0).map(p=>[p.en+(p.yel?-8:0)+p.d.ovr*.35+this.r()*10,p]).sort((a,b)=>a[0]-b[0])[0];if(c&&c[1].en<82&&T.pend.length<2&&(T.win<this.wlim()||this.dead()))this.aiSub(t,c[1])}
  const want=df<0?(m>80?'all':m>62&&df<-1||m>70?'press':null):df===1&&m>82?'wall':null;if(want&&T.aiSt!==want){T.aiSt=want;for(const k of TKEYS)T.tac[k]=STYLES[want].t[k];this.ev('aitac',t,null,{k:want})}else if(!want&&T.aiSt&&df===0){T.aiSt=null;for(const k of TKEYS)T.tac[k]=T.base[k];this.ev('aitac',t,null,{k:styleOf(T.tac)})}}
 command(t,c){const T=this.T[t];
  if(c.type==='sub')return this.ask(t,c.out,c.in);if(c.type==='unsub'){T.pend=T.pend.filter(x=>c.out&&x[0]!==c.out||T.p.some(p=>p.leave&&p.d.id===x[0]));return null}
  // כמה חילופים בפקודה אחת: כולם יוצאים באותה עצירה
  if(c.type==='subs'){let n=0,er=null,w=false;const l=Array.isArray(c.l)?c.l.slice(0,6):[];if(new Set(l.map(x=>x?.[0])).size!==l.length||new Set(l.map(x=>x?.[1])).size!==l.length)return'אותו שחקן מופיע פעמיים';for(const x of l){const r=this.ask(t,+x?.[0],+x?.[1]);if(typeof r==='string')er=r;else{n++;if(r?.wait)w=true}}return n?{n,er,wait:w,dead:this.dead()}:er||'לא נבחרו חילופים'}
  if(c.type==='tac'){for(const k of['ment','press','line','tempo','width','direct'])if(Number.isInteger(c.tac[k]))T.tac[k]=clamp(c.tac[k],0,k==='ment'?4:2);if(c.tac.slots?.length===11){T.tac.slots=c.tac.slots;T.p.forEach((p,i)=>{p.slot=c.tac.slots[i]})}T.tac.form=c.tac.form||T.tac.form;this.ev('tactic',t,null);return null}
  if(c.type==='swap'){const a=T.p.findIndex(p=>p.d.id===c.a),b=T.p.findIndex(p=>p.d.id===c.b);if(a<0||b<0)return'לא אפשרי';const s=T.p[a].slot;T.p[a].slot=T.p[b].slot;T.p[b].slot=s;return null}
  if(c.type==='shout'){if(T.shout&&T.shout.cd>this.t)return'השחקנים עדיין מעכלים את ההוראה הקודמת';const df=this.score[t]-this.score[1-t];let f=1;
   if(c.id==='push')f=df<=0?1.022:1.005;else if(c.id==='calm')f=df>0?1.02:1.006;else if(c.id==='praise')f=df>=0?1.018:.995;else if(c.id==='angry')f=df<0?(this.r()<.65?1.03:.98):.985;else if(c.id==='focus')f=1.012;else return'?';
   T.shout={f,t:this.t+45,cd:this.t+40};this.ev('shout',t,null,{id:c.id});return null}
  if(c.type==='talk')return this.phase!=='half'?'אפשר לדבר עם השחקנים רק בהפסקה':this.talk(t,c);
  return'פקודה לא מוכרת'}
 // החבר הפנוי ביותר: רחוק מיריבים, ובלי יריב על קו המסירה
 open(p,mo,ml,d0,d1){const opp=this.act(1-p.team);let best=null,bs=-1e9;for(const q of this.T[p.team].p){if(q===p||q.off||q.slot.role==='GK')continue;const d=hyp(q.x-p.x,q.y-p.y);if(d<d0||d>d1)continue;let op=99,la=99;for(const o of opp){op=Math.min(op,hyp(o.x-q.x,o.y-q.y));const pj=((o.x-p.x)*(q.x-p.x)+(o.y-p.y)*(q.y-p.y))/d;if(pj>0&&pj<d+2)la=Math.min(la,Math.abs((o.x-p.x)*(q.y-p.y)-(o.y-p.y)*(q.x-p.x))/d)}if(op<mo||la<ml)continue;const s=Math.min(op,14)+Math.min(la,8)*.6-d*.08+this.r()*4;if(s>bs){bs=s;best=q}}return best}
 // השוער משחרר את הכדור ישר מהידיים: גלגול או זריקה לחבר פנוי, ואם אין כזה בעיטה ארוכה. הוא לא מניח אותו לידי יריב
 release(p){const h=p.hold,tm=p.team,dr=this.T[tm].tac.direct;p.hold=false;for(const q of this.act(1-tm))if(hyp(q.x-p.x,q.y-p.y)<8)q.fail=this.t+.6;const F=this.act(1-tm).filter(q=>q.fail===this.t+.6);
  const q=this.r()<[.92,.72,.4][dr]?this.open(p,h?6:5,h?3.2:2.8,7,34):null;
  if(q){const d=hyp(q.x-p.x,q.y-p.y);this.pass(p,q,d>24?'loft':'short');if(h){this.ball.z=d>24?1.8:.7;this.anims.pop();this.anim(p,ANIM.roll)}}
  else{const f=this.act(tm).filter(q=>q.slot.x>.55),t=f[Math.floor(this.r()*f.length)];if(t){const u=clamp(this.ux(tm,t.x),50,72);this.passInfo={p,q:null,kind:'clear',t:this.t};this.osFlag=null;this.kick(p,this.fx(tm,u),t.y+this.g(4),{loft:true});this.tgt={p:t,x:this.fx(tm,u),y:t.y};if(h)this.ball.z=1}}
  for(const q of F)q.fail=this.t+.6}
 // תרגיל: צעד מעל הכדור, סיבוב או חיתוך. המגן נמשך לצד אחד, והשחקן יוצא מהצד השני
 trick(p){const T=p.tr,q=T.q,d=this.dir(p.team);T.t+=DT;p.dec=Math.max(p.dec,.3);
  if(T.t<.7){this.move(p,p.x+d*3,p.y-T.sd*.5,.34);return}
  if(!T.go){T.go=1;if(!T.win){p.tr=null;p.stun=.7;q.st.tk++;this.passChain=null;this.passInfo=null;this.control(q);return}q.stun=1.15;p.st.dr++;this.ev('trick',p.team,p,{on:q.d.name,k:T.k})}
  if(T.t>1.75){p.tr=null;p.dec=.15;return}
  this.move(p,p.x+d*5,clamp(p.y+T.sd*(T.t<1.15?5:1.5),2,W-2),1)}
 // --- החלטות של בעל הכדור
 decide(p){const tm=p.team,t=this.T[tm],b=this.ball,tac=t.tac,u=this.ux(tm,p.x),v=this.uy(tm,p.y)-W/2,pr=this.pressure(p),e=p.e,r=this.r;
  const gk=p.slot.role==='GK',gd=hyp(L-u,v);
  if(!gk){const x=this.xg(tm,p.x,p.y);let ps=0;if(gd<13)ps=.55+x*2;else if(gd<19)ps=.24+x*2;else if(gd<27)ps=.045+(e.lng-60)*.0025;ps*=({ST:.54,AM:.85,LW:1.6,RW:1.6,CM:1.9,DM:1.5}[p.slot.role]||1.4)*(pr<1.3?.75:1)*TUNE.shoot*(1+(tac.tempo-1)*.12)*(t.ins.shoot?1.35:1)*(tac.direct===0&&tac.tempo===0&&gd>17?.6:1);if(r()<ps)return this.shoot(p)}
  // כנף: הגבהה
  if(u>79&&Math.abs(v)>13&&r()<[.42,.7,.92][tac.width]){const box=this.act(tm).filter(q=>q!==p&&this.ux(tm,q.x)>L-19&&Math.abs(q.y-W/2)<13);if(box.length){const q=box[Math.floor(r()*box.length)];return this.pass(p,q,'cross')}}
  const opp=this.act(1-tm),ol=this.offLine(tm),ct=this.ctr(tm),gap=L-ol;let best=null,bs=-1e9;const noise=(1.25-e.vis/100)*9;
  for(const q of t.p){if(q===p||q.off)continue;const d=hyp(q.x-p.x,q.y-p.y);if(d<4||d>48)continue;const qu=this.ux(tm,q.x);let op=99,lane=99;
   for(const o of opp){const dd=hyp(o.x-q.x,o.y-q.y);if(dd<op)op=dd;const pj=((o.x-p.x)*(q.x-p.x)+(o.y-p.y)*(q.y-p.y))/d;if(pj>1&&pj<d-1){const la=Math.abs((o.x-p.x)*(q.y-p.y)-(o.y-p.y)*(q.x-p.x))/d;const m=la+pj*.03;if(m<lane)lane=m}}
   const prog=qu-u;let s=prog*((u<62?.62:.45)+tac.ment*.05+(tac.direct-1)*.2+(ct?.22:0)-(tac.direct===0?.17:0))+Math.min(op,10)*1.5-d*[.5,.29,.14][tac.direct]+(tac.width===1?0:Math.abs(q.y-W/2)>21?(tac.width===2?6.5:-3.5):0)+(q.slot.role==='GK'?-14:0)+(qu>78?7:0);let kind='short';
   if(lane<1.9){if(d>20||tac.direct===2&&d>15){kind='loft';s-=13-(tac.direct*3)}else s-=(1.9-lane)*(tac.direct===0?20:14)}else if(lane<3&&tac.direct===0)s-=(3-lane)*4;if(kind==='short'&&d>30){kind='loft';s-=7}
   if(q.run>0&&qu>ol-7&&qu<ol+.3&&qu>u-4&&q.slot.role!=='GK'){kind='through';s+=5+e.vis*.07+clamp((gap-20)*.3,0,9)+(ct?5:0);if(op<2.2)s-=4}
   if(qu>ol+.3+r()*(this.T[1-tm].tac.line===2?5.6:3.8)*(1.35-e.vis/150))s-=22;
   s+=this.g(noise);if(s>bs){bs=s;best=[q,kind]}}
  // כדרור קדימה
  let ahead=99;for(const o of opp){const ou=this.ux(tm,o.x);if(ou>u-1&&ou<u+14){const d=hyp(o.x-p.x,o.y-p.y);if(d<ahead)ahead=d}}
  let ds=(gk?-30:0)+Math.min(ahead,12)*1.15+(e.dri-70)*.16+(['LW','RW','AM'].includes(p.slot.role)?2.5:0)+this.g(4)-(p.slot.x<.35?5:0)-(tac.tempo-1)*1.5+(ct?3:0)-(tac.direct===0?1.5:0);
  if(!gk&&u<34&&tac.ment<=1&&tac.direct>=1&&pr<7&&r()<(tac.ment?.18:.42)||gk&&(!best||bs<2)||(!gk&&u<22&&pr<3&&bs<3)){const tx=this.fx(tm,clamp(u+45,0,L-10)),ty=this.fy(tm,14+r()*40);this.passInfo={p,q:null,kind:'clear',t:this.t};this.tgt=null;this.osFlag=null;return this.kick(p,tx,ty,{loft:true})}
  if(best&&bs>ds)return this.pass(p,best[0],best[1]);
  p.drib={a:clamp((v>0?-1:1)*(u>75?.5:.12)+this.g(.35),-1.1,1.1),t:this.t+.8};p.dec=.55+r()*.6}
 control(p){const b=this.ball,pi=this.passInfo,same=this.last&&this.last.team===p.team;
  if(this.osFlag&&this.osFlag===p||this.osR?.includes(p)){this.osR=null;this.osFlag=null;this.T[p.team].st.os++;this.ev('offside',p.team,p);this.setup('free',1-p.team,p.x,p.y,1.6);this.sp.ind=true;return}
  this.osFlag=this.osR=null;if(pi&&pi.p&&this.last===pi.p&&pi.p!==p&&!pi.done){pi.done=true;if(same){if(pi.pass){pi.p.st.pk++;this.T[p.team].st.pk++}this.passChain=p}else p.st.in++}
  if(!same)this.passChain=null;else if(this.last!==p)this.passChain=p;
  this.own=p;this.won(p);p.hold=false;p.tr=null;this.last=p;this.tgt=null;if(hyp(b.vx,b.vy)>7&&p.slot.role!=='GK')this.anim(p,ANIM.trap);b.cx=b.cy=0;b.vx=b.vy=b.vz=0;b.z=.11;const tempo=this.T[p.team].tac.tempo;p.dec=(.42+this.r()*.62)*(1.3-p.e.tec/300)*[1.08,1.02,.86][tempo];if(p.slot.role==='GK')p.dec+=.7;this.settle=this.t}
 header(p){const u=this.ux(p.team,p.x),v=Math.abs(p.y-W/2);if(this.osFlag===p||this.osR?.includes(p)){return this.control(p)}this.osFlag=this.osR=null;const pi=this.passInfo;if(pi&&pi.p.team===p.team&&!pi.done){pi.done=true;if(pi.pass){pi.p.st.pk++;this.T[p.team].st.pk++}this.passChain=p}this.last=p;
  if(u>L-14&&v<12)return this.shoot(p,true);this.anim(p,ANIM.head);if(u<11&&this.r()<.8)return this.behind(p,1-p.team,10)
  const f=7+this.r()*4+p.e.hea*.03;const [q]=this.near(p.x+this.dir(p.team)*7,p.y,p.team,p);this.passInfo={p,q,kind:'head',t:this.t};let tx=u<30?p.x+this.dir(p.team)*f:q.x,ty=u<30?p.y+(p.y>W/2?5:-5):q.y;p.fail=this.t+.6;let d=hyp(tx-p.x,ty-p.y)||1;const mx=u<30?14:11;if(d>mx){tx=p.x+(tx-p.x)*mx/d;ty=p.y+(ty-p.y)*mx/d;d=mx}const b=this.ball;/* ראש לא נותן לכדור מהירות של בעיטה: עד 11 מטר בשנייה, בקשת קצרה */const T=Math.max(.5,d/(8.5+p.e.hea*.025));b.cx=b.cy=0;b.vx=(tx-p.x)/T;b.vy=(ty-p.y)/T;b.z=1.9;b.vz=(.2-1.9+.5*G*T*T)/T;b.hd=1;this.own=null;this.kickT=this.t;this.tgt=u<30?null:{p:q,x:tx,y:ty};const qu=q?this.ux(p.team,q.x):0;if(u>=30&&qu>L/2&&qu>this.offLine(p.team)+.35)this.osFlag=q}
 step(){ // צעד סימולציה אחד
  if(this.done)return;this.t+=DT;
  if(this.phase==='half'){return}
  if(this.phase==='shootout')return this.stepPens();
  this.clock+=DT*CLOCK;const b=this.ball;
  if(Math.round(this.t*10)%20===0){for(const p of this.P)if(!p.off)this.eff(p);for(const T of this.T){T.mom*=.985;for(const p of T.p)if(p.tm)p.tm*=.99}}
  if(Math.round(this.t*10)%10===0&&this.own&&!this.sp)this.meas();
  if(Math.round(this.t*10)%60===0)for(let t=0;t<2;t++)if(!this.T[t].human)this.aiThink(t);
  if(this.sp){if(this.sp.n!==this.spN){this.sp.n=this.spN;if(this.sp.kind!=='celebrate'){if(this.owed){for(const d of this.owed)this.card(d,false,true);this.owed=null;if(this.done)return}}}this.stepSet();this.sync();return}
  const len=(this.half<=2?45:15)*60;if(this.clock>=len&&this.added!==this.half){this.added=this.half;this.addN=Math.max(1,Math.round(Math.min(this.stop[this.half-1]+(this.half===2?90:30),this.half<=2?600:180)/60));this.ev('added',0,null,{n:this.addN})}if(this.clock>len+(this.addN||1)*60&&!this.shot&&(this.ux(this.last?.team??0,b.x)<78||this.clock>len+(this.addN||1)*60+150))return this.endHalf();
  // כדור
  const o=this.own;
  if(o){if(!o.hold)this.T[o.team].st.pos+=DT*.35;const v=hyp(o.vx,o.vy),d=this.dir(o.team);if(o.hold){b.x=o.x+d*.4;b.y=o.y;b.z=1.1}else{const fx=v>.8?o.vx/v:d,fy=v>.8?o.vy/v:0;b.x+=(o.x+fx*.65-b.x)*.6;b.y+=(o.y+fy*.65-b.y)*.6;b.z=.11}
   o.dec-=DT;if(o.slot.role==='GK'){if(o.dec<=0||!o.hold&&this.pressure(o)<4.5)this.release(o)}else if(o.dec<=0){o.hold=false;this.decide(o)}else if(!o.tr){const pr=this.pressure(o);if(pr<1.7&&o.dec>.35&&this.r()<.1)o.dec=.15}}
  else if(this.shot){const s=this.shot;s.t+=DT;const k=Math.min(s.t,s.end);b.x=s.sx+b.vx*k;b.y=s.sy+b.vy*k+(s.cv||0)*k*(s.T-k);b.z=Math.max(.11,s.sz+b.vz*k-.5*G*k*k);
   if(!s.dove&&s.gk&&s.out!=='block'){const g=s.gk,l=s.ky-g.y,a=Math.abs(l),lead=s.out==='save'?clamp(.27+a*.12,.27,.55):.4;if(s.kt-s.t<lead){s.dove=true;let q=a,z=s.kz;if(s.out==='goal'||s.out==='post')q=Math.min(2.6,Math.max(0,a-Math.max(.5,a*.2)));else if(s.out==='wide'){if(a>4.6)q=-1;else if(z>2.6){q=Math.min(q,.4);z=2.5}else q=Math.min(2.5,a*.65)}if(q>=0){this.anim(g,dive(q,z,l*this.dir(g.team)>0));g.dn=this.t+(q<.55?.45:1.45)}}}
   if(s.blockAt&&s.t>=s.blockAt){this.shot=null;const[q]=this.near(b.x,b.y,1-s.p.team);this.last=q;if(this.ux(s.p.team,q.x)>L-16.5&&Math.abs(q.y-W/2)<20&&q.slot.role!=='GK'&&this.r()<.03){this.ev('hand',q.team,q);this.ev('penalty',s.p.team,s.p,{hand:1});this.setup('pen',s.p.team,this.fx(s.p.team,L-11),W/2,4.5)}else if(this.r()<.86)this.behind(q,s.p.team);else{b.vx=-this.dir(s.p.team)*(2+this.r()*5);b.vy=this.g(5);b.vz=2;this.kickT=this.t;this.passInfo=null}}
   else if(s.t>=s.end)this.resolveShot()}
  else{if(b.cx||b.cy){if(b.z>.2||b.vz>0){b.vx+=b.cx*DT;b.vy+=b.cy*DT}else b.cx=b.cy=0}b.x+=b.vx*DT;b.y+=b.vy*DT;b.z+=b.vz*DT;if(b.z>.12||b.vz>0){b.vz-=G*DT;if(b.z<=.11){b.z=.11;if(b.vz<-2){const k=b.hd?.55:.72;b.hd=0;b.vz*=-.45;b.vx*=k;b.vy*=k}else b.vz=0}}else{const v=hyp(b.vx,b.vy);if(v>0){const n=Math.max(0,v-FR*DT);b.vx*=n/v;b.vy*=n/v}}}
  if(this.sp){this.sync();return}
  if(!this.shot&&(b.x<-.2||b.x>L+.2||b.y<-.2||b.y>W+.2)){this.outOfPlay();this.sync();return}
  this.movePlayers();
  if(!this.own&&!this.shot){if(!(this.fly>this.t))this.contest()}else if(this.own&&!this.sp)this.tackles();
  this.sync()}
 meas(){const o=this.own,t=o.team,u=this.ux(t,o.x),v=this.uy(t,o.y),A=this.T[t],D=this.T[1-t];if(u>66)A.st.z[v<W*.32?0:v>W*.68?2:1]++;let a=99,b=-1,n=0,s=0;for(const p of A.p)if(!p.off&&p.slot.role!=='GK'){a=Math.min(a,p.y);b=Math.max(b,p.y)}A.st.wd+=b-a;A.st.wdN++;const l=D.p.filter(p=>!p.off&&p.slot.role==='CB');if(l.length){D.st.dl=(D.st.dl||0)+l.reduce((x,p)=>x+this.ux(1-t,p.x),0)/l.length;D.st.dp++}}
 sync(){}
 outOfPlay(){const b=this.ball,lt=this.last?.team??0,rl=[clamp(b.vx,-14,14),clamp(b.vy,-14,14)];this.fly=0;this.osFlag=this.osR=null;this.own=null;const r=this.outBy(b,lt);if(this.sp&&this.sp.kind!=='celebrate')this.sp.roll=rl;return r}
 outBy(b,lt){
  if(b.y<-.2||b.y>W+.2)return this.setup('throw',1-lt,clamp(b.x,1,L-1),b.y<0?0:W,1.3);
  const end=b.x<0?0:L;const defT=this.fx(0,0)===end?0:1;
  // כדור חופשי שעבר בין הקורות הוא שער, חוץ מחידוש שאי אפשר להבקיע ממנו ישירות
  if(Math.abs(b.y-W/2)<3.6&&b.z<2.4&&!(this.tk===this.last)&&!(this.noG>this.t))return(this.nGoal=(this.nGoal||0)+1,lt===defT?this.goal(this.last,null,true):this.goal(this.last,null));if(lt===defT){this.corner(1-defT)}else this.setup('goalkick',defT,this.fx(defT,5.5),W/2+(this.r()<.5?-6:6),2.4)}
 movePlayers(){const b=this.ball,o=this.own,lt=o?o.team:(this.tgt?this.tgt.p.team:this.last?.team??0);
  // מי רודף אחרי כדור חופשי
  let ch=[null,null],ip=[null,null];
  if(!o&&!this.shot){const pts=[];let x=b.x,y=b.y,z=b.z,vx=b.vx,vy=b.vy,vz=b.vz;for(let k=0;k<16;k++){pts.push([x,y,z]);for(let j=0;j<2;j++){x+=vx*DT;y+=vy*DT;z+=vz*DT;if(z>.12||vz>0){vz-=G*DT;if(z<=.11){z=.11;if(vz<-2){vz*=-.45;vx*=.72;vy*=.72}else vz=0}}else{const v=hyp(vx,vy);if(v>0){const n=Math.max(0,v-FR*DT);vx*=n/v;vy*=n/v}}}}
   for(let t=0;t<2;t++){let bt=1e9;for(const p of this.T[t].p){if(p.off||p===this.tk&&this.last===p)continue;if(p.slot.role==='GK'&&this.ux(t,b.x)>22)continue;for(let k=0;k<16;k++){const q=pts[k];if(q[2]>2.3)continue;const d=Math.max(0,hyp(q[0]-p.x,q[1]-p.y)-.6);if(d<=p.max*.92*(k*.2)+.3||k===15){const tt=k*.2+(k===15?d/p.max:0)-(this.tgt?.p===p?.6:0);if(tt<bt){bt=tt;ch[t]=p;ip[t]=q}break}}}}}
  const defT=1-lt,tacD=this.T[defT].tac;let pr=null,pr2=null;
  const cp=this.cpress(defT);let pr3=null;
  if(o){let l=[];for(const p of this.T[defT].p){if(p.off||p.slot.role==='GK')continue;const gs=this.ux(o.team,p.x)>this.ux(o.team,o.x)-1.5?0:5;l.push([hyp(p.x-o.x,p.y-o.y)+gs,p])}l.sort((a,c)=>a[0]-c[0]);pr=l[0]?.[1];pr2=l[1]?.[1];if(cp)pr3=l[2]?.[1];if(o.hold)pr=pr2=pr3=null;this.presser=pr}
  const ou=o?this.ux(o.team,o.x):0,zone=[60,78,105][tacD.press];
  for(let t=0;t<2;t++){const poss=t===lt,ol=this.offLine(t);
   for(const p of this.T[t].p){if(p.off){this.move(p,L/2,-6);continue}
    if(o?.tr&&o.tr.q===p){const T=o.tr,d=this.dir(o.team);this.move(p,T.t<.45?o.x+d*1.9:p.x,T.t<.45?o.y:p.y-(T.win?T.sd*2.4:0),T.t<.45?.6:.55);continue}
    if(p===o){if(p.tr){this.trick(p);continue}if(p.hold||p.slot.role==='GK'){this.move(p,p.x,p.y,.3);continue}const a=p.drib&&p.drib.t>this.t?p.drib.a:0,d=this.dir(t);let tx=p.x+d*6*Math.cos(a),ty=p.y+d*6*Math.sin(a);const u=this.ux(t,p.x);if(u>98)ty=W/2,tx=this.fx(t,96);
      const near=pr&&hyp(pr.x-p.x,pr.y-p.y);if(near<4.6&&near>1.9&&u>38&&u<97&&p.e.dri>66&&this.t>(this.trT??25)&&(this.ux(t,pr.x)-u)>1.2&&this.r()<DT*2.2*(p.e.dri-60)/40){this.trT=this.t+55+this.r()*70;const v=p.y-W/2,k=[ANIM.step,ANIM.cut,ANIM.roul][Math.floor(this.r()*(p.e.tec>78?3:2))];p.tr={k,t:0,q:pr,sd:Math.abs(v)>22?-Math.sign(v):this.r()<.5?-1:1,win:this.r()<clamp(.62+(p.e.dri-pr.e.tck)*.01,.35,.85)};this.anim(p,k);continue}
      if(near<3){const s=(p.y-pr.y)>0?1:-1;ty+=s*3.5}
      this.move(p,tx,clamp(ty,1.5,W-1.5),.62+p.e.dri*.0022);continue}
    if(p===ch[t]){this.move(p,ip[t][0],ip[t][1],1);continue}
    if(this.shot&&p===this.shot.gk){const s=this.shot;if(s.dove){p.vx*=.5;p.vy*=.5}else{const l=s.ky-p.y,a=Math.abs(l);this.move(p,p.x,a>1.9&&s.t>.12?p.y+Math.sign(l)*(a-1.9):p.y,.75)}continue}
    if(p.dn>this.t){p.vx=p.vy=0;continue}
    const h=this.home(p,poss);let[tx,ty]=h,f=.62;const cta=poss&&this.ctr(t);
    if(p.slot.role==='GK'){if(!poss&&o&&this.ux(t,o.x)<14&&Math.abs(o.y-W/2)<12){tx=this.fx(t,Math.min(5,this.ux(t,o.x)*.45));ty=W/2+(o.y-W/2)*.5;f=.9}this.move(p,tx,ty,f+.15);continue}
    if(poss){p.run-=DT;const att=p.slot.x>.6;const u=this.ux(t,p.x);
     if(p.run<=0&&p.run>-99&&o&&att&&(ou>38||cta)&&this.r()<DT*(.26+.05*this.T[t].tac.ment+(p.slot.duty>0?.1:0)+(this.T[t].ins.run?.22:0)+(cta?1.2:0)))p.run=1.7;
     if(p.run>0){tx=this.fx(t,Math.min(L-6,ol+(p.run<1?6:-.6)));ty=p.y+(W/2-p.y)*.25;f=1}
     else{let tu=this.ux(t,tx);tu=Math.min(tu,ol-.7);tx=this.fx(t,tu);f=cta?.95:ou>60?.78:.62;
      if(o){const d=hyp(o.x-tx,o.y-ty);if(d<9&&d>0){tx+=(tx-o.x)/d*4;ty+=(ty-o.y)/d*4}
       if(ou>74&&!att&&p.slot.x>.38&&(p.slot.role==='CM'||p.slot.role==='DM'&&p.i%2)&&(Math.floor(this.t/5)+p.i)%3===0){tx=this.fx(t,Math.min(ol-.4,L-15));ty=W/2+(p.slot.y-.5)*30;f=.95}
       if(ou>82&&att){const box=this.fx(t,Math.min(ol-.2,L-6-(p.i%3)*3));tx=box;ty=W/2+(p.slot.y-.5)*(p.slot.role==='ST'?24:17);f=.9}}}
     }else{
     const du=o?hyp(p.x-o.x,p.y-o.y):99;if(this.turn&&this.turn.team!==t&&this.t-this.turn.t<5&&tacD.press<2)f=tacD.press?.8:.92;
     if(p===pr&&o&&(this.ux(o.team,o.x)>L-zone||du<9)){const d=this.dir(o.team),gx=this.fx(o.team,L),k=du>4?1.6:.4;const dd=hyp(gx-o.x,W/2-o.y)||1;tx=o.x+(gx-o.x)/dd*k+o.vx*.25;ty=o.y+(W/2-o.y)/dd*k+o.vy*.25;f=.93+tacD.press*.03}
     else if((p===pr2||p===pr3)&&o&&(ou>62||tacD.press===2)){const gx=this.fx(o.team,L),dd=hyp(gx-o.x,W/2-o.y)||1;tx=o.x+(gx-o.x)/dd*5;ty=o.y+(W/2-o.y)/dd*5;f=.85}
     else if(o?.hold&&o.slot.role==='GK'){const u=this.ux(o.team,tx);if(u<24){tx=this.fx(o.team,24);f=.8}}
     else if(p.slot.x<.6){ // שמירה על יריב קרוב
      let bd=11,m=null;for(const q of this.T[lt].p){if(q.off||q===o)continue;const d=hyp(q.x-h[0],q.y-h[1]);if(d<bd){bd=d;m=q}}
      if(m){const gx=this.fx(lt,L),dd=hyp(gx-m.x,W/2-m.y)||1,k=clamp(.35+p.e.pos*.004+(ou>70?.15:0),.3,.85);const mx=m.x+(gx-m.x)/dd*1.6+m.vx*.3,my=m.y+(W/2-m.y)/dd*1.6+m.vy*.3;tx=tx*(1-k)+mx*k;ty=ty*(1-k)+my*k;f=.8+(m.run>0?.18:0)}}
    }
    this.move(p,tx,ty,f)}}
  // הפרדה בין שחקנים
  const P=this.P;for(let i=0;i<22;i++)for(let j=i+1;j<22;j++){const a=P[i],c=P[j];if(!a||!c)continue;const dx=c.x-a.x,dy=c.y-a.y;if(dx>1||dx<-1||dy>1||dy<-1)continue;const d=hyp(dx,dy);if(d<.75&&d>0){const k=(.75-d)/2/d;a.x-=dx*k;a.y-=dy*k;c.x+=dx*k;c.y+=dy*k}}}
 contest(){const b=this.ball;if(this.last!==this.tk)this.tk=null;if(b.z>2.55)return;const air=b.z>1.15,rad=air?1.25:1.05,c=[];for(const p of this.P){if(p.off||p.fail>this.t||p.stun>0||p.dn>this.t||p===this.tk&&this.last===p)continue;const gk=p.slot.role==='GK'&&this.ux(p.team,p.x)<16.5&&Math.abs(p.y-W/2)<20.16;const d=hyp(p.x-b.x,p.y-b.y);if(d<rad+(gk?.8:0))c.push([p,d,gk])}
  if(!c.length)return;const v=hyp(b.vx,b.vy),T=this.tgt?.p;
  const lastT=this.last?.team;let bp=null,bs=-1;
  for(const[p,d,gk]of c){let s;if(gk)s=.75+p.e.han*.004;else if(air)s=.2+p.e.hea*.006+p.e.str*.0025;else s=p===T?.93:p.team===lastT?.75:(.2+p.e.pos*.0033+(v<9?.4:v<14?.18:0))*TUNE.inter;s*=.75+this.r()*.5;if(s>bs){bs=s;bp=[p,gk]}}
  const[p,gk]=bp;const ok=gk?.94:air?.9:p===T?.94+p.e.tec*.0005:p.team===lastT?.9:clamp((.12+p.e.pos*.0045+(v<9?.45:v<14?.15:0))*TUNE.inter,.05,.98);
  if(this.r()>ok){p.fail=this.t+.55;if(this.r()<.35){b.vx*=.5;b.vy*=.5;b.vx+=this.g(2);b.vy+=this.g(2);if(p.team!==lastT)this.osFlag=null}return}
  if(gk){const pi=this.passInfo,bk=pi&&pi.pass&&pi.p.team===p.team&&this.last===pi.p&&(pi.kind==='short'||pi.kind==='loft');this.control(p);if(this.own===p){p.hold=!bk;p.dec=bk?.7:2+this.r();if(!bk){b.z=1.1;this.anim(p,dive(0,1.2,false));this.anims=this.anims.filter(a=>!(a[1]===ANIM.trap&&this.P[a[0]]===p))}}return}
  if(air&&b.z>1.35&&(this.pressure(p)<2.3||this.ux(p.team,p.x)>L-14))return this.header(p);
  this.control(p)}
 tackles(){const o=this.own;if(!o||o.hold||o.tr||o.slot.role==='GK'||this.t-this.settle<.25)return;for(const q of this.T[1-o.team].p){if(q.off||q.stun>0)continue;const d=hyp(q.x-o.x,q.y-o.y);if(d>1.35)continue;if(this.r()>DT*1.9*TUNE.tackle)continue;
   const u=this.ux(o.team,o.x),box=u>L-16.5&&Math.abs(o.y-W/2)<20.2,pf=(.15+(60-q.e.tck)*.0016)*TUNE.foul*(box?.15:1);const k=this.r();if(k<pf){return this.foul(q,o)}
   const win=clamp(.44+(q.e.tck*.7+q.e.str*.3-o.e.dri*.7-o.e.str*.15-o.e.tec*.15)*.007,.15,.8);
   if(this.r()<win){q.st.tk++;if(u>81&&this.r()<.85){this.passChain=null;return this.behind(q,o.team)}this.passChain=null;this.passInfo=null;if(this.r()<.3)this.anim(q,ANIM.slide);if(this.r()<.62){o.stun=.5;this.control(q)}else{const b=this.ball;this.own=null;this.last=this.r()<.6?q:o;b.vx=this.g(5);b.vy=this.g(5);b.vz=1;this.kickT=this.t;o.fail=this.t+.4;q.fail=this.t+.3}}
   else{q.stun=.75;o.st.dr++;o.dec=Math.max(o.dec,.35);if(this.r()<.25)this.anim(q,ANIM.slide)}return}}
 stepSet(){const s=this.sp,b=this.ball,ch=this.changing();s.age=(s.age||0)+DT;s.t-=DT;if(ch&&s.t<.7)s.t=.7;else if(s.t<0&&!ch&&s.kind!=='celebrate'){const w=s.rs?.8:.55;this.clock-=DT*CLOCK*w;this.stop[Math.min(3,this.half-1)]+=DT*CLOCK*.2}
  if(s.kind==='celebrate'){if(s.net){const n=s.net,gx=this.fx(s.team,L),o=Math.sign(gx-L/2);n[3]+=n[0]*DT;n[4]+=n[1]*DT;n[5]+=n[2]*DT;n[2]-=G*DT;if((n[3]-gx)*o>1.5){n[3]=gx+o*1.5;n[0]*=-.06;n[1]*=.25;n[2]*=.4}if(Math.abs(n[4]-W/2)>3.4){n[4]=W/2+Math.sign(n[4]-W/2)*3.4;n[1]*=-.1}if(n[5]>2.2){n[5]=2.2;n[2]=Math.min(0,n[2])}if(n[5]<.11){n[5]=.11;n[2]=n[2]<-1.5?-n[2]*.4:0;n[0]*=.75;n[1]*=.75}b.x=n[3];b.y=n[4];b.z=n[5]}for(const p of this.P)if(!p.off){if(p.dn>this.t){p.vx=p.vy=0;continue}const q=this.spTarget(p);this.move(p,q[0],q[1],p===s.by?.95:p.team===s.team?.9:.3)}
   if(Math.round(s.t*10)===20)for(const p of this.act(s.team))if(hyp(p.x-s.by.x,p.y-s.by.y)<5)this.anim(p,ANIM.cheer);
   if(s.t<=0){this.setup('kickoff',1-s.team,L/2,W/2,2.6)}return}
  // בזמן ההכנה הכדור כבר בנקודה
  if(s.roll&&s.age<.9){b.x+=s.roll[0]*DT;b.y+=s.roll[1]*DT;s.roll[0]*=.86;s.roll[1]*=.86;b.z=Math.max(.11,b.z-.25)}else if(s.t<3.2){b.x+=(s.x-b.x)*.35;b.y+=(clamp(s.y,.1,W-.1)-b.y)*.35;b.z=s.kind==='throw'?1.9:.11}
  for(const p of this.P){if(p.off){if(p.offT>this.t)p.vx=p.vy=0;else this.move(p,L/2,-6);continue}if(p.dn>this.t){p.vx=p.vy=0;continue}if(this.med?.p===p){p.vx=p.vy=0;continue}if(p.leave){this.move(p,p.leave[0],p.leave[1],.78);continue}const q=this.spTarget(p);this.move(p,q[0],q[1],p===s.taker?(s.rs===2||s.rs===3?.24:s.rs===4?(s.big?.72:.5):1):p.enter?1:.85)}
  const tk=s.taker,d=hyp(tk.x-s.x,tk.y-s.y),R=s.kind==='corner'||s.kind==='free'||s.kind==='pen';if(R?this.rite(s,ch):s.t<=0&&(d<(s.kind==='throw'?1.4:3.4)&&this.ready(s)||s.t<-8)){if(d>=3.4){tk.x=s.x-this.dir(s.team);tk.y=s.y}
   this.sp=null;this.tk=tk;b.x=s.x;b.y=clamp(s.y,.1,W-.1);this.last=tk;const tm=s.team,mates=this.act(tm).filter(p=>p!==tk);tk.stun=0;this.passInfo=null;this.passChain=null;
   const closest=n=>mates.filter(p=>p.slot.role!=='GK').map(p=>[hyp(p.x-tk.x,p.y-tk.y),p]).sort((a,c)=>a[0]-c[0])[Math.min(n,mates.length-2)][1];
   if(s.kind==='pen')return this.shoot(tk,false,true);
   if(s.kind==='kickoff'){return this.pass(tk,closest(Math.floor(this.r()*2)+1),'short')}
   if(s.kind==='throw'){this.noOff=true;const q=closest(Math.floor(this.r()*2.4));this.pass(tk,q,'short');this.ball.z=1.8;this.ball.vz=1.5;this.anims.pop();this.anim(tk,ANIM.throw);return}
   if(s.kind==='corner'){this.noOff=true;const box=mates.filter(p=>this.ux(tm,p.x)>L-20);if(this.r()<.12||!box.length)return this.pass(tk,closest(0),'short');const w=box.map(p=>[p.e.hea+(p.slot.role==='CB'?14:0)+this.r()*45,p]).sort((a,c)=>c[0]-a[0])[0][1];return this.pass(tk,w,'cross')}
   if(s.kind==='free'){const u=this.ux(tm,s.x),v=Math.abs(s.y-W/2),gd=hyp(L-u,v);if(!s.ind&&gd<29&&v<18&&this.r()<.6){this.fkT=this.t;return this.shoot(tk)}if(s.big&&this.r()<.85){const ol=this.offLine(tm),box=mates.filter(p=>this.ux(tm,p.x)>L-24&&this.ux(tm,p.x)<=ol+.3);if(box.length)return this.pass(tk,box[Math.floor(this.r()*box.length)],'cross')}
    return this.pass(tk,this.open(tk,3.5,2.4,5,28)||closest(Math.floor(this.r()*3)),'short')}
   if(s.kind==='goalkick'){const dr=this.T[tm].tac.direct;if(this.r()<.25+dr*.25){const f=mates.filter(p=>p.slot.x>.55);this.noOff=true;return this.pass(tk,f[Math.floor(this.r()*f.length)]||closest(0),'loft')}const q=this.open(tk,6,3,7,36);if(q)return this.pass(tk,q,'short');const f=mates.filter(p=>p.slot.x>.55);this.noOff=true;return this.pass(tk,f[Math.floor(this.r()*f.length)]||closest(0),'loft')}
  }}
 // לפני שמחדשים: כל יריב במרחק שהחוק דורש, ובפתיחה כל קבוצה בחצי שלה
 ready(s){const tm=s.team,c=W/2;for(const p of this.P){if(p.off||p===s.taker||p.leave)continue;const op=p.team!==tm,d=hyp(p.x-s.x,p.y-s.y),u=this.ux(tm,p.x),box=u>L-16.5&&Math.abs(p.y-c)<20.16;
   if(s.kind==='kickoff'){if(this.ux(p.team,p.x)>L/2+.4||op&&d<9)return false}
   else if(s.kind==='pen'){if(!(op&&p.slot.role==='GK')&&(box||d<9.1||u>L-11))return false}
   else if(s.kind==='goalkick'){if(op&&u<16.5&&Math.abs(p.y-c)<20.16)return false}
   else if(op&&d<(s.kind==='throw'?2:9)&&!(s.kind==='free'&&p.slot.role==='GK'&&this.ux(p.team,p.x)<1.5))return false}return true}
 endHalf(){this.sp=null;this.own=null;this.shot=null;this.ev(this.half===2?'ft90':this.half===1?'ht':'eth',0,null);
  const agg=this.o.agg||[0,0],lvl=this.score[0]+agg[0]===this.score[1]+agg[1];
  if(this.half===2&&!(this.o.ko&&lvl)||this.half===4&&!lvl)return this.finish();
  if(this.half===2&&this.o.ko==='pens'||this.half===4)return this.startPens();
  this.phase='half';this.halfT=0;for(const T of this.T)for(const p of T.p)p.leave=null;this.flushSubs();if(!this.o.live)this.nextHalf()}
 nextHalf(){this.med=null;if(this.phase!=='half')return;for(let t=0;t<2;t++){if(!this.T[t].human&&!this.T[t].tkN)this.aiTalk(t)}this.flushSubs();for(const T of this.T){T.tkN=0;T.tkP={};T.tkL=null;T.tkT=null}this.half++;this.clock=0;this.phase='play';for(const p of this.P)p.en=Math.min(100,p.en+5);this.setup('kickoff',this.half%2===1?this.kickTeam:1-this.kickTeam,L/2,W/2,2);for(const p of this.P){if(p.off)continue;const q=this.spTarget(p);p.x=q[0];p.y=q[1];p.vx=p.vy=0}this.ball.x=L/2;this.ball.y=W/2}
 startPens(){for(const T of this.T){T.pend=[];for(const p of T.p)p.leave=null}this.phase='shootout';this.pens=[[],[]];this.pt=3;this.endMin=this.half===2?'90':'120';this.half=5;this.ev('pens',0,null);this.pord=[0,1].map(t=>this.act(t).sort((a,b)=>(a.slot.role==='GK')-(b.slot.role==='GK')||(b.e.fin*.6+b.e.cmp*.5)-(a.e.fin*.6+a.e.cmp*.5)));const mn=Math.min(...this.pord.map(a=>a.length));this.pord=this.pord.map(a=>a.slice(0,mn)); // כולם בועטים לפני שמישהו בועט שוב, והקבוצות משוות מספרים
  this.pk=null}
 stepPens(){const b=this.ball,n=this.pens[0].length+this.pens[1].length,t=n%2,gx=L;
  if(!this.pk){this.pk={k:this.pord[t][Math.floor(n/2)%this.pord[t].length],t:2.4,sh:0}}
  const pk=this.pk,k=pk.k,gk=this.act(1-t).find(p=>p.slot.role==='GK');
  for(const p of this.P){if(p.off)continue;if(p===k){if(!pk.sh)this.move(p,L-11-(pk.t>.7?3:.6),W/2,.8)}else if(p===gk){if(!pk.sh)this.move(p,L-.3,W/2,.9);else p.vx=p.vy=0}else if(p.slot.role==='GK')this.move(p,L-10,12,.6);else this.move(p,L/2+(p.team?1.5:-1.5),W/2-8+p.i*1.6,.6)}
  pk.t-=DT;if(!pk.sh){b.x=L-11;b.y=W/2;b.z=.11;b.vx=b.vy=0;if(pk.t<=0){const pg=clamp(.76+(k.e.fin*.5+k.e.cmp*.5-76)*.005-((gk?gk.e.ref:40)-80)*.004,.4,.93);const g=this.r()<pg,s=this.r()<.5?-1:1;pk.g=g;pk.sh=1;pk.ty=W/2+s*(1.5+this.r()*1.7);pk.wide=!g&&this.r()<.3;if(pk.wide)pk.ty=W/2+s*4.6;pk.tz=.3+this.r()*1.6;pk.t0=0;this.anim(k,ANIM.kick);if(gk){const gs=g?(this.r()<.6?-s:s):s;const l=g||pk.wide?gs*(g&&gs===s?Math.max(.7,Math.abs(pk.ty-W/2)-.75):2):pk.ty-gk.y;this.anim(gk,dive(l,g?.6:pk.tz,l<0))}}}
  else{pk.t0+=DT;const f=Math.min(1,pk.t0/.45);b.x=L-11+11.4*f*(pk.g||pk.wide?1:.965);b.y=W/2+(pk.ty-W/2)*f;b.z=.11+pk.tz*f;
   if(pk.t0>=.5&&!pk.res){pk.res=true;this.pens[t].push(pk.g?1:0);this.ev(pk.g?'pscore':'pmiss',t,k,{pens:this.pens.map(a=>a.reduce((x,y)=>x+y,0))});this.anim(k,pk.g?ANIM.cheer:ANIM.sad)}
   if(pk.t0>1.9){this.pk=null;const[a,c]=this.pens,sa=a.reduce((x,y)=>x+y,0),sc=c.reduce((x,y)=>x+y,0),ra=Math.max(0,5-a.length),rc=Math.max(0,5-c.length);if(a.length>=5&&c.length>=5?a.length===c.length&&sa!==sc:sa>sc+rc||sc>sa+ra){this.finish()}}}}
 winner(){const g=this.o.agg||[0,0],a=this.score[0]+g[0],b=this.score[1]+g[1];if(a!==b)return a>b?0:1;if(this.pens){const s=this.pens.map(x=>x.reduce((p,q)=>p+q,0));return s[0]>s[1]?0:1}return-1}
 finish(){if(this.done)return;this.done=true;this.phase='end';this.ev('ft',0,null);const m=this.half>=3?120:90;
  for(let t=0;t<2;t++){const T=this.T[t];T.all=[...T.p,...(T.out||[])];const con=this.score[1-t],win=this.score[t]-con;for(const p of T.all){const s=p.st;s.min=Math.max(1,Math.round((p.outAt??m)-p.on));const df=['GK','CB','RB','LB'].includes(p.slot.role);
    let r=6.35+s.g*1.05+s.as*.7+s.kp*.12+s.tk*.09+s.in*.08+s.sv*.17+s.dr*.05-s.y*.25-s.rd*1.6-s.og*1-s.fo*.05+(s.pa>4?(s.pk/s.pa-.76)*1.6:0)+clamp(win,-3,3)*.16+(df?(con===0?.55:-.16*con):0)+(s.sh?Math.min(.3,(s.sot-s.sh*.35)*.1):0);r=6.4+(r-6.4)*Math.min(1,s.min/45)+this.g(.12);s.rat=Math.round(clamp(r,3.5,10)*10)/10}}
  let mv=null;for(const T of this.T)for(const p of T.all)if(!mv||p.st.rat>mv.st.rat)mv=p;this.mvp=mv.d.id}
 run(){this.o.live=false;let n=0;while(!this.done&&n++<20000)this.step();if(!this.done)this.finish();return this}
 // דחיסת פריים ללקוח: מיקומים בדצימטרים
 frame(){const f=[];for(const p of this.P)f.push(Math.round(p.x*10),Math.round(p.y*10));const b=this.ball;f.push(Math.round(b.x*10),Math.round(b.y*10),Math.round(b.z*10));const a=this.anims;this.anims=[];return[Math.round(this.clock),f,this.own?this.P.indexOf(this.own):-1,a.length?a.flat():0,this.P.reduce((m,p,i)=>p.off?m|1<<i:m,0)]}
}
