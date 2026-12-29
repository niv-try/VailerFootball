// crop.mjs in.png out.png x y w h scale
import*as P from'../png.mjs';const[,,i,o,x,y,w,h,s]=process.argv,a=P.read(i),k=+s||1,W=Math.round(w*k),H=Math.round(h*k),p=new Uint8Array(W*H*4);for(let j=0;j<H;j++)for(let q=0;q<W;q++){const u=Math.min(a.w-1,+x+Math.floor(q/k)),v=Math.min(a.h-1,+y+Math.floor(j/k)),d=(j*W+q)*4,e=(v*a.w+u)*4;for(let c=0;c<4;c++)p[d+c]=a.p[e+c]}P.write(o,{w:W,h:H,p});
