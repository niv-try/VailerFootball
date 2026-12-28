// קוד משותף לשרת וללקוח: מערכים, תפקידים וחישוב דירוג
export const KEYS=['pac','sta','str','hea','fin','lng','pas','vis','crs','dri','tec','tck','pos','cmp','wrk','ref','han','gkp','kic'];
export const KI=Object.fromEntries(KEYS.map((k,i)=>[k,i]));
export const ATTR_HE={pac:'מהירות',sta:'סיבולת',str:'כוח',hea:'נגיחות',fin:'סיומת',lng:'בעיטה מרחוק',pas:'מסירה',vis:'ראיית משחק',crs:'הגבהות',dri:'כדרור',tec:'טכניקה',tck:'תיקול',pos:'מיקום הגנתי',cmp:'קור רוח',wrk:'מוסר עבודה',ref:'רפלקסים',han:'אחיזה',gkp:'מיקום שוער',kic:'בעיטת שוער'};
export const ROLES=['GK','CB','RB','LB','DM','CM','AM','RW','LW','ST'];
export const ROLE_HE={GK:'שוער',CB:'בלם',RB:'מגן ימני',LB:'מגן שמאלי',DM:'קשר אחורי',CM:'קשר מרכזי',AM:'קשר התקפי',RW:'כנף ימין',LW:'כנף שמאל',ST:'חלוץ'};
export const ROLE_SH={GK:'שוער',CB:'בלם',RB:'מגן י׳',LB:'מגן ש׳',DM:'קשר אח׳',CM:'קשר',AM:'קשר התק׳',RW:'כנף י׳',LW:'כנף ש׳',ST:'חלוץ'};
export const WEIGHTS={GK:{ref:.32,han:.24,gkp:.26,cmp:.08,kic:.1},CB:{tck:.25,pos:.27,hea:.14,str:.12,pac:.08,pas:.07,cmp:.07},RB:{pac:.17,tck:.17,pos:.16,crs:.13,sta:.12,dri:.08,pas:.1,wrk:.07},DM:{tck:.2,pos:.2,pas:.18,sta:.1,vis:.08,cmp:.09,str:.07,wrk:.08},CM:{pas:.22,vis:.15,tec:.13,sta:.1,tck:.09,cmp:.08,dri:.08,wrk:.08,lng:.07},AM:{vis:.2,pas:.17,tec:.18,dri:.16,fin:.11,lng:.08,pac:.05,cmp:.05},RW:{pac:.2,dri:.22,crs:.13,fin:.14,tec:.14,vis:.09,pas:.08},ST:{fin:.32,cmp:.12,pac:.12,hea:.09,str:.08,tec:.11,dri:.09,pas:.03,vis:.04}};
WEIGHTS.LB=WEIGHTS.RB;WEIGHTS.LW=WEIGHTS.RW;
const NEAR={CB:{DM:.92,RB:.9,LB:.9},RB:{LB:.92,RW:.9,CB:.9},LB:{RB:.92,LW:.9,CB:.9},DM:{CM:.96,CB:.9},CM:{DM:.96,AM:.96},AM:{CM:.95,RW:.93,LW:.93,ST:.92},RW:{LW:.96,AM:.93,ST:.91,RB:.86},LW:{RW:.96,AM:.93,ST:.91,LB:.86},ST:{AM:.92,LW:.92,RW:.92},GK:{}};
export function compat(poss,role){if(poss[0]===role)return 1;if(poss.includes(role))return .985;if((role==='GK')!==(poss[0]==='GK'))return .35;let b=.78;for(const p of poss)b=Math.max(b,NEAR[p][role]||0);return b}
export function rate(att,role){let s=0;const w=WEIGHTS[role];for(const k in w)s+=att[KI[k]]*w[k];return s}
export function ovrAt(p,role){return rate(p.a,role)*compat(p.pos,role)}
// x: 0 שער עצמי → 1 שער היריבה ; y: 0 צד שמאל של הקבוצה → 1 צד ימין
const F=(...s)=>s.map(([role,x,y])=>({role,x,y}));
export const FORMS={
'4-3-3':F(['GK',0,.5],['LB',.24,.12],['CB',.18,.36],['CB',.18,.64],['RB',.24,.88],['CM',.5,.28],['DM',.4,.5],['CM',.5,.72],['LW',.82,.14],['ST',.92,.5],['RW',.82,.86]),
'4-2-3-1':F(['GK',0,.5],['LB',.24,.12],['CB',.18,.36],['CB',.18,.64],['RB',.24,.88],['DM',.42,.36],['CM',.42,.64],['LW',.73,.14],['AM',.7,.5],['RW',.73,.86],['ST',.93,.5]),
'4-4-2':F(['GK',0,.5],['LB',.24,.12],['CB',.18,.36],['CB',.18,.64],['RB',.24,.88],['LW',.6,.12],['CM',.5,.38],['CM',.5,.62],['RW',.6,.88],['ST',.9,.38],['ST',.9,.62]),
'4-1-4-1':F(['GK',0,.5],['LB',.24,.12],['CB',.18,.36],['CB',.18,.64],['RB',.24,.88],['DM',.38,.5],['LW',.68,.12],['CM',.58,.36],['CM',.58,.64],['RW',.68,.88],['ST',.93,.5]),
'4-3-1-2':F(['GK',0,.5],['LB',.24,.12],['CB',.18,.36],['CB',.18,.64],['RB',.24,.88],['CM',.48,.25],['DM',.4,.5],['CM',.48,.75],['AM',.7,.5],['ST',.92,.36],['ST',.92,.64]),
'3-5-2':F(['GK',0,.5],['CB',.18,.25],['CB',.16,.5],['CB',.18,.75],['LB',.5,.08],['CM',.5,.32],['DM',.42,.5],['CM',.5,.68],['RB',.5,.92],['ST',.9,.38],['ST',.9,.62]),
'3-4-3':F(['GK',0,.5],['CB',.18,.25],['CB',.16,.5],['CB',.18,.75],['LB',.5,.1],['CM',.46,.38],['CM',.46,.62],['RB',.5,.9],['LW',.82,.2],['ST',.93,.5],['RW',.82,.8]),
'5-3-2':F(['GK',0,.5],['LB',.28,.08],['CB',.17,.28],['CB',.15,.5],['CB',.17,.72],['RB',.28,.92],['CM',.5,.28],['DM',.44,.5],['CM',.5,.72],['ST',.88,.38],['ST',.88,.62]),
'5-4-1':F(['GK',0,.5],['LB',.26,.08],['CB',.17,.28],['CB',.15,.5],['CB',.17,.72],['RB',.26,.92],['LW',.58,.14],['CM',.46,.38],['CM',.46,.62],['RW',.58,.86],['ST',.88,.5])};
export function roleAt(x,y){if(x<.32)return y<.2?'LB':y>.8?'RB':'CB';if(x<.55&&(y<.13||y>.87))return y<.5?'LB':'RB';if(x<.46)return y<.18?'LB':y>.82?'RB':'DM';if(x<.63)return y<.18?'LW':y>.82?'RW':'CM';if(x<.86)return y<.27?'LW':y>.73?'RW':x>.78?'ST':'AM';return y<.2?'LW':y>.8?'RW':'ST'}
export const DEF_TAC={form:'4-3-3',ment:0,press:1,line:1,tempo:1,width:1,direct:1};
export const TAC_HE={ment:['מאוד הגנתי','הגנתי','מאוזן','התקפי','התקפה מלאה'],press:['נמוך','בינוני','גבוה'],line:['עמוק','רגיל','גבוה'],tempo:['איטי','רגיל','מהיר'],width:['צר','רגיל','רחב'],direct:['קצר','מעורב','ישיר']};
// בחירת הרכב אוטומטית: הצבה חמדנית ואז שיפור בהחלפות
export function pickXI(slots,pool,score){const used=new Set(),out=new Array(slots.length).fill(null);
 const prs=[];slots.forEach((s,i)=>pool.forEach(p=>prs.push([score(p,s.role),i,p])));prs.sort((a,b)=>b[0]-a[0]);
 for(const [v,i,p] of prs){if(out[i]||used.has(p.id))continue;out[i]=p;used.add(p.id)}
 for(let n=0;n<4;n++){let ch=false;for(let i=0;i<out.length;i++)for(let j=i+1;j<out.length;j++){const a=out[i],b=out[j];if(!a||!b)continue;if(score(a,slots[j].role)+score(b,slots[i].role)>score(a,slots[i].role)+score(b,slots[j].role)+.01){out[i]=b;out[j]=a;ch=true}}
  for(let i=0;i<out.length;i++)for(const p of pool){if(used.has(p.id)||!out[i])continue;if(score(p,slots[i].role)>score(out[i],slots[i].role)+.01){used.delete(out[i].id);out[i]=p;used.add(p.id);ch=true}}
  if(!ch)break}
 return out}
// מערך חדש עם אותם 11 שחקנים: רק העמדות מתחלפות ביניהם. מקום ריק נשאר ריק, והשוער נשאר בשער
export function keepXI(slots,xi,by){const pool=xi.slice(1).map(i=>by[i]).filter(Boolean),r=pickXI(slots.slice(1),pool,(p,role)=>p.a?ovrAt(p,role):compat(p.pos,role)*100+p.ovr*.1);return[xi[0],...r.map(p=>p?.id??null)]}
// סגנונות משחק מוכנים: כל סגנון הוא שילוב של שש ההוראות, מערך מומלץ ודגש אימון
const V=(ment,press,line,tempo,width,direct)=>({ment,press,line,tempo,width,direct});
export const TKEYS=['ment','press','line','tempo','width','direct'];
export const STYLES={
balanced:{he:'מאוזן',sub:'קצת מהכול, בלי סיכונים',form:'4-3-3',t:V(2,1,1,1,1,1),focus:'balanced',k:['pas','tck','sta','cmp'],pro:'מתאים לכל יריבה',con:'בלי יתרון מיוחד'},
possession:{he:'שליטה בכדור',sub:'מסירות קצרות וסבלנות עד שנפתח חור',form:'4-3-3',t:V(2,2,2,0,1,0),focus:'possession',k:['pas','tec','vis','cmp'],pro:'הכדור אצלך רוב המשחק',con:'חשוף למתפרצות'},
press:{he:'לחץ גבוה',sub:'חוטפים את הכדור קרוב לשער של היריבה',form:'4-3-3',t:V(3,2,2,2,1,1),focus:'physical',k:['sta','wrk','pac','tck'],pro:'הרבה חטיפות ומצבים',con:'השחקנים מתעייפים מהר'},
counter:{he:'התקפות מעבר',sub:'מחכים מאחור ויוצאים מהר קדימה',form:'4-2-3-1',t:V(1,0,0,2,1,2),focus:'attack',k:['pac','dri','fin','pos'],pro:'מצוין מול קבוצות חזקות',con:'פחות החזקת כדור'},
wings:{he:'משחק באגפים',sub:'פותחים את המגרש ומגביהים לרחבה',form:'4-4-2',t:V(3,1,1,1,2,1),focus:'attack',k:['crs','hea','dri','pac'],pro:'הרבה הגבהות לחלוצים',con:'פחות שחקנים במרכז'},
long:{he:'כדורים ארוכים',sub:'ישר לחלוץ, בלי לבנות התקפה',form:'4-4-2',t:V(2,1,0,2,1,2),focus:'physical',k:['hea','str','lng','wrk'],pro:'עוקף לחץ של היריבה',con:'מאבדים הרבה כדורים'},
wall:{he:'הגנת ברזל',sub:'כולם מאחור, קודם כול לא לספוג',form:'5-4-1',t:V(0,0,0,0,0,1),focus:'defense',k:['tck','pos','hea','str'],pro:'קשה מאוד להבקיע לך',con:'מעט מצבים להבקיע'},
all:{he:'התקפה מוחצת',sub:'כולם קדימה, מה שיהיה יהיה',form:'3-4-3',t:V(4,2,2,2,2,1),focus:'attack',k:['fin','dri','vis','lng'],pro:'הרבה בעיטות לשער',con:'הרבה שטח פתוח מאחור'}};
export const styleOf=t=>Object.keys(STYLES).find(k=>TKEYS.every(q=>STYLES[k].t[q]===t[q]))||'custom';
// מה עושה כל הוראה, במילים פשוטות
export const TAC_Q={ment:['כמה להתקיף?','הגנה','התקפה',['כמעט כולם נשארים מאחור','זהירים, יוצאים קדימה רק כשבטוח','איזון בין הגנה להתקפה','יותר שחקנים מצטרפים להתקפה','כולם קדימה. מאחור יישאר שטח פתוח']],press:['כמה ללחוץ על היריבה?','מחכים','לוחצים',['מחכים מאחור ושומרים כוח','לוחצים רק באמצע המגרש','לוחצים בכל המגרש. חוטפים יותר, מתעייפים מהר']],line:['איפה עומדת ההגנה?','קרוב לשער','גבוה',['קרוב לשער שלנו. קשה לברוח מאחוריה','במקום הרגיל','גבוה. מצמצמת שטח, אבל אפשר לברוח מאחוריה']],tempo:['באיזה קצב לשחק?','רגוע','מהיר',['מעבירים בסבלנות','קצב רגיל','מהר קדימה. יותר מצבים ויותר טעויות']],width:['כמה לפתוח את המגרש?','צר','רחב',['צפופים במרכז','רוחב רגיל','מתפרסים עד הקווים ומשחקים באגפים']],direct:['איך למסור?','קצר','ארוך',['מסירות קצרות ובטוחות','גם קצר וגם ארוך','כדורים ארוכים ישר קדימה']]};
// ציון 0-100: כמה הסגנון מתאים לשחקנים שבהרכב
export function styleFit(k,ps){const s=STYLES[k];ps=ps.filter(p=>p&&p.a&&p.pos[0]!=='GK');if(!ps.length)return 60;let a=0,b=0;const all=['pac','sta','str','hea','fin','lng','pas','vis','crs','dri','tec','tck','pos','cmp','wrk'];for(const p of ps){for(const q of s.k){const v=ps.map(x=>x.a[KI[q]]).sort((x,y)=>y-x).slice(0,6);a+=v.reduce((x,y)=>x+y,0)/v.length/s.k.length}b+=all.reduce((x,q)=>x+p.a[KI[q]],0)/all.length}return Math.round(Math.max(35,Math.min(98,62+(a-b)/ps.length*1.7)))}

// ליגות ומפעלים. top: ליגה שאפשר לבחור בה קבוצה. dn/nd: הליגה שמתחת וכמה יורדות. cl: כמה עולות לליגת האלופות
export const LG={
PL:{he:'פרמייר ליג',lg:'eng.1',land:'אנגליה',top:1,dn:'CH',nd:3,cl:5,eu:8,cups:['FA','LC','CS']},
CH:{he:"צ'מפיונשיפ",lg:'eng.2',land:'אנגליה',up:'PL',cups:['FA','LC']},
LL:{he:'לה ליגה',lg:'esp.1',land:'ספרד',top:1,dn:'SD',nd:3,cl:5,eu:8,cups:['CR','SP']},
SD:{he:'סגונדה דיוויזיון',lg:'esp.2',land:'ספרד',up:'LL',cups:['CR']},
IL:{he:'ליגת העל',lg:'isr.1',land:'ישראל',top:1,dn:'LM',nd:2,cl:1,eu:4,cups:['IC','IS']},
LM:{he:'הליגה הלאומית',lg:'isr.2',land:'ישראל',up:'IL',cups:['IC']}};
export const COMP={PL:LG.PL.he,CH:LG.CH.he,LL:LG.LL.he,SD:LG.SD.he,IL:LG.IL.he,LM:LG.LM.he,CL:'ליגת האלופות',FA:'הגביע האנגלי',LC:'גביע הליגה',CS:'מגן הקהילה',CR:'גביע המלך',SP:'הסופר קאפ הספרדי',IC:'גביע המדינה',IS:'אלוף האלופים'};
export const LKEY=Object.fromEntries(Object.entries(LG).map(([k,v])=>[v.lg,k]));
