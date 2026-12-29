// Lists what the stadium of a recording is made of: meshes with material, size and place.
import fs from'fs';
const b=fs.readFileSync(process.argv[2]),mats={},geos={},texs={},out=[];
for(let o=0;o+4<=b.length;){const n=b.readUInt32LE(o),m=b.subarray(o+4,o+4+n);o+=4+n;if(m[0]!==1)continue;const l=m.readUInt32LE(1),j=JSON.parse(m.subarray(5,5+l)),d=m.subarray(5+l);
if(j.k==='begin')console.log('begin',JSON.stringify(j));
if(j.k==='mat')mats[j.id]=j;
if(j.k==='tex'){let w=0,h=0;if(d[0]===0x89){w=d.readUInt32BE(16);h=d.readUInt32BE(20)}texs[j.id]={...j,w,h,len:d.length};if(process.argv[3]){fs.mkdirSync(process.argv[3],{recursive:true});fs.writeFileSync(`${process.argv[3]}/t${j.id}.${d[0]===0x89?'png':d[0]===0xff?'jpg':'webp'}`,d)}}
if(j.k==='geo'){const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];for(let i=0;i<j.n;i++)for(let k=0;k<3;k++){const v=d.readFloatLE((i*3+k)*4);lo[k]=Math.min(lo[k],v);hi[k]=Math.max(hi[k],v)}geos[j.id]={...j,lo,hi}}
if(j.k==='mesh')out.push({...j,d})}
const f=a=>a.map(x=>+x.toFixed(1)).join(',');
for(const j of out){const g=geos[j.geo],M=mats[j.mat]||{};const N=j.inst||1,lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9];if(g)for(let i=0;i<N;i++){const e=j.inst?Array.from({length:16},(_,k)=>j.d.readFloatLE((i*16+k)*4)):null;for(let c=0;c<8;c++){let p=[0,1,2].map(k=>(c>>k&1?g.hi:g.lo)[k]);for(const X of e?[e,j.m]:[j.m])p=[0,1,2].map(r=>X[r]*p[0]+X[4+r]*p[1]+X[8+r]*p[2]+X[12+r]);for(let k=0;k<3;k++){lo[k]=Math.min(lo[k],p[k]);hi[k]=Math.max(hi[k],p[k])}}}
const t=texs[M.map];console.log(`#${j.id} geo${j.geo}(${g?g.n+'v/'+g.ni/3+'t':'-'}) x${N} mat${j.mat}[${M.kind} ${M.bl} c=${M.c?f(M.c.map(x=>x*100)):''} e=${M.e?f(M.e):''} map=${M.map||''}${t?`:${t.w}x${t.h}`:''} uv=${M.uv||''} op=${M.op}] ${j.cast?'cast':''} ${f(lo)} .. ${f(hi)}${j.name?' '+j.name:''}`)}
console.log('keys',[...new Set(out.flatMap(j=>Object.keys(j)))].join(),[...new Set(Object.values(mats).flatMap(j=>Object.keys(j)))].join());
