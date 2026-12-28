// קולות הקהל: הקלטות אמיתיות של קהל (tools/crowd), בלי שירים. המיה, קהל דרוך, וכל יציע נשמע מהצד שלו
const clamp=(v,a,b)=>v<a?a:v>b?b:v,F=['calm','hot','home','away','goal1','goal2','ooh1','ooh2','ooh3','clap','hand1','hand2','hand3'];let raw=null;
const files=()=>raw??=Promise.all(F.map(async k=>{const r=await fetch(`snd/${k}.mp3`);if(!r.ok)throw Error('snd '+k);return[k,await r.arrayBuffer()]})).catch(e=>{raw=null;throw e});
export class Fans{
 // bearing(t): מאיפה נשמע היציע של הקבוצה, 1- עד 1
 constructor(snd,o){this.s=snd;this.o=o;this.b={};this.ex=.25;this.mood=[.2,.2];this.nx=performance.now()+9000;this.iv=setInterval(()=>this.tick(),150);this.load()}
 async load(){const a=this.s.ac;if(!a||this.wip||this.dead)return;this.wip=1;try{for(const[k,d]of await files())this.b[k]=await a.decodeAudioData(d.slice(0));if(!this.dead&&this.s.ac===a){this.L={calm:this.loop('calm'),hot:this.loop('hot'),home:this.loop('home',1),away:this.loop('away',1)}}}catch(e){console.warn('קולות הקהל לא נטענו',e.message);this.wip=0;this.rt=performance.now()+8000}}
 loop(k,pan){const a=this.s.ac,s=a.createBufferSource(),g=a.createGain(),b=this.b[k];s.buffer=b;s.loop=true;s.loopStart=.1;s.loopEnd=.1+{calm:40,hot:30,home:24,away:24}[k];g.gain.value=0;s.connect(g);let p=null;if(pan&&a.createStereoPanner){p=a.createStereoPanner();g.connect(p).connect(this.s.out)}else g.connect(this.s.out);s.start(0,.1+Math.random()*20);return{g:g.gain,p:p?.pan}}
 shot(k,v,pan=0,rate=1){const a=this.s.ac;if(!a||!this.s.on||!this.b[k]||this.hush)return;const s=a.createBufferSource(),g=a.createGain(),p=a.createStereoPanner?.();s.buffer=this.b[k];s.playbackRate.value=rate*(.97+Math.random()*.06);g.gain.value=v;s.connect(g);if(p){p.pan.value=clamp(pan,-.8,.8);g.connect(p).connect(this.s.out)}else g.connect(this.s.out);s.start()}
 side(t){return clamp(this.o.bearing?.(t)??0,-1,1)}
 // שער: היציע של הקבוצה שהבקיעה מתפוצץ, השני משתתק
 goal(t){this.shot('goal'+(1+(Math.random()*2|0)),t?.55:.95,this.side(t)*(t?.7:.25));this.dip=[performance.now()+9000,1-t]}
 ooh(v=.5,t=0){this.shot('ooh'+(1+(Math.random()*3|0)),v*(t?.6:1),this.side(t)*.4)}
 clap(v=.4,t=0){this.shot('clap',v*(t?.6:1),this.side(t)*.4)}
 // מחיאות הכפיים של המאמן עצמו
 hands(){for(let i=0;i<7;i++)setTimeout(()=>!this.dead&&this.shot('hand'+(1+i%3),.5),180+i*330)}
 tick(){const a=this.s.ac,n=performance.now();if(a&&!this.wip&&n>(this.rt||0))this.load();const L=this.L;if(!a||!L)return;const on=this.s.on?this.hush?.12:1:0,T=a.currentTime,e=clamp(this.ex,0,1.4),set=(x,v,k)=>x.g.setTargetAtTime(v*on,T,k);
  set(L.calm,.62+.15*Math.min(1,e),.6);set(L.hot,clamp((e-.22)*.95,0,.85),e>(this.pe||0)?.35:1.1);this.pe=e;
  for(const t of[0,1]){const x=L[t?'away':'home'];let m=clamp(this.mood[t],0,1.5);if(this.dip&&this.dip[1]===t&&n<this.dip[0])m=-1;set(x,m<0?.02:(t?.13:.2)+m*(t?.3:.42),.7);x.p?.setTargetAtTime(this.side(t)*(t?.85:.3),T,.2)}
  if(n>this.nx){this.nx=n+16000+Math.random()*26000;if(e<.6)this.clap(.16+Math.random()*.14,Math.random()<.35?1:0)}}
 quiet(on){this.hush=on}
 end(){this.dead=true;clearInterval(this.iv)}}
