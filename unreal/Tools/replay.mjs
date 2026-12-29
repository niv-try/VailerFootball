// Plays a recorded match into the renderer, without the game: node replay.mjs day.rec [port] [seconds] ["console command@second" ...]
// Then start: UnrealEditor.exe VailerMatch.uproject -game -windowed -ResX=1920 -ResY=1080 -VFPort=<port> -VFToken=t
import fs from'fs';import net from'net';
const[,,file,port='39000',secs='60',...cmds]=process.argv,b=fs.readFileSync(file),scene=[],frames=[];
for(let o=0;o+4<=b.length;){const n=b.readUInt32LE(o),m=b.subarray(o,o+4+n);o+=4+n;if(m[4]===2)frames.push(Buffer.from(m));else{const j=JSON.parse(m.subarray(9,9+m.readUInt32LE(5)));if(!['end','win','show'].includes(j.k))scene.push(m)}}
const T=f=>f.readDoubleLE(8),base=T(frames[0]),len=T(frames.at(-1))-base+30;console.log(`${scene.length} scene messages, ${frames.length} frames, ${(len/1000).toFixed(1)}s`);
const srv=net.createServer(s=>{s.setNoDelay(true);s.on('error',()=>{});let went=0;s.on('data',d=>{const x=d.toString('utf8').replace(/[^\x20-\x7e]+/g,' ');if(!/hello/.test(x))console.log(x.trim());if(went++)return;for(const m of scene)s.write(m);
  const js=o=>{const j=Buffer.from(JSON.stringify(o)),h=Buffer.alloc(9);h.writeUInt32LE(5+j.length);h[4]=1;h.writeUInt32LE(j.length,5);s.write(Buffer.concat([h,j]))};js({k:'exec',cmd:'t.MaxFPS 0'});for(const c of cmds){const i=c.lastIndexOf('@');setTimeout(()=>js({k:'exec',cmd:c.slice(0,i)}),1000*+c.slice(i+1))}
  const t0=performance.now();let i=0,lap=0;const iv=setInterval(()=>{const t=performance.now()-t0;while(lap*len+T(frames[i])-base<=t){const f=Buffer.from(frames[i]);f.writeDoubleLE(lap*len+T(frames[i])-base,8);s.write(f);if(++i===frames.length){i=0;lap++}}},2);setTimeout(()=>{clearInterval(iv);js({k:'quit'});setTimeout(()=>process.exit(),800)},1000*+secs)})});
srv.listen(+port,'127.0.0.1',()=>console.log('waiting on '+port));
