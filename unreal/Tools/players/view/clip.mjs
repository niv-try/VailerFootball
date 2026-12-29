// Sends a whole recording as fast as the renderer takes it, in the order it was made: clip.mjs port file.rec.gz [firstMs lastMs]. For -VFClip
import fs from'fs';import net from'net';import z from'zlib';
const[,,port,file,from=0,to=1e12]=process.argv;let b=fs.readFileSync(file);if(b[0]===0x1f&&b[1]===0x8b)b=z.gunzipSync(b);
const js=o=>{const j=Buffer.from(JSON.stringify(o)),h=Buffer.alloc(9);h.writeUInt32LE(5+j.length);h[4]=1;h.writeUInt32LE(j.length,5);return Buffer.concat([h,j])};
// SKIP="a-b,c-d" (ms): pictures in these spans go without being sent, their object moves are carried into the next one. For quick looks
const spans=(process.env.ONLY??'').split(',').filter(Boolean).map(s=>s.split('-').map(Number));let kept=[];
const moves=m=>{const o=116+484*m.readUInt32LE(112);return[o,m.readUInt32LE(o),m.subarray(o+4)]};
const out=[];let n=0;
for(let o=0;o+4<=b.length;){const l=b.readUInt32LE(o);let m=b.subarray(o,o+4+l);o+=4+l;
 if(m[4]===2){const t=m.readDoubleLE(8);if(t>to)break;if(spans.length&&n>4&&!spans.some(s=>t>=s[0]-1&&t<=s[1]+1)){const[,k,d]=moves(m);kept.push([k,d.subarray(0,72*k)]);continue}
  if(kept.length){const[at,k,d]=moves(m),h=Buffer.from(m.subarray(0,at+4));h.writeUInt32LE(k+kept.reduce((s,x)=>s+x[0],0),at);m=Buffer.concat([h,...kept.map(x=>x[1]),d]);m.writeUInt32LE(m.length-4);kept=[]}n++}
 else{const k=JSON.parse(m.subarray(9,9+m.readUInt32LE(5))).k;if(['end','win','show'].includes(k))continue}
 out.push(m)}
console.log(n+' pictures sent');
const srv=net.createServer(s=>{srv.close();s.setNoDelay(true);s.on('error',()=>process.exit());s.on('close',()=>process.exit());s.on('data',()=>{});for(const c of (process.env.PRECMD??'').split('|').filter(Boolean))s.write(js({k:'exec',cmd:c}));for(const m of out)s.write(m);s.write(js({k:'quit'}))});
srv.listen(+port,'127.0.0.1');
