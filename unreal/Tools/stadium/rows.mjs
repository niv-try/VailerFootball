import fs from'fs';const b=fs.readFileSync('Tools/night-who.rec'),geo={},ms=[];
for(let o=0;o+4<=b.length;){const n=b.readUInt32LE(o),m=b.subarray(o+4,o+4+n);o+=4+n;if(m[0]!==1)continue;const l=m.readUInt32LE(1),j=JSON.parse(m.subarray(5,5+l)),d=m.subarray(5+l);if(j.k==='geo'){j.P=Array.from({length:j.n},(_,i)=>[0,1,2].map(k=>d.readFloatLE((i*3+k)*4)));const s=j.n*(j.uv?32:24);j.I=Array.from({length:j.ni},(_,i)=>d.readUInt32LE(s+i*4));geo[j.id]=j}if(j.k==='mesh')ms.push({...j,d})}
const C=ms.find(m=>m.id===99),col={},rgb={},aw={0:0,1:0};for(let i=0;i<C.inst;i++){const x=C.d.readFloatLE((i*16+12)*4),k=Math.round((x+54.9)/.6);col[k]=(col[k]||0)+1;const c=[0,1,2].map(q=>C.d.readFloatLE((C.inst*16+i*3+q)*4).toFixed(3)).join(),a=C.d.readFloatLE((C.inst*19+i)*4);rgb[c+'/'+a]=(rgb[c+'/'+a]||0)+1}
console.log('columns',Object.keys(col).length,Array.from({length:185},(_,k)=>col[k]||0).join(' '));console.log(Object.entries(rgb).sort((a,b)=>b[1]-a[1]).slice(0,24).map(x=>x.join(' x')).join('\n'));
// step profile at the far stand
const g=geo[ms.find(m=>m.id===67).geo],s=new Set;g.P.forEach(v=>{if(v[2]>41&&Math.abs(v[0])<56.6)s.add(v[2].toFixed(2)+'/'+v[1].toFixed(2))});console.log([...s].sort((a,b)=>parseFloat(a)-parseFloat(b)).slice(0,90).join(' '));
const u=new Set;g.P.forEach(v=>{if(v[2]>41&&Math.abs(v[0])<56.6)u.add(v[0].toFixed(2))});console.log('x',[...u].join(' '));
const F=ms.filter(m=>m.id===117)[0];console.log('flags',Array.from({length:F.inst},(_,i)=>[12,13,14].map(k=>F.d.readFloatLE((i*16+k)*4).toFixed(1)).join()).join(' '));
