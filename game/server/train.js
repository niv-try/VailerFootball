// אימון יומי: כל יום, כל שחקן, כל יכולת. מה שמתאמנים עליו עולה מהר, מה שמזניחים נשחק לאט
import{KEYS,KI,WEIGHTS}from'../public/js/shared.js';import{ageOf,dow,addD}from'./world.js';
const clamp=(v,a,b)=>v<a?a:v>b?b:v,FIELD=KEYS.slice(0,15),GK=['ref','han','gkp','kic'],BODY=['pac','sta','str'];
// משקל כל יכולת בכל סוג אימון. מה שלא רשום מקבל o (משקל אחר)
const F={
 balanced:{o:.62,k:{}},
 attack:{o:.16,k:{fin:1.7,lng:1.3,crs:1.15,dri:1.3,tec:.9,vis:.7,hea:.6,pas:.45}},
 defense:{o:.16,k:{tck:1.7,pos:1.7,hea:1.25,cmp:.8,str:.7,wrk:.6}},
 physical:{o:.12,k:{pac:1.45,sta:1.8,str:1.6,wrk:1.1}},
 possession:{o:.16,k:{pas:1.7,vis:1.4,tec:1.3,cmp:.9,dri:.55}},
 tactical:{o:.2,k:{pos:.9,vis:.8,cmp:.9,wrk:.7}},
 rest:{o:0,k:{}},match:{o:0,k:{}}};
const FG={balanced:{o:.4,k:{ref:.8,han:.8,gkp:.8,kic:.6}},attack:{o:.15,k:{kic:1.5,pas:1.1,cmp:.6}},defense:{o:.15,k:{ref:1.6,gkp:1.6,han:1.4}},physical:{o:.12,k:{str:1.4,sta:1.3,pac:1.1,ref:.5}},possession:{o:.15,k:{pas:1.4,kic:1.3,cmp:1,tec:.8}},tactical:{o:.2,k:{gkp:1.2,cmp:1}},rest:{o:0,k:{}},match:{o:0,k:{}}};
export const wOf=(f,k,gk)=>{const q=(gk?FG:F)[f]||F.balanced;return q.k[k]??q.o};
export const avgA=sq=>{const o=sq.filter(p=>p.pos[0]!=='GK'),g=sq.filter(p=>p.pos[0]==='GK');return KEYS.map((k,i)=>{const l=GK.includes(k)?g:o;return l.length?Math.round(l.reduce((s,p)=>s+p.a[i]+(p.fr?.[i]||0),0)/l.length*100)/100:0})};
// חדות: מה שהתאמנו עליו בימים האחרונים נותן עד 3 נקודות נוספות במשחק הקרוב
const SH={attack:['fin','lng','crs','dri'],defense:['tck','pos','hea','ref','gkp'],physical:['pac','sta','str','wrk'],possession:['pas','vis','tec','cmp']};
export const sharp=c=>{const o=KEYS.map(()=>0);for(const f in SH){const v=(c.shp?.[f]||0)/100*3;for(const k of SH[f])o[KI[k]]=Math.max(o[KI[k]],v)}return o};
export function trainDay(w,c,t){const day={d:w.date,f:t.f,i:t.i,rec:t.rec?1:0,up:[],dn:[],best:[]},I=[.72,1,1.32][t.i]??1,sq=w.squad(c.id),Sh=c.shp??={attack:0,defense:0,physical:0,possession:0};
 for(const f in Sh)Sh[f]=clamp(Sh[f]*.9+(t.f===f?[11,16,22][t.i]:t.f==='balanced'?5:0),0,100);
 if(t.f!=='match')for(const p of sq){const gk=p.pos[0]==='GK',age=ageOf(p,w.date),fr=p.fr??=KEYS.map(()=>0),W=WEIGHTS[p.pos[0]],gap=p.pot-p.ovr,own=p.tf0;
  if(p.inj){for(const k of['sta','pac'])fr[KI[k]]-=.02}
  const ageF=age<=18?1.4:age<=21?1.25:age<=24?1:age<=27?.72:age<=30?.48:.28,gapF=clamp(.2+gap*.1,.14,1.25),morF=.62+p.mor/185,sk=c.sk||{},kf=(sk.youth&&age<=21?1.25:1);let best=0,bk=null;
  if(!p.inj)for(const k of gk?[...FIELD,...GK]:FIELD){const i=KI[k];let v=wOf(t.f,k,gk);if(own&&t.f!=='rest')v=v*.75+wOf(own,k,gk)*.55;if(sk.atk&&/fin|lng|crs|dri|pas|tec|vis/.test(k))v*=1.15;if(sk.def&&/tck|pos|hea|str|sta|pac/.test(k))v*=1.15;
   // ככל שהיכולת גבוהה יותר, קשה יותר לשפר אותה. יכולת מוזנחת נשחקת לאט
   const hi=clamp((101-p.a[i])/22,.12,1.15),g=.034*v*I*ageF*gapF*morF*kf*hi*(.7+w.rnd()*.6),lose=t.f==='rest'?0:v<.3&&(W[k]||!gk)?.0042*clamp((p.a[i]-45)/35,0,1.2):0,old=BODY.includes(k)&&age>=31?(age-30)*.0032:0;const d=g-lose-old;fr[i]+=d;if(g>best){best=g;bk=k}}
  for(const k of KEYS){const i=KI[k];if(fr[i]>=1){fr[i]--;if(p.a[i]<97){p.a[i]++;(p.up??={})[k]=(p.up[k]||0)+1;day.up.push([p.id,k,p.a[i]])}}else if(fr[i]<=-1){fr[i]++;if(p.a[i]>20){p.a[i]--;(p.up??={})[k]=(p.up[k]||0)-1;day.dn.push([p.id,k,p.a[i]])}}}
  if(day.up.some(u=>u[0]===p.id)||day.dn.some(u=>u[0]===p.id))w.re(p);if(bk)day.best.push([p.id,bk,Math.round(best*1000)/1000])}
 day.best=day.best.sort((a,b)=>b[2]-a[2]).slice(0,3);c.trl=[...(c.trl||[]).slice(-13),day];return day}
// מה המסך של האימונים צריך: השבוע, מה קרה, ואיך היכולות של הקבוצה זזו
export function trainView(w,c){const sq=w.squad(c.id),mine=f=>f.h===c.id||f.a===c.id,d0=w.date,N=i=>w.P[i]?{id:i,n:w.nm(w.P[i])}:null,wk=[];const sv=w.date;
 for(let i=0;i<7;i++){const d=addD(d0,i),g=w.fx.find(f=>f.d===d&&mine(f));w.date=d;const t=w.trn(c);w.date=sv;wk.push({d,dow:dow(d),f:t.f,i:t.i,rec:t.rec?1:0,op:g?(g.h===c.id?g.a:g.h):0,set:c.plan?.[dow(d)]||null})}
 const L=(c.trl||[]).slice(-7).reverse().map(x=>({...x,up:x.up.map(u=>[N(u[0]),u[1],u[2]]).filter(u=>u[0]),dn:x.dn.map(u=>[N(u[0]),u[1],u[2]]).filter(u=>u[0]),best:x.best.map(u=>[N(u[0]),u[1]]).filter(u=>u[0])}));
 return{wk,log:L,now:avgA(sq),old:c.avh?.[Math.max(0,c.avh.length-5)]||null,shp:Object.fromEntries(Object.entries(c.shp||{}).map(([k,v])=>[k,Math.round(v)])),cond:Math.round(sq.reduce((s,p)=>s+p.cond,0)/sq.length),plan:c.plan||Array(7).fill(null)}}
