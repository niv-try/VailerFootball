// Paints the far fans: Import/Stadium/cards/shape.png and cloth.png from fan_0..9.json (fans.py -VFCards), and boxes.json, the room each needs. Layout: see fancard in mats.py
import fs from'fs';import*as P from'../players/png.mjs';
const D='Import/Stadium/cards/',CW=64,CH=102.4,W=2048,H=1024,S=4,VW=16,A=new Float32Array(W*H*4),B=new Float32Array(W*H*4),boxes=[],pitch=8*Math.PI/180,cp=Math.cos(pitch),sp=Math.sin(pitch);
for(let f=0;f<10;f++){const F=JSON.parse(fs.readFileSync(D+`fan_${f}.json`));boxes.push([]);for(let po=0;po<2;po++){const v=po?F.b:F.a,key={},id=v.map(p=>{const k=p.map(x=>Math.round(x*4)).join();return key[k]??=Object.keys(key).length}),N=[];
 // smooth normals over welded points, one region apart from the next only by its colour
 for(const t of F.t){const[a,b,c]=t.map(i=>v[i]),u=b.map((x,i)=>x-a[i]),w=c.map((x,i)=>x-a[i]),n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];for(const i of t){const q=N[id[i]]??=[0,0,0];for(let k=0;k<3;k++)q[k]+=n[k]}}
 // which way do the triangles look? out of the body, whatever the winding
 let c=[0,0,0];for(const p of v)for(let k=0;k<3;k++)c[k]+=p[k]/v.length;let o=0;v.forEach((p,i)=>{const n=N[id[i]];if(n)o+=n.reduce((s,x,k)=>s+x*(p[k]-c[k]),0)});const sg=o<0?-1:1;for(const n of N)if(n){const l=Math.hypot(...n)||1;for(let k=0;k<3;k++)n[k]*=sg/l}
 let bx=[9,-9,9,-9];
 for(let y=0;y<VW;y++){const th=(y-7.5)*Math.PI/12,vx=Math.sin(th),vy=Math.cos(th),sw=CW*S,sh=Math.round(CH*S),Z=new Float32Array(sw*sh).fill(-1e9),R=new Int8Array(sw*sh).fill(-1),nr=new Float32Array(sw*sh*3),px=CW/1.5*S;
  const q=v.map((p,i)=>{const r=p[0]*vy-p[1]*vx,d=p[0]*vx+p[1]*vy,n=N[id[i]]??[0,0,1],nx=n[0]*vy-n[1]*vx,ny=n[0]*vx+n[1]*vy;return[(r/100+.75)*px,sh-(p[2]*cp-d*sp)/100*px,d*cp+p[2]*sp,nx,n[2],F.s[i],ny]});
  F.t.forEach((t,ti)=>{const[a,b,c]=t.map(i=>q[i]),ar=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);if(!ar)return;const x0=Math.max(0,Math.floor(Math.min(a[0],b[0],c[0]))),x1=Math.min(sw-1,Math.ceil(Math.max(a[0],b[0],c[0]))),y0=Math.max(0,Math.floor(Math.min(a[1],b[1],c[1]))),y1=Math.min(sh-1,Math.ceil(Math.max(a[1],b[1],c[1])));
   for(let j=y0;j<=y1;j++)for(let i=x0;i<=x1;i++){const X=i+.5,Y=j+.5,u=((b[0]-X)*(c[1]-Y)-(b[1]-Y)*(c[0]-X))/ar,w=((c[0]-X)*(a[1]-Y)-(c[1]-Y)*(a[0]-X))/ar,z=1-u-w;if(u<0||w<0||z<0)continue;const d=u*a[2]+w*b[2]+z*c[2],k=j*sw+i;if(d<=Z[k])continue;Z[k]=d;R[k]=F.r[ti];for(let e=0;e<3;e++)nr[k*3+e]=u*a[3+e]+w*b[3+e]+z*c[3+e]}});
  const cx=(y+po*VW)*CW,cy=f*CH;
  for(let j=0;j<sh;j++)for(let i=0;i<sw;i++){const k=j*sw+i,r=R[k];if(r<0)continue;const X=cx+Math.floor(i/S),Y=Math.min(H-1,Math.floor(cy+j/S)),e=(Y*W+X)*4,m=i/sw*1.5-.75,h=(sh-j)/sh*2.4;bx=[Math.min(bx[0],m),Math.max(bx[1],m),Math.min(bx[2],h),Math.max(bx[3],h)];
   A[e]+=nr[k*3];A[e+1]+=nr[k*3+1];A[e+2]+=nr[k*3+2];A[e+3]++;const ch=r===1?0:r===3||r===4?1:r===0||r===2?2:r===5||r===7?3:-1;if(ch>=0)B[e+ch]++}}
 bx=[Math.max(-.75,bx[0]-.02),Math.min(.75,bx[1]+.02),0,Math.min(2.4,bx[3]+.02)];boxes[f].push(bx.map(x=>+x.toFixed(3)))}}
const n=S*S,a=new Uint8Array(W*H*4),b=new Uint8Array(W*H*4),c8=x=>Math.max(0,Math.min(255,Math.round(x*255)));
// outside the figure the nearest colours go on, so that smaller pictures do not darken at the edge
const has=new Uint8Array(W*H);for(let i=0;i<W*H;i++){const k=A[i*4+3];if(!k)continue;has[i]=1;const e=i*4;a[e]=c8(A[e]/k*.5+.5);a[e+1]=c8(A[e+1]/k*.5+.5);a[e+2]=c8(A[e+2]/k);a[e+3]=c8(Math.min(1,k/n));for(let q=0;q<4;q++)b[e+q]=c8(B[e+q]/n)}
for(let r=0;r<3;r++){const h0=has.slice();for(let y=1;y<H-1;y++)for(let x=1;x<W-1;x++){const i=y*W+x;if(h0[i])continue;let s=[0,0,0],k=0;for(const j of[i-1,i+1,i-W,i+W])if(h0[j]){k++;for(let q=0;q<3;q++)s[q]+=a[j*4+q]}if(k){has[i]=1;for(let q=0;q<3;q++)a[i*4+q]=s[q]/k}}}
P.write(D+'shape.png',{w:W,h:H,p:a});P.write(D+'cloth.png',{w:W,h:H,p:b});fs.writeFileSync(D+'boxes.json',JSON.stringify(boxes));console.log(JSON.stringify(boxes));
const pv=new Uint8Array(W*H*4);for(let i=0;i<W*H;i++){const e=i*4,o=a[e+3]>107;for(let q=0;q<3;q++)pv[e+q]=o?Math.round(a[e+2]*(.35+.65*(b[e+q]/255))):70;pv[e+3]=255}P.write(D+'look.png',{w:W,h:H,p:pv});
