import*as P from'./png.mjs';const d=process.argv[2];
const a=P.read(d+'/Hair_S_SweptUp_CardsAtlas_Attribute.png'),b=P.read(d+'/Hair_S_SweptUp_RootUVSeedCoverage.png');console.log(a.w,b.w);
P.sheet(d+'/hairch.png',[0,1,2,3].map(k=>P.chan(a,k)).concat([0,1,2,3].map(k=>P.chan(b,k))),450,4);
const l1=P.resize(P.read(d+'/T_Head_LOD1_BC_VT.png'),1024),l3=P.resize(P.read(d+'/T_Head_LOD3_BC_VT.png'),1024),l5=P.read(d+'/T_Head_LOD5to7_BC_VT.png');
const df=(x,y,g)=>{const p=new Uint8Array(x.p.length);for(let i=0;i<p.length;i+=4){const q=Math.max(0,Math.min(255,128+g*(x.p[i]+x.p[i+1]+x.p[i+2]-y.p[i]-y.p[i+1]-y.p[i+2])/3));p[i]=p[i+1]=p[i+2]=q;p[i+3]=255}return{w:x.w,h:x.h,p}};
P.sheet(d+'/diff.png',[df(l3,l1,4),df(l5,l1,4),df(l5,l3,4)],600,3);
