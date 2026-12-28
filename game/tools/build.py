import json,glob,csv,random,hashlib,unicodedata,datetime,re
D='/root/data/';T='/root/game/tools/'
clubs={}
for l in open(T+'clubs.txt'):
    i,he,st,cap,lv=l.rstrip('\n').split('|');clubs[i]=dict(he=he,st=st,cap=int(cap),lv=int(lv))
CL={};KIT2={}
# ספרד: דירוגים ושמות לפי קבוצה, כדי ששמות קצרים לא יתנגשו
cur=None
for l in open(T+'spain.txt').read().split('\n'):
    if not l:continue
    if l[0]=='#':
        i,he,st,cap,lv,a,b,pt=l[1:].split('|');cur=i;KIT2[i]=(a,b,int(pt))
        if he:clubs[i]=dict(he=he,st=st,cap=int(cap),lv=int(lv))
    else:
        for e in l.split(','):n,po,o,h=e.split(':');CL[cur,n]=(po.split('/'),int(o),h)
for l in open(T+'clubs2.txt'):
    i,he,st,cap,lv,a,b,pt=l.strip().split('|');clubs[i]=dict(he=he,st=st,cap=int(cap),lv=int(lv));KIT2[i]=(a,b,int(pt))
R=[l for l in open(T+'ratings.txt').read().split('\n') if l and l[0]!='#'];H=[l for l in open(T+'names_he.txt').read().split('\n') if l]
def norm(s):
    s=s.replace('ı','i').replace('ø','o').replace('Ø','O').replace('ł','l').replace('đ','d')
    return re.sub('[^a-z ]','',''.join(c for c in unicodedata.normalize('NFD',s) if not unicodedata.combining(c)).lower().replace('-',' ')).strip()
tbl={}
order=[]
for a,b in zip(R,H):
    for x,y in zip(a.split(','),b.split(',')):
        n,p,o=x.rsplit(':',2);k=norm(n);tbl.setdefault(k,[]).append((p.split('/'),int(o),y));order.append(k)
fp={}
for s,k in(('2026-27','now'),('2025-26','prev')):
    for x in csv.DictReader(open(D+f'p_{s}.csv')): fp.setdefault(x['code'],{})[k]=x
bydob={}
for c,v in fp.items():
    x=v.get('now') or v['prev']; bydob.setdefault(x['birth_date'],[]).append((c,norm(x['first_name']+' '+x['second_name']+' '+x['known_name']+' '+x['web_name'])))
KEYS=['pac','sta','str','hea','fin','lng','pas','vis','crs','dri','tec','tck','pos','cmp','wrk','ref','han','gkp','kic']
# תבנית תכונות יחסית לדירוג הכללי לפי עמדה
TP={'GK':[-32,-28,-6,-40,-70,-68,-22,-30,-68,-62,-32,-68,-60,-4,-20,2,0,0,-3],
'CB':[-10,-7,2,3,-34,-32,-11,-20,-32,-22,-14,2,3,-3,-5],
'RB':[1,2,-9,-13,-27,-20,-6,-10,-1,-6,-5,-2,-1,-5,2],
'LB':[1,2,-9,-13,-27,-20,-6,-10,-1,-6,-5,-2,-1,-5,2],
'DM':[-10,2,-2,-9,-20,-9,0,-3,-14,-8,-2,1,2,0,3],
'CM':[-7,3,-7,-14,-11,-4,2,1,-8,-3,1,-7,-5,1,3],
'AM':[-3,-2,-15,-21,-3,0,2,4,-3,3,4,-25,-22,1,-3],
'RW':[4,0,-15,-23,-3,-3,-3,0,1,5,3,-28,-25,-2,-2],
'LW':[4,0,-15,-23,-3,-3,-3,0,1,5,3,-28,-25,-2,-2],
'ST':[0,-7,-1,0,4,-3,-15,-13,-24,-2,0,-42,-36,3,-4]}
W={'GK':dict(ref=.32,han=.24,gkp=.26,cmp=.08,kic=.1),
'CB':dict(tck=.25,pos=.27,hea=.14,str=.12,pac=.08,pas=.07,cmp=.07),
'RB':dict(pac=.17,tck=.17,pos=.16,crs=.13,sta=.12,dri=.08,pas=.1,wrk=.07),
'DM':dict(tck=.2,pos=.2,pas=.18,sta=.1,vis=.08,cmp=.09,str=.07,wrk=.08),
'CM':dict(pas=.22,vis=.15,tec=.13,sta=.1,tck=.09,cmp=.08,dri=.08,wrk=.08,lng=.07),
'AM':dict(vis=.2,pas=.17,tec=.18,dri=.16,fin=.11,lng=.08,pac=.05,cmp=.05),
'RW':dict(pac=.2,dri=.22,crs=.13,fin=.14,tec=.14,vis=.09,pas=.08),
'ST':dict(fin=.32,cmp=.12,pac=.12,hea=.09,str=.08,tec=.11,dri=.09,pas=.03,vis=.04)}
W['LB']=W['RB'];W['LW']=W['RW']
json.dump(W,open('/root/game/data/weights.json','w'))
def attrs(p,ovr,h,rng,st):
    t=TP[p]+([-60,-62,-62,-45] if p!='GK' else []);a={}
    for k,o in zip(KEYS,t): a[k]=ovr+o+rng.gauss(0,3.2)
    if h:
        d=h-183;a['hea']+=d*.8;a['str']+=d*.45;a['pac']-=d*.35;a['dri']-=d*.2
    for k,v in st.items(): a[k]+=v
    w=W[p]
    for _ in range(6):
        cur=sum(a[k]*x for k,x in w.items());d=ovr-cur
        for k in KEYS:
            if k in w:a[k]+=d
        for k in KEYS:a[k]=max(8 if k not in('ref','han','gkp','kic') or p=='GK' else 5,min(97,a[k]))
    return [round(a[k]) for k in KEYS]
def cl(x,a,b):return max(a,min(b,x))
players=[];out=[];used=set();pid=0
REF=datetime.date(2026,8,1)
for f in sorted(glob.glob(D+'rosters/*')):
    lg,i=f.split('/')[-1][:-5].rsplit('-',1);d=json.load(open(f));C=clubs[i];t=d['team']
    tm=json.load(open(D+f't_{lg}.json'))['sports'][0]['leagues'][0]['teams'];tt=[x['team'] for x in tm if x['team']['id']==i][0]
    out.append(dict(id=int(i),en=t['displayName'],he=C['he'],ab=t.get('abbreviation'),lg=lg,st=C['st'],cap=C['cap'],lv=C['lv'],c1='#'+(tt.get('color')or'333333'),c2='#'+(tt.get('alternateColor')or'ffffff')))
    A=d['athletes'];mx=1
    def S(a):return {x['name']:x['value'] or 0 for c in (a.get('statistics')or{}).get('splits',{}).get('categories',[]) for x in c['stats']}
    for a in A:mx=max(mx,S(a).get('appearances',0))
    squad=[]
    for a in A:
        rng=random.Random(int(hashlib.md5(a['id'].encode()).hexdigest()[:8],16));s=S(a);ap=int(s.get('appearances',0))
        dob=(a.get('dateOfBirth')or'')[:10]
        if not dob: dob=f"{2026-(a.get('age') or rng.randint(18,24))}-0{rng.randint(1,7)}-1{rng.randint(0,9)}"
        age=(REF-datetime.date.fromisoformat(dob)).days/365.25
        h=round((a.get('height')or 0)*2.54) or None;n=a['displayName'];k=norm(n)
        g=a.get('position',{}).get('abbreviation','M');he=None;F=None
        if lg=='eng.1':
            nk=set(k.split())
            for c,nm in bydob.get(dob,[]):
                if nk&set(nm.split()):F=fp[c];break
        if (i,n) in CL:pos,ovr,he=CL[i,n];pos=list(pos)
        elif k in tbl and tbl[k]:
            ent=tbl[k]
            if len(ent)>1 and lg=='eng.1':e=ent[0]
            elif len(ent)>1:e=ent[-1]
            else:e=ent[0]
            pos,ovr,he=e;used.add(k)
        else:
            j=int(a['jersey']) if str(a.get('jersey','')).isdigit() else 99
            if g=='G':pos=['GK']
            elif g=='D':
                if j==2:pos=['RB']
                elif j==3:pos=['LB']
                elif (h or 185)>=186 or j in(4,5,6):pos=['CB']
                else:pos=[rng.choice(['RB','LB','CB'])]
            elif g=='M':
                r=s.get('totalShots',0)/max(1,ap)
                pos=['AM'] if j==10 or r>1.5 else ['DM','CM'] if j in(6,4) or (h or 0)>188 else [rng.choice(['CM','CM','CM','DM','AM','RW','LW'])]
            else:
                pos=['ST'] if j==9 or (h or 180)>=184 else [rng.choice(['ST','LW','RW'])]
            sh=ap/mx;lv=C['lv']
            if (lg in('eng.1','esp.1','uefa.champions')) : lv-=3
            ovr=lv+(1 if sh>.75 else -1 if sh>.45 else -4 if sh>.2 else -7 if sh>0 else -9)
            if sh==0:
                if age<19:ovr-=13
                elif age<21:ovr-=9
                elif age<23:ovr-=5
            if ap: ovr+=cl(3.5*(s.get('totalGoals',0)*1.0+s.get('goalAssists',0)*.7)/ap,0,3) if g!='G' else 0
            ovr=round(ovr+rng.gauss(0,1.2))
            if F and F.get('now') and sh>0: ovr=max(ovr,round(66+(int(F['now']['now_cost'])-38)*.35))
        st={}
        if F:
            x=F.get('prev') or F['now'];mn=int(x['minutes'])
            if mn<700 and F.get('now') and int(F['now']['minutes'])>mn:x=F['now'];mn=int(x['minutes'])
            if mn>=400 and pos[0]!='GK':
                p90=lambda q:float(x[q])/mn*90
                base={'CB':(.06,.03,1.8,5),'RB':(.05,.09,1.9,5),'LB':(.05,.09,1.9,5),'DM':(.05,.07,2.2,5.5),'CM':(.1,.12,1.8,4.8),'AM':(.2,.2,1.2,3.8),'RW':(.22,.19,1.2,3.6),'LW':(.22,.19,1.2,3.6),'ST':(.42,.09,.7,2.4)}[pos[0]]
                st['fin']=cl((p90('expected_goals')-base[0])*18,-5,6)
                cre=cl((p90('expected_assists')-base[1])*38,-5,7);st['vis']=cre;st['crs']=cre*.8;st['pas']=cre*.4
                st['tck']=cl((p90('tackles')-base[2])*3,-5,6);st['wrk']=cl((p90('recoveries')-base[3])*2,-5,6);st['pos']=st['tck']*.4
                st['sta']=cl((mn-1800)/300,-4,5)
        att=attrs(pos[0],ovr,h,rng,st)
        SP={'Erling Haaland':{0:91,2:94,4:96,3:88},'Micky van de Ven':{0:95},'Kylian Mbappé':{0:96,4:94},'Lamine Yamal':{9:96,7:93},'Jérémy Doku':{9:95,0:93},'Kyle Walker':{0:86},'Vinícius Júnior':{0:94,9:93},'Bruno Fernandes':{7:94,6:91,14:93},'Declan Rice':{1:93,14:93},'Virgil van Dijk':{3:92,2:90},'Harry Kane':{4:95,6:86,7:89},'Dominik Szoboszlai':{1:94,5:91,14:93},'Achraf Hakimi':{0:94,1:93},'Alphonso Davies':{0:94},'Adama Traoré':{0:93,2:92},'Pedri':{6:94,7:94,10:95},'Vitinha':{6:95,10:94},'Rodri':{6:91,12:90},'Bukayo Saka':{8:89,9:90},'Cole Palmer':{13:92,7:90},'Gabriel Magalhães':{3:93,2:92},'Dan Burn':{3:87},'Cristiano Ronaldo':{4:90}}
        for q,v in SP.get(n,{}).items():att[q]=v
        pot=ovr
        if age<29:pot=ovr+max(0,(27.5-age))*rng.uniform(.5,1.75)*(1 if ovr<84 else .6)
        cap_=max(ovr,96 if ovr>80 else 94 if ovr>74 else 90 if lg in('eng.1','esp.1','uefa.champions') else 86 if lg in('eng.2','esp.2') else 80)
        pot=round(min(cap_,pot))
        foot='L' if pos[0] in('LB',) else 'R'
        if pos[0] in('RW','LW','CB','CM','AM','ST','DM') and rng.random()<.25:foot='L'
        if n in('Bukayo Saka','Mohamed Salah','Martin Ødegaard','Erling Haaland','Phil Foden','Lamine Yamal','Michael Olise','Cole Palmer','Gabriel Magalhães','Arda Güler','Paulo Dybala','Federico Dimarco','Rayan Cherki','Bryan Mbeumo','Morgan Gibbs-White') and n!='Morgan Gibbs-White':foot='L'
        real=[ap,int(s.get('totalGoals',0)),int(s.get('goalAssists',0)),int(s.get('yellowCards',0)),int(s.get('redCards',0))] if ap else None
        prev=None
        if F and F.get('prev') and int(F['prev']['minutes'])>0:
            y=F['prev'];prev=[int(y['starts']),int(y['minutes']),int(y['goals_scored']),int(y['assists']),round(float(y['expected_goals']),1),round(float(y['expected_assists']),1)]
        pid+=1
        nat=(a.get('citizenshipCountry')or{}).get('abbreviation') or ''
        j=int(a['jersey']) if str(a.get('jersey','')).isdigit() else 0
        squad.append([pid,n,he,int(i),pos,round(ovr),pot,dob,h or 0,foot,nat,j,att,real,prev,rng.choice([2027,2028,2028,2029,2029,2030,2031])])
    # איזון עמדות
    def cnt(p):return sum(p in x[4] for x in squad)
    for need,src in(('LB',('CB','RB')),('RB',('CB','LB')),('LW',('RW','ST','AM')),('RW',('LW','ST','AM')),('ST',('LW','RW'))):
        while cnt(need)<(2 if need!='ST' else 2):
            c=[x for x in squad if x[4][0] in src and x[2] is None and need not in x[4] and cnt(x[4][0])>2]
            if not c:
                c=[x for x in squad if x[4][0] in src and need not in x[4] and len(x[4])<3]
            if not c:break
            c.sort(key=lambda x:(x[2] is not None,-x[5]));c[0][4].append(need)
    # מספרי חולצה ייחודיים
    seen=set()
    for x in sorted(squad,key=lambda x:-x[5]):
        if not x[11] or x[11] in seen: x[11]=next(q for q in range(2 if x[4][0]!='GK' else 1,99) if q not in seen and q not in {y[11] for y in squad})
        seen.add(x[11])
    if sum(x[4][0]=='GK' for x in squad)<2:print('GK?',C['he'],sum(x[4][0]=='GK' for x in squad))
    players+=squad
miss=[k for k in dict.fromkeys(order) if k not in used];print(len(players),'missing',miss)
# ישראל: סגלים כתובים ידנית, הליגה הלאומית עם שחקנים מומצאים (נוצרים במשחק)
c=None
for l in open(T+'israel.txt').read().split('\n'):
    if not l:continue
    f=l.split('|')
    if l[0]=='@':
        c=dict(id=int(f[0][1:]),en=f[1],he=f[2],ab=f[3],lg='isr.1',st=f[4],cap=int(f[5]),lv=int(f[6]),c1='#'+f[7],c2='#'+f[8],pat=int(f[9]));out.append(c);continue
    j,pp,n,he,o,age=f[:6];nat=f[6] if len(f)>6 else 'ISR';o=int(o);age=int(age);pp=pp.split('/')
    rng=random.Random(int(hashlib.md5((n+str(c['id'])).encode()).hexdigest()[:8],16));dob=f"{2026-age-(1 if rng.random()<.4 else 0)}-{rng.randint(8,12):02d}-{rng.randint(1,28):02d}" if rng.random()<.42 else f"{2026-age}-0{rng.randint(1,7)}-{rng.randint(1,28):02d}"
    a_=(REF-datetime.date.fromisoformat(dob)).days/365.25;h=round({'GK':189,'CB':187,'ST':184,'DM':183}.get(pp[0],178)+rng.gauss(0,4))
    pot=round(min(max(o,84),o+max(0,27.5-a_)*rng.uniform(.5,1.6))) if a_<29 else o;pid+=1
    foot='L' if pp[0]=='LB' or pp[0]!='GK' and rng.random()<.22 else 'R'
    players.append([pid,n,he,c['id'],pp,o,pot,dob,h,foot,nat,int(j),attrs(pp[0],o,h,rng,{}),None,None,rng.choice([2027,2027,2028,2028,2029,2030])])
for l in open(T+'leumit.txt'):
    f=l.strip().split('|');out.append(dict(id=int(f[0]),en=f[1],he=f[2],ab=f[3],lg='isr.2',st=f[4],cap=int(f[5]),lv=int(f[6]),c1='#'+f[7],c2='#'+f[8],pat=int(f[9]),gen=1))
FX=[[r['kickoff_time'][:10],r['team_h'],r['team_a'],int(r['event'])] for r in csv.DictReader(open(D+'fx.csv'))]
F2E=dict(zip(map(str,range(1,21)),[359,362,349,337,331,363,388,384,368,370,306,373,357,364,382,360,361,393,367,366]))
FX=[[a,F2E[b],F2E[c],e] for a,b,c,e in FX]
KIT={int(l.split()[0]):l.split()[1:] for l in open(T+'kits.txt') if l.strip() and l[0]!='#'}
for c in out:
    if c['id'] in KIT:k=KIT[c['id']];c.update(c1='#'+k[0],c2='#'+k[1],pat=int(k[2]))
for c in out:
    if str(c['id']) in KIT2:k=KIT2[str(c['id'])];c.update(c1='#'+k[0],c2='#'+k[1],pat=k[2])
FE=[]
for e in json.load(open(D+'es/fx.json')):
    q={x['homeAway']:int(x['team']['id']) for x in e['competitions'][0]['competitors']};FE.append([e['date'][:10],q['home'],q['away']])
FE.sort();u_={}
for f in FE:
    a=u_.setdefault(f[1],set());b=u_.setdefault(f[2],set());r=1
    while r in a or r in b:r+=1
    if r>38:r=next((q for q in range(1,39) if q not in a),38)
    a.add(r);b.add(r);f.append(r)
import collections
n_=collections.Counter(f[0] for f in FE)
for d in[d for d,k in n_.items() if k>=8]:
    for i,f in enumerate([f for f in FE if f[0]==d]):
        if i%2 and datetime.date.fromisoformat(d).weekday()==6:f[0]=(datetime.date.fromisoformat(d)-datetime.timedelta(1)).isoformat()
FE.sort()
print('LL fixtures',len(FE),FE[0],FE[-1],max(f[3] for f in FE))
# מזהים קבועים: שחקן שהיה בגרסה 3 שומר על המספר שלו (המראה והשמירות הישנות תלויים בו), חדשים מתחילים ב־10001
ids=json.load(open(T+'ids.json'));nx=10000
for p in players:
    o=ids.get(f"{p[1]}|{p[3]}|{p[7]}")
    if o:p[0]=o
    else:nx+=1;p[0]=nx
assert len({p[0] for p in players})==len(players)
json.dump(dict(keys=KEYS,clubs=out,players=players,fixtures=FX,fxES=FE),open('/root/game/data/db.json','w'),ensure_ascii=False,separators=(',',':'))
import collections
for c in [c for c in out if c['lg'] in('eng.1','esp.1','isr.1')]:
    q=sorted([p for p in players if p[3]==c['id']],key=lambda p:-p[5]);print(c['he'],c['c1'],c['c2'],sum(p[5] for p in q[:11])/11,len(q),collections.Counter(p[4][0] for p in q))
print([(p[1],dict(zip(KEYS,p[12]))) for p in players if p[1] in('Erling Haaland','David Raya','Declan Rice')])
print(sum(1 for p in players if p[14]),sum(1 for p in players if p[2]))
