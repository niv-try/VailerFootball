// עזרי ממשק משותפים
import{COMP,LG,LKEY}from'./shared.js';export{COMP,LG,LKEY};
export const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
export const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const S={st:null,cl:{},chat:[],page:'home',arg:null};
export const club=id=>S.cl[id]||{he:id?'?':'שחקן חופשי',c1:'#777777',c2:'#ffffff',ab:'—',id:0};
export const nm=p=>p.he||p.n;
export const num=x=>`<span class="num">${x}</span>`;
export const money=n=>{const a=Math.abs(n),s=n<0?'-':'';return num(s+'£'+(a>=1e6?(a/1e6).toFixed(a>=1e8||a%1e6===0?0:1)+'M':a>=1e3?Math.round(a/1e3)+'K':a))};
const MON=['ינואר','פברואר','מרץ','אפריל','מאי','יוני','יולי','אוגוסט','ספטמבר','אוקטובר','נובמבר','דצמבר'],DW=['ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
export const dt=(d,l)=>{const x=new Date(d+'T12:00:00Z');return l?`יום ${DW[x.getUTCDay()]}, ${x.getUTCDate()} ב${MON[x.getUTCMonth()]} ${x.getUTCFullYear()}`:`${x.getUTCDate()}.${x.getUTCMonth()+1}`};
export const dow=d=>DW[new Date(d+'T12:00:00Z').getUTCDay()],mon=d=>{const x=new Date(d+'T12:00:00Z');return`${x.getUTCDate()} ב${MON[x.getUTCMonth()]} ${x.getUTCFullYear()}`};
export const rd=f=>typeof f.rd==='number'?(f.comp==='CL'?`מחזור ${f.rd}`:`מחזור ${f.rd}`):f.rd+(f.leg?` · משחק ${f.leg===1?'ראשון':'שני'}`:'');
const lum=h=>{const n=parseInt(h.slice(1),16);return .3*(n>>16)+.59*(n>>8&255)+.11*(n&255)};
// סמל המועדון. עד שהתמונה יורדת, או אם אין אינטרנט, מוצג סמל פשוט בצבעי המועדון
const IMG=new Map();
export const crestImg=id=>IMG.get(id)?.img||null;
export function loadCrest(id){let e=IMG.get(id);if(e&&(e.img||e.p))return e.p||Promise.resolve(e.img);if(e&&Date.now()<e.re)return Promise.resolve(null);e={};IMG.set(id,e);return e.p=new Promise(ok=>{const i=new Image();i.onload=()=>{e.img=i;e.p=null;for(const x of document.querySelectorAll(`svg.crest[data-cr="${id}"]`))x.outerHTML=real(id,+x.getAttribute('width'));ok(i)};i.onerror=()=>{e.p=null;e.re=Date.now()+3e5;ok(null)};i.src=`crest/${id}.png`})}
const real=(id,s)=>`<img class="crest" src="crest/${id}.png" width="${s}" height="${s}" alt="" draggable="false">`;
export function crest(id,s=30){if(crestImg(id))return real(id,s);loadCrest(id);return mark(id,s)}
function mark(id,s){const c=club(id),a=c.c1,b=Math.abs(lum(c.c1)-lum(c.c2))<38?(lum(c.c1)>130?'#15181d':'#f4f1e6'):c.c2,u='c'+id+'_'+s,h=(id*7+(id>>3))%6,shape=['M8 6h48v28c0 14-11 21-24 26C19 55 8 48 8 34z','M32 4l25 8v22c0 13-12 21-25 26C19 55 7 47 7 34V12z','M32 4a28 28 0 1 1 0 56a28 28 0 1 1 0-56z'][id%3];
 const pt=[`<path d="M24 0h16v64H24z" fill="${b}"/>`,`<path d="M0 0h32v64H0z" fill="${b}"/>`,`<path d="M0 12L64 46v14L0 26z" fill="${b}"/>`,`<path d="M0 22h64v20H0z" fill="${b}"/>`,`<path d="M12 0h8v64h-8zM28 0h8v64h-8zM44 0h8v64h-8z" fill="${b}"/>`,`<path d="M0 0h64L32 34z" fill="${b}"/>`][h];const ab=esc((c.ab||'').slice(0,3));
 return`<svg class="crest" data-cr="${id}" width="${s}" height="${s}" viewBox="0 0 64 64" aria-hidden="true"><clipPath id="${u}"><path d="${shape}"/></clipPath><g clip-path="url(#${u})"><path d="M0 0h64v64H0z" fill="${a}"/>${pt}${s>=26?`<path d="M4 23h56v18H4z" fill="${lum(a)<130?a:'#14181c'}"/><text x="32" y="37.4" text-anchor="middle" font-family="NotoH,Rubik,Arial" font-weight="700" font-size="15" fill="#fff" direction="ltr">${ab}</text>`:''}</g><path d="${shape}" fill="none" stroke="#f3f0e4" stroke-width="2.5"/></svg>`}
export const cn=(id,s=22)=>`<span class="row" style="gap:8px;display:inline-flex">${crest(id,s)}<span>${esc(club(id).he)}</span></span>`;
export const ovc=v=>v>=88?'#ffd84d':v>=82?'#8ee07d':v>=76?'#6ed0a8':v>=70?'#7fc4cf':v>=62?'#b3bdb6':'#8f9a94';
// גוון קריא על רקע בהיר, למספרים שעומדים לבד
export const ovt=v=>v>=88?'#a06c00':v>=82?'#177a3c':v>=76?'#0f7458':v>=70?'#1d6a7e':v>=62?'#4c5762':'#77818b';
// צבע הדיו שקריא על צבע הקבוצה, וצבעי הממשק לפי המועדון
export const ink=h=>lum(h)>150?'#0f1318':'#ffffff';
const mixh=(a,b,t)=>'#'+[1,3,5].map(i=>Math.round(parseInt(a.slice(i,i+2),16)*(1-t)+parseInt(b.slice(i,i+2),16)*t).toString(16).padStart(2,'0')).join('');
// פס הצד בצבע המועדון, מאופק. צבע ההדגשה מוכהה עד שהוא קריא על הרקע הבהיר
export function theme(c){const R=document.documentElement.style,V=['--rail','--chalk','--club','--rk'];if(!c){for(const k of V)R.removeProperty(k);return}const ok=h=>lum(h)<232&&lum(h)>14,r=ok(c.c1)?c.c1:ok(c.c2)?c.c2:'#2b3442',a=mixh(r,'#39434b',lum(r)>120?.3:.2);let k=r,n=0;while(lum(k)>98&&n++<14)k=mixh(k,'#000000',.12);[a,lum(a)>125?'#171c22':'#e9eeec',k,a].forEach((v,i)=>R.setProperty(V[i],v))}
export const ov=v=>`<span class="ov" style="background:${ovc(v)}">${v}</span>`;
export const pct=(v,w)=>`<div class="bar" ${w?`style="width:${w}px"`:''} title="${v}%"><i style="width:${v}%;background:${v>=80?'var(--ok)':v>=65?'var(--wn)':'var(--bad)'}"></i></div>`;
export const fm=f=>`<span class="fm">${(f||[]).map(x=>`<b class="${x}">${{W:'נ',D:'ת',L:'ה'}[x]}</b>`).join('')}</span>`;
export const stars=p=>{const v=Math.max(.5,Math.min(5,Math.round((p-50)/8.6*2)/2));return`<span class="stars" title="פוטנציאל">${'★'.repeat(Math.floor(v))}${v%1?'⯨':''}</span>`};
export function toast(x){if($$('#toasts div').some(o=>o.textContent===x))return;const d=document.createElement('div');d.textContent=x;$('#toasts').append(d);setTimeout(()=>d.remove(),3400)}
let lastF;export function modal(h,cls=''){if(!$('#modal').firstChild)lastF=document.activeElement;$('#modal').innerHTML=`<div class="mod ${cls}" role="dialog" aria-modal="true">${h}</div>`;const m=$('#modal .mod');$$('[data-x]',m).forEach(b=>b.onclick=close);(m.querySelector('input,button:not([data-x])')||m.querySelector('button'))?.focus({preventScroll:true});return m}
export function close(){$('#modal').innerHTML='';lastF?.focus?.()}
$('#modal').addEventListener('pointerdown',e=>{if(e.target.id==='modal')close()});addEventListener('keydown',e=>{if(e.key==='Escape')close()});
export const mh=(t,extra='')=>`<div class="row" style="margin-bottom:14px"><h2>${t}</h2>${extra}<span class="sp"></span><button class="x" data-x aria-label="סגירה">✕</button></div>`;
// ---- חיבור לשרת
let ws,n=0,W={};export const on={},up=()=>ws?.readyState===1;
export function rpc(k,a){return new Promise((ok,no)=>{if(ws?.readyState!==1)return no(Error('אין חיבור לשרת'));const id=++n;W[id]=[ok,no];ws.send(JSON.stringify({id,k,a}))})}
// הודעה בלי תשובה, לדברים שקורים הרבה פעמים בשנייה
export const tell=(k,a)=>{if(ws?.readyState===1&&ws.bufferedAmount<20000)ws.send(JSON.stringify({k,a}))};
export async function call(k,a){try{const r=await rpc(k,a);if(r?.err){toast(r.err);return null}return r}catch(e){toast(e.message);return null}}
// בתוכנה למחשב אפשר להצטרף לשרת של חבר: הדפים מקומיים, והחיבור הולך אליו
export const HOST=(()=>{const h=new URLSearchParams(location.search).get('host');try{return h&&/^localhost$/.test(location.hostname)?new URL(h).origin:null}catch{return null}})();
export function connect(){return new Promise((ok,no)=>{ws=new WebSocket(HOST?HOST.replace(/^http/,'ws'):(location.protocol==='https:'?'wss://':'ws://')+location.host);ws.onopen=()=>ok();ws.onerror=()=>no(Error('לא הצלחתי להתחבר לשרת'));ws.onclose=()=>{for(const k in W)W[k][1](Error('החיבור נותק'));W={};on.closed?.()};ws.onmessage=e=>{const o=JSON.parse(e.data);if(o.t==='r'){const w=W[o.id];delete W[o.id];if(w)o.e?w[1](Error(o.e)):w[0](o.d)}else on[o.t]?.(o)}})}
