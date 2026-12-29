// גשר ל-Unreal: הדף מדבר ב-WebSocket, ו-Unreal ב-TCP מקומי עם אורך לפני כל הודעה. כאן גם מפעילים וסוגרים את Unreal
const{spawn}=require('child_process'),fs=require('fs'),path=require('path'),net=require('net'),crypto=require('crypto'),{WebSocketServer}=require('ws');
class Unreal{
 constructor(o){this.o=o;this.page=null;this.ue=null;this.shown=false;this.token=crypto.randomBytes(12).toString('hex');this.scene=[];this.tries=0}
 // איפה Unreal: משחק ארוז ליד התוכנה, או פרויקט שמריצים דרך העורך
 find(){const c=this.o.config(),R=this.o.root,cand=[c.exe,path.join(R,'unreal','VailerMatch.exe')].filter(Boolean).find(f=>fs.existsSync(f));if(cand)return{exe:cand,args:[]};if(c.editor&&c.project&&fs.existsSync(c.editor)&&fs.existsSync(c.project))return{exe:c.editor,args:[c.project,'-game']};return null}
 async start(){if(!this.wss)await this.listen();if(!this.proc&&!this.ue&&process.env.VF_UE!=='none'){const f=this.find();if(!f)throw Error('Unreal עוד לא מחובר למשחק הזה');this.run(f)}return{port:this.wp,token:this.token}}
 run(f){const b=this.o.bounds();this.log(`run ${f.exe}`);const p=this.proc=spawn(f.exe,[...f.args,'-windowed',`-ResX=${b.w}`,`-ResY=${b.h}`,`-WinX=${b.x}`,`-WinY=${b.y}`,'-nosplash','-nosound','-NoLoadingScreen','-unattended','-VFOverlay',`-VFPort=${this.tp}`,`-VFToken=${this.token}`],{stdio:'ignore',windowsHide:false});
  const t0=Date.now();p.on('error',e=>this.log('spawn '+e.message));p.on('exit',c=>{this.log('exit '+c);this.proc=null;if(!this.closed&&Date.now()-t0>20000&&this.tries++<3){const g=this.find();if(g)this.run(g)}})}
 log(x){try{this.o.log(x)}catch{}}
 async listen(){const ts=this.ts=net.createServer(s=>this.unreal(s));await new Promise((r,j)=>{ts.once('error',j);ts.listen(0,'127.0.0.1',r)});this.tp=ts.address().port;
  const w=this.wss=new WebSocketServer({host:'127.0.0.1',port:0,maxPayload:1<<28,perMessageDeflate:false,verifyClient:i=>{const u=new URL(i.req.url,'http://x');return u.searchParams.get('t')===this.token&&/^http:\/\/localhost:\d+$/.test(i.origin||'')}});await new Promise((r,j)=>{w.once('listening',r);w.once('error',j)});this.wp=w.address().port;w.on('connection',s=>this.client(s))}
 client(s){this.page?.close();this.page=s;this.tell({k:'up',on:!!this.ue});s.on('message',(d,bin)=>{if(bin)this.fwd(d)});s.on('close',()=>{if(this.page===s){this.page=null;this.show(false)}});s.on('error',()=>{})}
 tell(o){if(this.page?.readyState===1)this.page.send(JSON.stringify(o))}
 // אסור לדלג על הודעות, כי עצמים נשלחים רק כשהם זזים. אם Unreal נתקע לגמרי מנתקים, והסצנה נשלחת מחדש כשהוא חוזר
 fwd(d){const u=this.ue;if(!u)return;if(u.writableLength>2**27){u.destroy();return}const h=Buffer.allocUnsafe(4);h.writeUInt32LE(d.length);u.cork();u.write(h);u.write(d);u.uncork()}
 unreal(s){s.setNoDelay(true);let b=Buffer.alloc(0),ok=false;const die=()=>{if(this.ue===s){this.ue=null;this.shown=false;this.o.overlay(false);this.tell({k:'up',on:false})}};
  s.on('data',d=>{b=b.length?Buffer.concat([b,d]):d;for(;;){if(b.length<4)return;const n=b.readUInt32LE(0);if(n>1<<16)return s.destroy();if(b.length<4+n)return;let m;try{m=JSON.parse(b.subarray(4,4+n).toString())}catch{return s.destroy()}b=b.subarray(4+n);if(!ok){if(m.k!=='hello'||m.t!==this.token)return s.destroy();ok=true;this.ue?.destroy();this.ue=s;this.log('unreal connected');this.win();this.tell({k:'up',on:true});continue}this.tell(m)}});s.on('close',die);s.on('error',die)}
 raw(o){const j=Buffer.from(JSON.stringify(o)),n=Buffer.allocUnsafe(5);n[0]=1;n.writeUInt32LE(j.length,1);this.fwd(Buffer.concat([n,j]))}
 // Unreal יושב בדיוק מתחת לחלון שלנו, באותו גודל
 win(){const b=this.o.bounds();this.raw({k:'win',...b,on:this.shown})}
 show(on){if(on===this.shown)return;this.shown=on;this.o.overlay(on);this.win()}
 stop(){this.closed=true;this.raw({k:'quit'});const p=this.proc;if(p)setTimeout(()=>{try{p.kill()}catch{}},1500);this.wss?.close();this.ts?.close()}
}
module.exports={Unreal};
