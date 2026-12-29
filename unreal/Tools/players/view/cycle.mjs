// Match - room - match, CYCLES times at every level of LEVELS, in one launch: cycle.mjs port room.rec (studio.ps1 -Recs room, $env:SCRIPT='cycle.mjs'). One picture in the room and one back in the match each time.
import fs from'fs';import net from'net';import zlib from'zlib';
const[,,port,recs]=process.argv,f0=recs.split(',')[0];
let b=fs.readFileSync(fs.existsSync(f0)?f0:f0+'.gz');if(b[0]===31&&b[1]===139)b=zlib.gunzipSync(b);
const msg=[],room=[],F=[],M=[];let first=null,inR=false;
for(let o=0;o+4<=b.length;){const n=b.readUInt32LE(o),m=b.subarray(o,o+4+n);o+=4+n;if(m[4]===3){F.push(m);continue}if(m[4]===2){M.push(m);first??=m;continue}const j=JSON.parse(m.subarray(9,9+m.readUInt32LE(5)));if(j.k==='room')inR=true;if(['end','roomend','win','show','quality'].includes(j.k))continue;(inR?room:msg).push(m)}
const js=(s,o)=>{const j=Buffer.from(JSON.stringify(o)),h=Buffer.alloc(9);h.writeUInt32LE(5+j.length);h[4]=1;h.writeUInt32LE(j.length,5);s.write(Buffer.concat([h,j]))},wait=ms=>new Promise(r=>setTimeout(r,ms));
const srv=net.createServer(async s=>{s.setNoDelay(true);s.on('error',()=>process.exit());srv.close();let ready,tag='start';
 s.on('data',d=>{const x=d.toString('utf8');if(/"k":"ready"/.test(x))ready?.();for(const m of x.matchAll(/\{"k":"stats"[^}]*\}/g))console.log('ST',tag,m[0])});
 const wr=()=>new Promise((r,j)=>{ready=r;setTimeout(()=>j(Error('no ready in 60 s, '+tag)),60000).unref()}),t0=performance.now(),now=()=>performance.now()-t0+1000;
 let mode='match',i=0,k=0,cut=false;const emit=()=>{const m=Buffer.from(mode!=='room'?M[Math.min(k++,M.length-1)]:F[i++%F.length]);m.writeDoubleLE(now(),8);if(cut&&mode==='room'){m[5]=1;cut=false}s.write(m)};
 js(s,{k:'exec',cmd:'t.MaxFPS 0'});js(s,{k:'quality',v:+process.env.LEVELS?.split(',')[0]||0});let r=wr();for(const m of msg)s.write(m);emit();const iv=setInterval(emit,16.6);await r;await wait(4000);js(s,{k:'exec',cmd:'Shot'});console.log('SHOT','start','match');await wait(1200);
 try{for(const q of(process.env.LEVELS??'0,1,2,3').split(',')){js(s,{k:'quality',v:+q});await wait(3000);for(let c=1;c<=+(process.env.CYCLES??2);c++){tag=`q${q}c${c}`;r=wr();const a=performance.now();mode='wait';for(const m of room)s.write(m);await r;console.log('ROOM',tag,Math.round(performance.now()-a),'ms');mode='room';i=0;cut=true;await wait(3000);js(s,{k:'exec',cmd:'Shot'});console.log('SHOT',tag,'room');await wait(1200);tag+='back';mode='match';js(s,{k:'roomend'});await wait(1500);if(process.env.GC)js(s,{k:'exec',cmd:'obj gc'});await wait(1500);js(s,{k:'exec',cmd:'Shot'});console.log('SHOT',tag,'match');await wait(1200)}}}catch(e){console.log('FAILED',e.message)}
 clearInterval(iv);js(s,{k:'quit'});setTimeout(()=>process.exit(),1500)});
srv.listen(+port,'127.0.0.1');
