// The dressing room out of a recording: room.mjs port room.rec "name@frame,name@frame:px:py:pz:tx:ty:tz:fov" profileSeconds ["cmd" ...]. A camera after the frame replaces the recording's own.
import fs from'fs';import net from'net';import zlib from'zlib';
const[,,port,recs,views,prof,...pre]=process.argv;
let b=fs.readFileSync(recs.split(',')[0].replace(/\.rec$/,fs.existsSync(recs.split(',')[0])?'.rec':'.rec.gz'));if(b[0]===31&&b[1]===139)b=zlib.gunzipSync(b);
const msg=[],room=[];let F=[],first=null;let inR=false;const kinds={};
for(let o=0;o+4<=b.length;){const n=b.readUInt32LE(o),m=b.subarray(o,o+4+n);o+=4+n;if(m[4]===3){F.push(m);continue}if(m[4]===2){if(!first)first=m;continue}const j=JSON.parse(m.subarray(9,9+m.readUInt32LE(5)));if(j.k==='room')inR=true;if(j.k==='mat')kinds[j.id]=j;if(['end','roomend','win','show','quality'].includes(j.k))continue;(inR?room:msg).push([j,m])}
const PE=(process.env.PEOPLE??'').split(',').filter(Boolean).map(Number);if(PE.length){let k=0;for(let i=room.length-1,n=room.filter(([j])=>j.k==='char').length;i>=0;i--)if(room[i][0].k==='char'&&!PE.includes(--n))room.splice(i,1)}
const who=new Set(room.filter(([j])=>j.k==='char').map(([j])=>j.who.id)),FEW=!!process.env.FEW,keep=new Set;
for(const[j]of msg)if(j.k==='char'&&who.has(j.who?.id))for(const p of j.parts)keep.add(kinds[p.mat]?.map);
const js=(s,o)=>{const j=Buffer.from(JSON.stringify(o)),h=Buffer.alloc(9);h.writeUInt32LE(5+j.length);h[4]=1;h.writeUInt32LE(j.length,5);s.write(Buffer.concat([h,j]))},wait=ms=>new Promise(r=>setTimeout(r,ms));
const sub=(a,b)=>a.map((x,i)=>x-b[i]),N=a=>{const l=Math.hypot(...a);return a.map(x=>x/l)},X=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const look=(e,t)=>{const z=N(sub(e,t)),x=N(X([0,1,0],z)),y=X(z,x),m=[...x,...y,...z],T=m[0]+m[4]+m[8],w=Math.sqrt(Math.max(0,1+T))/2,g=(v,s)=>Math.sign(s||1)*Math.sqrt(Math.max(0,1+v))/2;return[g(m[0]-m[4]-m[8],m[5]-m[7]),g(-m[0]+m[4]-m[8],m[6]-m[2]),g(-m[0]-m[4]+m[8],m[1]-m[3]),w]};
const srv=net.createServer(async s=>{s.setNoDelay(true);s.on('error',()=>process.exit());srv.close();let ready;const wr=()=>new Promise(r=>ready=r);s.on('data',d=>{const x=d.toString('utf8');for(const m of x.matchAll(/\{"k":"ready"[^}]*\}/g)){console.log('GOT',m[0]);ready?.()}for(const m of x.matchAll(/\{"k":"stats"[^}]*\}/g))if(tag)console.log('STAT',tag,m[0])});let tag='';
 const ex=cmd=>js(s,{k:'exec',cmd});ex('t.MaxFPS 0');for(const c of pre)ex(c);js(s,{k:'quality',v:+(process.env.Q??(FEW?1:3))});
 const send=l=>{for(const[j,m]of l){if(FEW&&(['mesh','geo','mat'].includes(j.k)||j.k==='tex'&&!(process.env.BOTH&&keep.has(j.id))||j.k==='char'&&!(process.env.BOTH&&who.has(j.who?.id))))continue;s.write(m)}};
 if(FEW)for(const c of['VF.Stand 2','r.Streaming.PoolSize 350','r.VolumetricCloud 0','r.TSR.History.ScreenPercentage 100','r.ScreenPercentage 100','r.Shadow.MaxCSMResolution 512','r.Shadow.MaxResolution 1024'])ex(c);
 const t0=performance.now(),now=()=>performance.now()-t0+1000;let r=wr();send(msg);{const m=Buffer.from(first);m.writeDoubleLE(now(),8);s.write(m)}await r;for(let k=0,K=process.env.PRE?+process.env.PRE/16:40;k<K;k++){const m=Buffer.from(first);m.writeDoubleLE(now(),8);s.write(m);await wait(16)}
 r=wr();const ta=performance.now();for(const[,m]of room)s.write(m);await r;console.log('ROOM ready after',Math.round(performance.now()-ta),'ms');
 let hold=null,i=0,cam=null,cut=true;const emit=()=>{const m=Buffer.from(F[Math.min(i,F.length-1)]);m.writeDoubleLE(now(),8);if(cut){m[5]=1;cut=false}if(cam)cam.forEach((x,k)=>m.writeFloatLE(x,16+4*k));s.write(m);if(hold===null||i<hold)i++;else if(process.env.LIVE)i=hold};
 const iv=setInterval(emit,16.6);hold=0;await wait(+(process.env.SETTLE??3000));
 for(const v of views.split(',').filter(Boolean)){const[a,...c]=v.split(':'),[name,f]=a.split('@');i=Math.max(0,+f-30);hold=+f;cut=true;const q=c.map(Number);cam=q.length>6?[...q.slice(0,3),...look(q.slice(0,3),q.slice(3,6)),q[6]]:null;await wait(+(process.env.WAIT??2200));ex('Shot');console.log('SHOT','room',name);await wait(1300)}
 if(+prof){for(const f of(process.env.PF??'60,300,470,640').split(',')){i=+f;hold=null;cam=null;cut=true;await wait(700);tag='room-'+f;ex('csvprofile start');await wait(1000*prof);ex('csvprofile stop');tag='';await wait(1500)}}
 clearInterval(iv);if(process.env.BACK){js(s,{k:'roomend'});for(let k=0;k<120;k++){const m=Buffer.from(first);m.writeDoubleLE(now(),8);s.write(m);await wait(16)}ex('Shot');console.log('SHOT','room','back');await wait(1300)}
 js(s,{k:'quit'});setTimeout(()=>process.exit(),1500)});
srv.listen(+port,'127.0.0.1');
