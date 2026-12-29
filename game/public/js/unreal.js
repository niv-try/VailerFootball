// הקישור ל-Unreal: הדף ממשיך לחשב הכול (תנועות, מצלמות, שופטים, הילוך חוזר), ו-Unreal רק מצייר.
// בתחילת משחק נשלחת הסצנה, ואחר כך בכל תמונה רק מה שזז. הפרוטוקול מתועד ב-unreal/PROTOCOL.md
import*as T from'../vendor/three.module.js';
const enc=new TextEncoder(),OP={json:1,frame:2,room:3};
const pack=(o,...bufs)=>{const j=enc.encode(JSON.stringify(o)),pad=(4-(5+j.length)%4)%4,n=5+j.length+pad+bufs.reduce((s,b)=>s+b.byteLength,0),u=new Uint8Array(n);u[0]=OP.json;new DataView(u.buffer).setUint32(1,j.length+pad,true);u.set(j,5);u.fill(32,5+j.length,5+j.length+pad);let p=5+j.length+pad;for(const b of bufs){u.set(new Uint8Array(b.buffer,b.byteOffset,b.byteLength),p);p+=b.byteLength}return u};
class Link{
 constructor(){this.ws=null;this.up=false;this.stats=null;this.on=localStorage.vfEngine!=='web';this.v=null;const q=+(localStorage.vfUq??3);this.q=[0,1,2,3].includes(q)?q:3}
 // רמת הגרפיקה: 3 הכי יפה, 0 הכי קלה. נשלחת מיד, וגם בתחילת כל משחק
 level(n){this.q=n;localStorage.vfUq=n;this.json({k:'quality',v:n})}
 get has(){return!!globalThis.vailer?.unreal}
 async open(){if(!this.has||this.ws||this.wait)return;this.wait=1;const r=await globalThis.vailer.unreal('start').catch(()=>null);this.wait=0;const c=r?.ok;if(!c?.port){this.err=r?.err||'Unreal לא נפתח';return}this.err='';
  const w=this.ws=new WebSocket(`ws://127.0.0.1:${c.port}/?t=${c.token}`);w.binaryType='arraybuffer';w.onmessage=e=>{let m;try{m=JSON.parse(e.data)}catch{return}if(m.k==='up'){const was=this.up;this.up=!!m.on;if(this.up&&!was&&this.v){this.v.uer=null;if(this.v.room)this.v.room.ue=null}if(!this.up)this.drawn=false}if(m.k==='ready'){if(m.room){if(this.v?.room?.ue)this.v.room.ue.ok=true}else this.drawn=true}if(m.k==='stats')this.stats=m};w.onclose=()=>{this.ws=null;this.up=this.drawn=false;if(this.v&&!this.dead)setTimeout(()=>this.open(),1500)}}
 send(b){if(this.ws?.readyState===1)this.ws.send(b)}
 json(o,...b){this.send(pack(o,...b))}
 // האם Unreal הוא זה שמצייר עכשיו את המגרש
 use(v){return this.on&&this.up&&this.ws?.readyState===1}
 set(on){this.on=on;localStorage.vfEngine=on?'unreal':'web';if(on){this.open();this.again(this.v)}}
 attach(v){this.v=v;v.uer=null;if(this.on)this.open()}
 detach(v){if(this.v!==v)return;this.v=null;this.drawn=false;this.json({k:'end'});this.look(v,false)}
 look(v,on){if(v.ueOn===on)return;v.ueOn=on;document.body.classList.toggle('ue',on);this.json({k:'show',on});globalThis.vailer?.unreal?.('show',on)}
 // נקרא במקום הציור הרגיל. מחזיר true כשאין צורך לצייר ב-WebGL
 // מסך הטעינה נשאר עד ש-Unreal באמת מצייר, כדי שלא תופיע קודם הגרפיקה הרגילה. אם הוא לא נפתח, ממשיכים בלעדיו
 cover(el){return this.on&&this.has&&!this.err?{el,t:performance.now()}:(el?.remove(),null)}
 // כש-Unreal נעצר באמצע משחק או מופעל שוב: מסך קצר עד שהוא מצייר, במקום קפיצה לגרפיקה הרגילה ובחזרה
 again(v){if(!v||v.wt||v.room||v.o.test)return;const e=document.createElement('div');e.className='ldm';e.innerHTML='<b>חוזרים למגרש</b><i></i>';v.el.append(e);v.wt=this.cover(e)}
 draw(v){if(v.ueOn&&!v.wt&&this.on&&!(this.use(v)&&this.drawn))this.again(v);const w=v.wt;if(w){const n=performance.now(),ok=v.uer&&this.drawn;if(ok)w.ok??=n;if(ok?n-w.ok>1100:!this.on||this.err||n-w.t>25000){w.el.remove();v.wt=null}else if(!this.use(v))return true}
  const r=this.paint(v);return r||!!v.wt}
 paint(v){if(!this.use(v)){this.look(v,false);return false}if(!v.uer){this.drawn=false;v.uer=new Scene(v,this)}const r=v.uer;r.frame();if(!this.drawn){this.look(v,false);return false}this.look(v,true);return true}
 // חדר ההלבשה. עד שהוא מוכן ב-Unreal נשארת התמונה שכבר על המסך, ואם זה מתעכב מציירים אותו ב-WebGL. מחזיר true כשאין צורך לצייר
 room(v,R){if(!this.use(v)){R.ue=null;return false}const r=R.ue??=new Room(v,this,R);r.frame();if(r.ok){this.look(v,true);return true}return!!v.ueOn&&performance.now()-r.t0<4000}
 roomend(R){if(R.ue){R.ue=null;this.json({k:'roomend'})}}
 wet(v,on){if(v.uer)this.json({k:'rain',v:on?1:0})}
}
export const UE=new Link();
const F32=a=>a instanceof Float32Array?a:new Float32Array(a),rgb=c=>[c.r,c.g,c.b].map(x=>+x.toFixed(4));
class Scene{
 constructor(v,l,room){this.v=v;this.l=l;this.id=room?1e6:1;this.geo=new Map;this.tex=new Map;this.mat=new Map;this.obj=new Map;this.chr=new Map;this.nt=0;this.n=0;this.buf=new ArrayBuffer(1<<17);if(room)return;const mi=v.mi;
  l.json({k:'begin',q:l.q,night:!!mi.night,rain:mi.rain?1:0,sun:v.so,floods:v.fl.map(f=>f[1]),grass:mi.night?['#5f8a4b','#456b39']:['#618440','#456c32'],w:105,h:68,cap:mi.cap||30000});
  this.skip=new Set([v.shell,v.blades,v.blob,v.tf?.p]);v.s.updateMatrixWorld();this.scan();l.json({k:'ready'})}
 gid(g){let i=this.geo.get(g);if(i)return i;this.geo.set(g,i=this.id++);const a=g.attributes,n=a.position.count,ix=g.index?new Uint32Array(g.index.array):Uint32Array.from({length:n},(_,i)=>i);if(!a.normal)g.computeVertexNormals();this.l.json({k:'geo',id:i,n,ni:ix.length,uv:!!a.uv},F32(a.position.array),F32(g.attributes.normal.array),...(a.uv?[F32(a.uv.array)]:[]),ix);return i}
 // תמונות: נשלחות דחוסות, ורק פעם אחת לכל תמונה
 tid(t,o={}){if(!t)return 0;const im=t.image;if(!im||!im.width)return 0;let e=this.tex.get(im);if(!e){this.tex.set(im,e={id:this.id++,ver:-1,t,rep:t.wrapS===T.RepeatWrapping,a:o.a});this.upl(e)}if(!e.ts)e.ts=new Set;e.ts.add(t);return e.id}
 async upl(e){const im=e.t.image;e.ver=Math.max(...[...(e.ts||[e.t])].map(t=>t.version));let c=im;if(!(im instanceof HTMLCanvasElement)){c=document.createElement('canvas');c.width=im.width;c.height=im.height;c.getContext('2d').drawImage(im,0,0)}const b=await new Promise(r=>c.toBlob(r,e.a?'image/png':'image/jpeg',.93));if(b)this.l.json({k:'tex',id:e.id,w:c.width,h:c.height,f:e.a?'png':'jpg',rep:e.rep,srgb:true},new Uint8Array(await b.arrayBuffer()))}
 kind(o,m){const v=this.v;if(m.map&&m.map===v.gt)return'pitch';if(v.crowd?.includes(o))return'crowd';if(o.isInstancedMesh)return'flag';if(v.nets?.includes(o))return'net';if(m.isMeshBasicMaterial||m.isSpriteMaterial)return'unlit';return'std'}
 mdef(m,kind){const al=!!(m.transparent||m.alphaTest),t=m.userData.um?.()||m.map,d={kind,c:rgb(m.color||new T.Color(1,1,1)),map:this.tid(t,{a:al||kind==='crowd'}),r:m.roughness??.92,mt:m.metalness||0,at:m.alphaTest||0,op:m.opacity??1,ds:m.side===T.DoubleSide,bl:m.blending===T.AdditiveBlending?'add':m.alphaTest?'mask':m.transparent?'alpha':'opaque'};if(t)d.uv=[t.repeat.x,t.repeat.y,t.offset.x,t.offset.y];if(m.emissive&&m.emissive.getHex()){d.e=rgb(m.emissive);if(m.emissiveMap)d.ei=m.emissiveIntensity}if(this.v.adT?.includes(t))d.scroll=.006;return d}
 mid(m,kind){let e=this.mat.get(m);if(!e){this.mat.set(m,e={id:this.id++,kind,m});this.msend(e)}return e.id}
 msend(e){const m=e.m;e.map=m.map;e.hex=m.color?.getHex();e.op=m.opacity;this.l.json({k:'mat',id:e.id,...this.mdef(m,e.kind)})}
 inst(o){const n=o.instanceMatrix.count;return[new Float32Array(o.instanceMatrix.array.slice(0,n*16)),o.instanceColor?new Float32Array(o.instanceColor.array.slice(0,n*3)):new Float32Array(n*3).fill(1),o.geometry.attributes.aT?new Float32Array(o.geometry.attributes.aT.array.slice(0,n)):new Float32Array(n)]}
 // עוברים על הסצנה ומוסיפים מה שחדש
 scan(){const v=this.v,see=new Set,walk=o=>{if(this.skip.has(o)||o.isBone&&!o.children.length||o.renderOrder===-10)return;if(o.isSkinnedMesh)return;if((o.isMesh||o.isSprite)&&!o.isPoints){see.add(o);if(!this.obj.has(o))this.add(o)}for(const c of o.children)walk(c)};walk(v.s);for(const[o,e]of this.obj)if(!see.has(o)){this.obj.delete(o);this.l.json({k:'del',id:e.id})}
  const P=new Set([...v.P,...v.refs,...v.co,...v.staff,...v.med.l.map(m=>m.p),...(v.lv_||[]).map(w=>w.p)].filter(p=>p.dr&&p.root.parent));for(const p of P)if(!this.chr.has(p))this.char(p);for(const[p,e]of this.chr)if(!P.has(p)){this.chr.delete(p);this.l.json({k:'chardel',id:e.id})}}
 add(o){const m=[].concat(o.material)[0],kind=this.kind(o,m),e={id:this.id++,m:new Float32Array(16),vis:-1,op:-1,sp:!!o.isSprite,mt:this.mid(m,kind)};this.obj.set(o,e);o.updateWorldMatrix(true,false);this.mtx(o,e.m);const d={k:'mesh',id:e.id,geo:o.isSprite?0:this.gid(o.geometry),mat:e.mt,m:[...e.m].map(x=>+x.toFixed(5)),cast:!!o.castShadow||kind==='std',main:!!this.v.mainS?.includes(o),sprite:e.sp,top:o.isSprite&&m.depthTest===false};if(kind==='net')d.net=this.v.nets.indexOf(o);if(o.isInstancedMesh)this.l.json({...d,inst:o.instanceMatrix.count},...this.inst(o));else this.l.json(d)}
 mtx(o,out){if(!o.isSprite){out.set(o.matrixWorld.elements);return}const c=this.v.c,q=this.q_??=new T.Quaternion,p=this.p_??=new T.Vector3,s=this.s_??=new T.Vector3,x=this.x_??=new T.Vector3,M=this.M_??=new T.Matrix4;o.matrixWorld.decompose(p,q,s);if(o.material.sizeAttenuation===false){const k=-x.copy(p).applyMatrix4(c.matrixWorldInverse).z;s.multiplyScalar(Math.max(.01,k))}x.set((.5-o.center.x)*s.x,(.5-o.center.y)*s.y,0).applyQuaternion(c.quaternion);p.add(x);M.compose(p,c.quaternion,s);out.set(M.elements)}
 char(p){const e={id:this.id++};this.chr.set(p,e);const parts=p.dr.ms.map(m=>{const u=m.userData,k=u.kind,g=k==='kit'||k==='suit'?k:k==='hair'?`${u.hair}_${p.dr.v}`:`${k}_${p.dr.v}`,M=m.material,d={kind:/^skin/.test(k)?'skin':k==='hair'?'hair':k==='eyes'?'eye':/^brow/.test(k)?'brow':'cloth'};return{g,hd:/^(hair|eyes|brow)/.test(k)?1:0,cast:!!m.castShadow,mat:this.cmat(M,d.kind)}});this.l.json({k:'char',id:e.id,parts,far:this.v.staff.includes(p),role:this.v.refs.includes(p)?'ref':this.v.staff.includes(p)?'staff':this.v.co.includes(p)?'coach':p.who?.kit.suit?'suit':'player',who:p.who})}
 cmat(m,kind){let e=this.mat.get(m);if(!e){this.mat.set(m,e={id:this.id++,kind,m,ch:1});const u=m.userData,d=this.mdef(m,kind);if(u.ue){d.hair=rgb(u.ue.uH.value);d.beard=u.ue.uB.value;d.scalp=u.ue.uS.value}if(u.gl)d.glove=rgb(new T.Color(u.gl));this.l.json({k:'mat',id:e.id,...d})}return e.id}
 vis(o){while(o){if(!o.visible)return false;o=o.parent}return true}
 // תמונה אחת: מצלמה, כדור וקהל, ואז השחקנים והעצמים שזזו
 frame(){const v=this.v;if(++this.n%8===0)this.scan();if(this.n%6===0){for(const e of this.tex.values()){const t=Math.max(...[...e.ts].map(t=>t.version));if(t!==e.ver)this.upl(e)}for(const e of this.mat.values())if(!e.ch&&(e.map!==e.m.map||e.hex!==e.m.color?.getHex()))this.msend(e)}
  for(const w of v.lv_||[])if(!this.chr.has(w.p)&&w.p.dr)this.char(w.p);
  const need=64+this.chr.size*(24+16*28)+this.obj.size*76+256;if(this.buf.byteLength<need)this.buf=new ArrayBuffer(need*2);const D=new DataView(this.buf);let o=0;const f=x=>{D.setFloat32(o,x,true);o+=4},u32=x=>{D.setUint32(o,x,true);o+=4};
  D.setUint8(0,OP.frame);D.setUint8(1,v.lc==='coach'?1:0);o=4;D.setFloat64(o,performance.now(),true);o+=8;const c=v.c,q=c.quaternion,U=v.crowdU;for(const x of[c.position.x,c.position.y,c.position.z,q.x,q.y,q.z,q.w,c.fov,c.aspect,U.uT.value,U.uE2.value.x,U.uE2.value.y,U.uC.value.x,U.uC.value.y,U.uB.value.x,U.uB.value.y])f(x);
  const nb=v.nets?.map(n=>n.material.userData.u.value)||[];for(const i of[0,1])for(const k of'xyzw')f(nb[i]?.[k]||0);
  const nc=o;u32(0);let k=0;for(const[p,e]of this.chr){const R=p.root,on=R.visible&&!!R.parent,st=e.st&&!on;if(st)continue;k++;u32(e.id);u32((on?1:0)|(p.fpv?2:0));for(const x of[R.position.x,R.position.y,R.position.z,R.rotation.y,R.scale.x,R.scale.y,R.scale.z])f(x);const B=p.body;for(const b of[B,...p.sk.bones]){const P=b.position,q=b.quaternion;f(P.x);f(P.y);f(P.z);f(q.x);f(q.y);f(q.z);f(q.w)}e.st=!on}D.setUint32(nc,k,true);
  const no=o;u32(0);k=0;const M=this.t_??=new Float32Array(16);for(const[m,e]of this.obj){if(m.isInstancedMesh)continue;const vis=this.vis(m)?1:0,op=[].concat(m.material)[0].opacity;if(!vis&&e.vis===0)continue;this.mtx(m,M);let ch=vis!==e.vis||Math.abs(op-e.op)>.004;if(!ch)for(let i=0;i<16;i++)if(Math.abs(M[i]-e.m[i])>1e-4){ch=true;break}if(!ch)continue;e.m.set(M);e.vis=vis;e.op=op;k++;u32(e.id);f(vis?op:-1);for(let i=0;i<16;i++)f(M[i])}D.setUint32(no,k,true);
  this.l.send(new Uint8Array(this.buf,0,o))}
}
// חדר ההלבשה: נשלח פעם אחת, ואחר כך בכל תמונה רק המצלמה והאנשים. כל המספרים המזהים שלו מתחילים במיליון, והמגרש נשאר בזיכרון
class Room extends Scene{
 constructor(v,l,R){super(v,l,true);this.R=R;this.ok=false;this.t0=performance.now();this.ps=[];const P=this.P=[...R.P,R.ck,R.as];
  l.json({k:'room',q:l.q,...R.info});R.s.updateMatrixWorld();R.s.traverse(o=>{const k=o.isMesh&&!o.isSkinnedMesh&&o.material.userData.k;if(k&&k!=='skip')this.add(o)});
  P.forEach((p,i)=>l.json({k:'char',room:1,id:this.id+i,role:p===R.ck?'coach':p===R.as?'staff':'player',seat:p.S0?p.S0.map(x=>+x.toFixed(4)):null,who:p.who}));this.id0=this.id;Promise.all(this.ps).then(()=>R.ue===this&&l.json({k:'ready',room:1}))}
 kind(o,m){return m.userData.k}
 upl(e){const p=super.upl(e);this.ps.push(p);return p}
 add(o){const m=o.material,e=this.mid(m,m.userData.k);this.l.json({k:'mesh',room:1,id:this.id++,geo:this.gid(o.geometry),mat:e,m:o.matrixWorld.elements.map(x=>+x.toFixed(5)),cast:!!o.castShadow,...o.userData.ue})}
 // op 3: זמן, מצלמה, ולכל אדם: מקום, סיבוב, גודל, 5 הבעות, ולכל עצם מקום וסיבוב ביחס לשורש
 frame(){const P=this.P,nb=P[0].bones.length,n=56+P.length*(44+nb*28);if(this.buf.byteLength<n)this.buf=new ArrayBuffer(n);const D=new DataView(this.buf);let o=0;const f=x=>{D.setFloat32(o,x,true);o+=4},u=x=>{D.setUint32(o,x,true);o+=4};D.setUint8(0,OP.room);D.setUint8(1,this.R.snapd?1:0);o=4;D.setFloat64(o,performance.now(),true);o+=8;const c=this.R.c,q=c.quaternion;for(const x of[c.position.x,c.position.y,c.position.z,q.x,q.y,q.z,q.w,c.fov,c.aspect])f(x);u(P.length);u(nb);
  P.forEach((p,i)=>{const R=p.root;u(this.id0+i);for(const x of[R.position.x,R.position.y,R.position.z,R.rotation.y,p.S,...p.ex])f(x);const W=p.wb_??=p.bones.map(()=>[new T.Vector3,new T.Quaternion]);p.bones.forEach((b,j)=>{const a=p.h.par[j],[w,r]=W[j];w.copy(b.position);r.copy(b.quaternion);if(a>=0){w.applyQuaternion(W[a][1]).add(W[a][0]);r.premultiply(W[a][1])}for(const x of[w.x,w.y,w.z,r.x,r.y,r.z,r.w])f(x)})});this.l.send(new Uint8Array(this.buf,0,o))}
}
