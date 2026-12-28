// משתמשים: שם משתמש וסיסמה. הסיסמה לא נשמרת, רק טביעה שלה (scrypt עם מלח)
import crypto from'crypto';import fs from'fs';import path from'path';import{cleanLook}from'./coach.js';
const sha=t=>crypto.createHash('sha256').update(t).digest('hex'),key=u=>u.normalize('NFC').toLowerCase();
const clean=(s,n)=>String(s??'').replace(/[\u0000-\u001f<>]/g,'').replace(/\s+/g,' ').trim().slice(0,n);
export class Users{
 constructor(dir){this.f=path.join(dir,'users.json');this.u=fs.existsSync(this.f)?JSON.parse(fs.readFileSync(this.f,'utf8')):{};this.lock=new Map()}
 save(){const t=this.f+'.tmp';fs.writeFileSync(t,JSON.stringify(this.u));fs.renameSync(t,this.f)}
 view(u){return{id:u.id,user:u.user,name:u.name,look:u.look}}
 session(u){const t=crypto.randomBytes(24).toString('hex');u.tok=[sha(t),...(u.tok||[])].slice(0,6);this.save();return{tok:t,me:this.view(u)}}
 register(a){const user=clean(a.user,20),pw=String(a.pass??'');if(!/^[\p{L}\p{N}_.\- ]{2,20}$/u.test(user))throw Error('שם משתמש צריך להיות באורך 2 עד 20, אותיות ומספרים');if(pw.length<6)throw Error('הסיסמה צריכה להיות באורך 6 תווים לפחות');if(pw.length>100)throw Error('הסיסמה ארוכה מדי');const k='u:'+key(user);if(this.u[k])throw Error('שם המשתמש הזה כבר תפוס. בחר שם אחר');if(Object.keys(this.u).length>=500)throw Error('אין מקום למשתמשים חדשים');
  const salt=crypto.randomBytes(16).toString('hex');const u=this.u[k]={id:crypto.randomBytes(6).toString('hex'),user,name:user,look:null,salt,hash:crypto.scryptSync(pw,salt,32).toString('hex'),at:Date.now()};return this.session(u)}
 login(a){const k='u:'+key(clean(a.user,20)),l=this.lock.get(k)||{n:0,t:0};if(l.t>Date.now())throw Error('יותר מדי ניסיונות. נסה שוב בעוד דקה');const u=this.u[k],pw=String(a.pass??'').slice(0,100),h=crypto.scryptSync(pw,u?.salt||'x',32);if(!u||!crypto.timingSafeEqual(h,Buffer.from(u.hash,'hex'))){if(++l.n>=6){l.n=0;l.t=Date.now()+60000}if(this.lock.size>2000)this.lock.clear();this.lock.set(k,l);throw Error('שם המשתמש או הסיסמה לא נכונים')}this.lock.delete(k);return this.session(u)}
 auth(t){const h=sha(String(t||''));return Object.values(this.u).find(u=>u.tok?.includes(h))||null}
 logout(u,t){u.tok=(u.tok||[]).filter(x=>x!==sha(String(t||'')));this.save()}
 profile(u,a){const n=clean(a.name,20);if(n.length<2)throw Error('צריך לכתוב שם למאמן');u.name=n;u.look=cleanLook(a.look);this.save();return this.view(u)}
}
