// שיחת המחצית: מה אומרים, איך כל שחקן מגיב, ומה זה עושה לו על המגרש
import{styleOf}from'../public/js/shared.js';
const W=68,clamp=(v,a,b)=>v<a?a:v>b?b:v;
export const PERSON={lead:['מנהיג','סוחף אחריו את כולם. אפשר לדרוש ממנו'],hot:['חם מזג','כעס יכול להצית אותו, לטוב ולרע'],shy:['רגיש','צריך עידוד. צעקות שוברות אותו'],cool:['קריר','קשה להזיז אותו לכל כיוון'],pro:['מקצוען','אוהב הוראות ברורות ודרישה גבוהה']};
const PK=['pro','shy','hot','cool','lead','shy','pro','hot'];
export const persOf=id=>PK[(Math.imul(id^0x5bd1e995,0x27d4eb2d)>>>9)&7];
// c: {df הפרש, fav פייבוריטים, home, bet מצבים טובים מהיריבה}
export const TEAM={
 praise:{g:'good',x:'אני גאה בכם. ככה משחקים כדורגל!',f:c=>c.df>0?.9:c.df===0?(c.fav?-.1:.6):c.bet?.25:-.6},
 believe:{g:'good',x:'אני מאמין בכל אחד מכם. אנחנו עוד נהפוך את זה',f:c=>c.df<0?.9:c.df===0?.6:.05},
 calm:{g:'good',x:'תירגעו, תיהנו מהמשחק. אין עליכם שום לחץ',f:c=>!c.fav?.65:c.df>0?.1:-.15},
 fans:{g:'good',x:'תסתכלו על היציע. תעשו את זה בשבילם',f:c=>c.home?.6:.3},
 focus:{g:'mid',x:'זה עוד לא נגמר. להישאר מרוכזים עד השריקה',f:c=>c.df>0?.8:.35},
 more:{g:'mid',x:'אתם יכולים הרבה יותר מזה, ואתם יודעים את זה',f:c=>c.df<0?.55:c.df===0?(c.fav?.65:.2):c.df===1&&c.fav?.25:-.4},
 angry:{g:'bad',x:'זאת בושה! אתם משחקים בלי לב!',f:c=>c.df<=-2?.75:c.df===-1?(c.fav?.65:.1):c.df===0&&c.fav?.1:-.9},
 threat:{g:'bad',x:'מי שלא נלחם, לא משחק אצלי יותר',f:c=>c.df<0?.3:-.7}};
export const TACT={
 run:{x:'הם משאירים שטח מאחור. לרוץ לשם!',fx:'יותר ריצות מאחורי ההגנה'},
 close:{x:'לסגור את האמצע. שיילכו לאגפים',fx:'הקבוצה מצטופפת במרכז כשאין כדור'},
 shoot:{x:'לבעוט יותר! לבדוק את השוער',fx:'יותר בעיטות לשער, גם מרחוק'}};
export const ONE={praise:'אתה מצוין היום. תמשיך ככה',back:'אני איתך, גם אם טעית. קדימה',push:'אני צריך ממך הרבה יותר',calm:'תשחק רגוע, בלי להסתבך',angry:'אתה לא מתאמץ! תתעורר!'};
const SAY={up2:['יאללה, אנחנו לוקחים את זה!','בשבילך, המאמן. עד הסוף!','ככה! עכשיו נראה להם','אני מוכן לרוץ עד השריקה'],up:['ברור, המאמן','סומך עליך','נעשה את זה','אני על זה'],no:['בסדר','שמעתי','הוא מהנהן','נראה'],dn:['אני עושה מה שאני יכול','לא נראה לי הוגן','הוא מוריד את הראש','טוב...'],dn2:['ככה אתה מדבר אלינו?','הוא מסתכל לרצפה ושותק','אולי תעלה אתה לשחק','זה ממש לא עוזר']};
export class Talk{
 live(p){const s=p.st,c=this.score[1-p.team],df=['GK','CB','RB','LB'].includes(p.slot.role);return Math.round(clamp(6.4+s.g*1+s.as*.7+s.kp*.15+s.tk*.1+s.in*.09+s.sv*.18-s.y*.3-s.og-s.rd*1.6+(s.pa>4?(s.pk/s.pa-.76)*1.6:0)-(df?c*.2:0)+(df&&!c?.25:0),4,10)*10)/10}
 ctx(t){const T=this.T[t],O=this.T[1-t];return{df:this.score[t]-this.score[1-t],fav:T.gap>.35,home:t===0&&!this.o.neutral,bet:T.st.xg>O.st.xg+.15}}
 // כל מה שמסך חדר ההלבשה צריך
 dress(t){const T=this.T[t],O=this.T[1-t],c=this.ctx(t),n=[],z=O.st.z,zs=z[0]+z[1]+z[2]||1,mz=z.indexOf(Math.max(...z)),pos=Math.round(100*T.st.pos/(T.st.pos+O.st.pos||1)),ol=O.st.dl/(O.st.dp||1);
  n.push(c.bet?'היו לנו מצבים טובים יותר מהם. הדרך נכונה.':O.st.xg>T.st.xg+.15?'הם הגיעו למצבים טובים יותר מאיתנו.':'המצבים לשער די שווים.');
  if(zs>8&&z[mz]/zs>.42)n.push(`רוב ההתקפות שלהם מגיעות ${['מהאגף השמאלי שלהם, אל המגן הימני שלנו','מהמרכז','מהאגף הימני שלהם, אל המגן השמאלי שלנו'][mz]}.`);
  if(O.tac.line===2)n.push('ההגנה שלהם עומדת גבוה. יש שטח מאחוריה.');else if(O.tac.line===0)n.push('הם מצטופפים מאחור. אין שטח מאחורי ההגנה.');
  if(O.st.hr>T.st.hr+3)n.push('הם חוטפים לנו כדורים קרוב לשער שלנו. כדאי למסור ארוך יותר.');
  const ti=T.p.filter(p=>!p.off&&p.en<66).sort((a,b)=>a.en-b.en)[0];if(ti)n.push(`${ti.d.name} עייף. כדאי לחשוב על חילוף.`);const ye=T.p.filter(p=>p.yel&&!p.off);if(ye.length)n.push(`${ye.slice(0,2).map(p=>p.d.name).join(' ו')} עם כרטיס צהוב.`);
  return{sc:[this.score[t],this.score[1-t]],notes:n.slice(0,4),pos,sh:[T.st.sh,O.st.sh],sot:[T.st.sot,O.st.sot],xg:[+T.st.xg.toFixed(1),+O.st.xg.toFixed(1)],opp:styleOf(O.tac),line:ol,left:{team:2-T.tkN,one:3-Object.keys(T.tkP).length,tac:T.tkT?0:1},
   P:T.p.map(p=>({id:p.d.id,n:p.d.name,num:p.d.num,role:p.slot.role,off:p.off,en:Math.round(p.en),yel:p.yel,rat:this.live(p),pers:persOf(p.d.id),g:p.st.g,as:p.st.as,said:!!T.tkP[p.d.id],md:Math.round((p.tm||0)*1000)}))}}
 react(p,v){const psy=this.T[p.team].psy;if(v<0&&psy)v*=.6;v=clamp(v,-1,1);p.tm=clamp((p.tm||0)+v*.02,-.035,.04);const k=v>.62?'up2':v>.2?'up':v>-.2?'no':v>-.6?'dn':'dn2',l=SAY[k];return{id:p.d.id,v:Math.round(v*100)/100,k,x:l[Math.floor(this.r()*l.length)]}}
 talk(t,c){const T=this.T[t],x=this.ctx(t),P=T.p.filter(p=>!p.off);
  if(c.pid!=null){const p=P.find(p=>p.d.id===+c.pid),k=c.id;if(!p||!ONE[k])return'?';if(T.tkP[p.d.id])return`כבר דיברת עם ${p.d.name}`;if(Object.keys(T.tkP).length>=3)return'יש זמן לדבר אישית רק עם שלושה שחקנים';T.tkP[p.d.id]=k;
   const q=this.live(p),pe=persOf(p.d.id);let v=k==='praise'?(q>=6.9?.9:q>=6.3?.25:-.35):k==='back'?(q<6.3?.85:.3):k==='push'?(q<6.6?.45:-.2):k==='calm'?(p.yel?.8:.3):q<6.1?.4:-.8;
   if(pe==='shy')v+=k==='angry'?-1:k==='push'?-.45:k==='back'||k==='praise'?.15:0;if(pe==='hot'&&k==='angry')v+=this.r()<.5?.6:-.5;if(pe==='pro'&&k==='push')v+=.45;if(pe==='lead')v+=.15;if(pe==='cool')v*=.5;return{react:[this.react(p,(v+this.g(.12))*1.35)]}}
  if(TACT[c.id]){if(T.tkT)return'כבר נתת הוראה למחצית השנייה';T.tkT=c.id;T.ins[c.id]=1;const op=this.T[1-t].tac,ok=c.id==='run'?op.line===2?1:op.line===0?-1:0:0;return{react:P.map(p=>this.react(p,.25+ok*.35+(persOf(p.d.id)==='pro'?.25:0)+this.g(.12)))}}
  const q=TEAM[c.id];if(!q)return'?';if(T.tkN>=2)return'כבר דיברת מספיק. עכשיו הם צריכים לנשום';const prev=T.tkL;T.tkN++;T.tkL=q.g;const flip=prev&&(prev==='good'&&q.g==='bad'||prev==='bad'&&q.g==='good')?.35:0,half=prev?.7:1,b=q.f(x);
  return{react:P.map(p=>{const pe=persOf(p.d.id);let v=b;if(q.g==='bad'){if(pe==='shy')v-=.7;if(pe==='hot')v+=this.r()<.55?.45:-.45;if(pe==='lead')v+=.2}else if(q.g==='good'){if(pe==='shy')v+=.15}else if(pe==='pro')v+=.25;if(pe==='cool')v*=.5;if(pe==='lead'&&v>0)v+=.15;return this.react(p,(v-flip)*half+this.g(.14))})}}
 // קבוצת מחשב מדברת לבד
 aiTalk(t){const x=this.ctx(t),k=Object.keys(TEAM).sort((a,b)=>TEAM[b].f(x)-TEAM[a].f(x))[Math.floor(this.r()*2)];this.talk(t,{id:k})}
}
