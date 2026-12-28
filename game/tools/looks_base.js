// מראה השחקנים: לשחקנים מוכרים תיאור כללי שנכתב ביד, ולכל השאר מראה קבוע שנוצר מהמספר שלהם
export const SKIN=['#f7d9c4','#f3cdb0','#e8b993','#d6a075','#a9724a','#7a4b2e','#4f3021','#f3cdb0'];
export const HAIRC={k:'#17130f',n:'#2e1e14',b:'#4d3120',l:'#86603a',y:'#d8b265',r:'#a3512a',g:'#8b8b88',w:'#ece2c4'};
const L=/*DATA*/;
export const hash=n=>{n=(n^61)^(n>>>16);n=n+(n<<3)|0;n^=n>>>4;n=Math.imul(n,0x27d4eb2d);return(n^n>>>15)>>>0};
// התפלגויות כלליות לשחקנים בלי תיאור
const G={n:[[1,2,2,2,1,3],'sqqswst','lbbyynr'],m:[[2,3,3,3,2,4],'sqwsscw','nnnbkn'],a:[[6,6,7,5,7,6],'fhxfhlae','kkkk'],x:[[2,2,1,2,5,6,4,2],'sqfshwqs','nbblnk'],e:[[3,3,2,3],'sqws','kkkn'],r:[[4,4,3,4],'csfcq','kkkn'],l:[[3,4,5,3,4,5],'sfqhcs','knkn']};
const N={};const set=(k,s)=>s.split(' ').forEach(x=>N[x]=k);set('n','WAL SCO IRL NIR NOR DEN SWE AUT CZE SVK POL FIN ISL UKR RUS HUN SVN EST LVA FRO LUX');set('m','ESP ITA GRE CRO SBA BIH TUR ARG URU GEO ALB XKX ROM BUL MTG CYP MLT ISR ARM AZE MDA CHI');set('a','NGA SEN GHA CIV MLI CRM JAM SLE GAM RDC ZIM KEN BFA GUI GAB UGA RWA ANG BEN HAI GRN CUW SUR GUY MWI MOZ GNB CGO BDI TRI BRB MSR LCA ATG SKN');set('e','JPN KORS UZB KAZ IDN');set('r','MOR ALG TUN EGY LBY IRQ JOR KSA AFG MTN');set('l','BRA COL ECU PAR MEX VEN PER CRC PAN HON DOM CUB');
export function lookOf(p){const h=hash(p.id),o={h,shape:h>>>3&3,brow:h>>>5&3,eye:h>>>7&3,nose:h>>>9&3,mouth:h>>>11&3};let c=L[p.id];
 if(!c){const g=G[N[p.nat]||'x'],sk=g[0][(h>>>13)%g[0].length],hs=sk>=5?G.a[1]:g[1],hc=sk>=5?'k':g[2];c=sk+hs[(h>>>17)%hs.length]+hc[(h>>>20)%hc.length]+'0112013'[(h>>>23)%7]}
 o.skin=+c[0]-1;o.hs=c[1];o.hc=c[2];o.bd=+c[3];return o}
