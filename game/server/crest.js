// סמלי הקבוצות: לא באים עם המשחק. המחשב שלך מוריד כל סמל פעם אחת ממאגר ספורט ציבורי ושומר אותו בתיקייה crests.
// אפשר לשים שם קובץ משלך בשם <מספר הקבוצה>.png, והוא קודם לכול
import fs from'fs';import path from'path';
const MAX=1.5e6;
export const mime=b=>b.length<8?null:b.readUInt32BE(0)===0x89504e47?'image/png':b.toString('latin1',0,4)==='GIF8'?'image/gif':b.readUInt16BE(0)===0xffd8?'image/jpeg':b.toString('latin1',8,12)==='WEBP'?'image/webp':null;
export class Crests{
 constructor(dir,clubs,map,get=fetch){this.dir=dir;this.ids=new Set(clubs.map(c=>c.id));this.map=map;this.get=get;this.bad=new Map();this.wip=new Map();this.n=0;this.q=[];fs.mkdirSync(dir,{recursive:true})}
 url(id){const k=this.map[id];return k?`https://r2.thesportsdb.com/images/media/team/badge/${k}.png/medium`:`https://a.espncdn.com/i/teamlogos/soccer/500/${id}.png`}
 // מחזיר תמונה או null. עד 6 הורדות במקביל, וכישלון לא מנוסה שוב במשך חמש דקות
 async load(id){if(!this.ids.has(id))return null;const f=path.join(this.dir,id+'.png');try{return await fs.promises.readFile(f)}catch{}if(Date.now()<(this.bad.get(id)||0))return null;if(!this.wip.has(id))this.wip.set(id,this.fetch(id,f).finally(()=>this.wip.delete(id)));return this.wip.get(id)}
 async fetch(id,f){if(this.n>=6)await new Promise(r=>this.q.push(r));this.n++;try{const r=await this.get(this.url(id),{signal:AbortSignal.timeout(12000),redirect:'follow'});if(!r.ok)throw Error(r.status);const b=Buffer.from(await r.arrayBuffer());if(b.length>MAX||!mime(b))throw Error('לא תמונה');const t=f+'.'+process.pid+'.tmp';await fs.promises.writeFile(t,b);await fs.promises.rename(t,f);return b}catch(e){this.bad.set(id,Date.now()+3e5);console.error(`סמל ${id} לא ירד:`,e.message);return null}finally{this.n--;this.q.shift()?.()}}}
