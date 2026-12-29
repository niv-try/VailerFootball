// Packs the baked groom masks into three RGBA textures in the face layout: T_Brow (4 brow shapes), T_Beard (light, heavy, goatee), T_Scalp (buzz, coils, waves, fade)
import fs from'fs';import*as P from'./png.mjs';const d=process.argv[2],S=1024,g=n=>P.resize(P.read(`${d}/m/${n}.png`),S);
const lum=n=>{const a=g(n),o=new Float32Array(S*S);let al=0;for(let i=0;i<S*S;i++)al+=a.p[i*4+3]<250?1:0;const useA=al>S*S*.02;for(let i=0;i<S*S;i++)o[i]=useA?a.p[i*4+3]:a.p[i*4];console.log(n,useA?'alpha':'red','mean',(o.reduce((s,x)=>s+x,0)/S/S).toFixed(1),'max',Math.max(...o.subarray(0,1e5)));return o};
const max=(...a)=>{const o=lum(a[0]);for(const n of a.slice(1)){const q=lum(n);for(let i=0;i<o.length;i++)o[i]=Math.max(o[i],q[i])}return o};
const pack=(f,c)=>{const p=new Uint8Array(S*S*4);c.forEach((o,k)=>{for(let i=0;i<S*S;i++)p[i*4+k]=o[i]});P.write(`${d}/${f}.png`,{w:S,h:S,p});return p};
const A=[lum('Eyebrows_M_Natural'),lum('Eyebrows_M_Full'),lum('Eyebrows_M_SlightArch'),lum('Eyebrows_M_Thick')],B=[max('Beard_S_Stubble','Mustache_S_Stubble'),max('Beard_M_Stubble','Mustache_L_Stubble'),max('Goatee_S_ChinStrap','Mustache_M_Stubble'),new Float32Array(S*S)],C=[lum('Hair_S_BuzzCut'),lum('Hair_S_CoilBuzzCut'),lum('Hair_S_360Waves'),lum('Hair_S_CurlyFade')];
pack('T_Brow',A);pack('T_Beard',B);pack('T_Scalp',C);
const im=o=>{const p=new Uint8Array(S*S*4);for(let i=0;i<S*S;i++){p[i*4]=p[i*4+1]=p[i*4+2]=o[i];p[i*4+3]=255}return{w:S,h:S,p}};P.sheet(d+'/masks.png',[...A,...B,...C].map(im),400,4);
