# אופה את דמויות חדר ההלבשה מתוך הנתונים הפתוחים של MakeHuman (CC0).
# שימוש: python3 -I bake.py <תיקיית assets של ara3d-data מ-npm> <תיקיית פלט>
import json,gzip,struct,sys
import numpy as np
from PIL import Image,ImageFilter
A,OUT=sys.argv[1].rstrip('/')+'/',sys.argv[2].rstrip('/')+'/'
TY={'Uint32Array':'<u4','Float32Array':'<f4','Uint8Array':'u1','Uint16Array':'<u2','Int16Array':'<i2','Int32Array':'<i4','Int8Array':'i1'}
def pack(f):
    d=gzip.decompress(open(A+f,'rb').read());n=struct.unpack('<I',d[4:8])[0];h=json.loads(d[8:8+n]);o=8+n
    return h['meta'],{a['name']:np.frombuffer(d,TY[a['type']],a['length'],o+a['offset']) for a in h['arrays']}
bm,b=pack('base.pack');P0=b['positions'].reshape(-1,3).astype(np.float64);NV=len(P0)
tm,t=pack('targets.pack');TG=tm['targets']
def target(k,w=1):
    s,n,q=TG[k];e=s+n;i=np.cumsum(t["idx"][s:e].astype(np.int64))&65535
    d=np.stack([np.cumsum(t[c+'lo'][s:e].astype(np.int64)|(t[c+'hi'][s:e].astype(np.int64)<<8))&65535 for c in 'xyz'],1);d=np.where(d>32767,d-65536,d)
    r=np.zeros((NV,3));r[i]=d*q*w;return r
M='macrodetails/'
def body(eth):
    p=P0.copy()
    for k,w in eth.items():p+=target(M+f'{k}-male-young',w)
    p+=target(M+'universal-male-young-averagemuscle-averageweight',.35)+target(M+'universal-male-young-maxmuscle-averageweight',.55)+target(M+'universal-male-young-averagemuscle-minweight',.1)
    p+=target(M+'proportions/male-young-averagemuscle-averageweight-idealproportions',.55)
    return p
C=body({'caucasian':1});J=lambda p,n,e='head':p[bm['joints'][f'{n}____{e}']].mean(0)
foot=C[:13380,1].min();top=C[:13380,1].max();S=1.80/(top-foot);print('height',top-foot,'scale',S)
fix=lambda p:(p-[0,foot,0])*S
# ---- שלד מצומצם
BN=['pelvis','spine','chest','neck','head','jaw','eyeL','eyeR','lidL','lidR']+[f'{n}{s}' for s in 'LR' for n in('clav','uarm','farm','wrist','hand','f2a','f3a','f4a','f5a','f2b','f3b','f4b','f5b','thumb','thigh','shin','foot')]
BI={n:i for i,n in enumerate(BN)};par={x['name']:x['parent'] for x in bm['bones']}
def anc(n):
    while n:yield n;n=par.get(n)
def mapb(n):
    s=n[-1] if n[-2:] in('.L','.R') else '';c=n.split('.')[0]
    if c.startswith(('root','pelvis','spine05')):return'pelvis'
    if c.startswith(('spine04','spine03')):return'spine'
    if c.startswith(('spine0','breast')):return'chest'
    if c.startswith('neck'):return'neck'
    if c.startswith(('clavicle','shoulder')):return'clav'+s
    if c.startswith('upperarm'):return'uarm'+s
    if c=='lowerarm01':return'farm'+s
    if c=='lowerarm02':return'wrist'+s
    if c.startswith(('wrist','metacarpal')) or c=='finger1-1':return'hand'+s
    if c.startswith('finger1'):return'thumb'+s
    if c.startswith('finger'):return'f'+c[6]+('a' if c.endswith('-1') else 'b')+s
    if c.startswith('upperleg'):return'thigh'+s
    if c.startswith('lowerleg'):return'shin'+s
    if c.startswith(('foot','toe')):return'foot'+s
    if c=='eye':return'eye'+s
    if c in('orbicularis03',):return'lid'+s
    return'jaw' if 'jaw' in list(anc(n)) else 'head'
mb=np.array([BI[mapb(x['name'])] for x in bm['bones']]);W=np.zeros((NV,len(BN)))
for v in range(NV):
    a,e=b['wOff'][v],b['wOff'][v+1]
    for k in range(a,e):W[v,mb[b['wBone'][k]]]+=b['wVal'][k]
W/=np.maximum(W.sum(1,keepdims=True),1e-9)
JN={'pelvis':'root','spine':'spine04','chest':'spine02','neck':'neck01','head':'head','jaw':'jaw','eye':'eye','lid':'orbicularis03','clav':'clavicle','uarm':'upperarm01','farm':'lowerarm01','wrist':'lowerarm02','hand':'wrist',**{f'f{i}{q}':f'finger{i}-{j}' for i in(2,3,4,5) for q,j in(('a',1),('b',2))},'thumb':'finger1-2','thigh':'upperleg01','shin':'lowerleg01','foot':'foot'}
F=fix(C)
def jp(n):
    s=n[-1] if n[-1] in'LR' else '';q=n[:-1] if s else n;return J(F,JN[q]+('.'+s if s else ''))
BJ=np.array([jp(n) for n in BN]);PA={'pelvis':None,'spine':'pelvis','chest':'spine','neck':'chest','head':'neck','jaw':'head','eye':'head','lid':'eye','clav':'chest','uarm':'clav','farm':'uarm','wrist':'farm','hand':'wrist',**{f'f{i}a':'hand' for i in(2,3,4,5)},**{f'f{i}b':f'f{i}a' for i in(2,3,4,5)},'thumb':'hand','thigh':'pelvis','shin':'thigh','foot':'shin'}
PA['lid']='head'
for s in'LR':BJ[BI['lid'+s]]=BJ[BI['eye'+s]]
BP=[-1 if PA[n[:-1] if n[-1] in'LR' else n] is None else BI.get(PA[n[:-1] if n[-1] in'LR' else n],BI.get(PA[n[:-1] if n[-1] in'LR' else n]+n[-1],-1)) for n in BN]
for n,j,p in zip(BN,BJ,BP):print(n,np.round(j,3),BN[p] if p>=0 else '-')
# ---- וריאציות ראש
rng=np.random.RandomState(11);DET=['nose/nose-volume','nose/nose-scale-vert','nose/nose-scale-horiz','nose/nose-hump','nose/nose-width1','nose/nose-width3','nose/nose-point-width','chin/chin-width','chin/chin-prominent','chin/chin-bones','chin/chin-height','mouth/mouth-scale-horiz','mouth/mouth-upperlip-volume','mouth/mouth-lowerlip-volume','cheek/@-cheek-bones','cheek/@-cheek-volume','cheek/@-cheek-inner','eyes/@-eye-scale','eyes/@-eye-height2','ears/@-ear-wing','ears/@-ear-scale','forehead/forehead-scale-vert','head/head-fat','head/head-scale-horiz','forehead/forehead-temple']
SHAPE=['head/head-oval','head/head-rectangular','head/head-square','head/head-invertedtriangular','head/head-round','head/head-triangular','head/head-diamond']
hw=np.clip(W[:,[BI[n] for n in('head','jaw','eyeL','eyeR','lidL','lidR')]].sum(1)+W[:,BI['neck']]*.0,0,1)
nk=W[:,BI['neck']];mask=np.clip(hw+nk*.5*(F[:,1]>BJ[BI['neck']][1]+.03),0,1)[:,None];mask[13380:]=np.where(F[13380:,1:2]>BJ[BI['head']][1]-.04,1,0)
VAR=[('caucasian',.85),('caucasian',.7),('caucasian',.8),('caucasian',.7),('caucasian',.75),('caucasian',.65),('caucasian',.9),('caucasian',.6),('african',.9),('african',.75),('african',.85),('african',.65),('african',.8),('asian',.85),('asian',.7),('mixed',.5)]
V=[]
for i,(e,w) in enumerate(VAR):
    o='african' if i%2 else 'asian';eth={'caucasian':w,o:1-w} if e=='caucasian' else {e:w,'caucasian':1-w} if e!='mixed' else {'african':.5,'caucasian':.5}
    p=body(eth);p+=target(SHAPE[rng.randint(len(SHAPE))],rng.uniform(.25,.7))
    for d in DET:
        a=np.clip(rng.normal(0,.36),-.8,.8);k=[d+('-incr' if a>0 else '-decr')];k=[k[0].replace('@',s) for s in'lr'] if '@' in d else k
        for q in k:
            if q in TG:p+=target(q,abs(a))
    if i%3==1:p+=target('head/head-age-incr',.35)
    p=fix(p);
    # מיישרים כך שבסיס הגולגולת זהה לכולם
    p+=J(F,'head')-J(p,'head');V.append((p-F)*mask)
EU='expression/units/caucasian/'
EX=[[('eye-left-closure',1),('eye-right-closure',1)],[('eyebrows-left-down',.9),('eyebrows-right-down',.9),('mouth-compression',.5),('mouth-depression',.35),('nose-compression',.3)],[('mouth-corner-puller',.9),('mouth-parling',.35),('eye-left-slit',.35),('eye-right-slit',.35)],[('eyebrows-left-inner-up',.9),('eyebrows-right-inner-up',.9),('mouth-depression',.8)],[('mouth-open',.8),('mouth-parling',.5)]]
XD=[sum(target(EU+k,w) for k,w in e)*S*mask for e in EX]
eyeJ=np.array([[J(F+d,'eye.L'),J(F+d,'eye.R')] for d in V])
# ---- חלקים
fv=b['faceVerts'].reshape(-1,4).astype(int);fu=b['faceUVs'].reshape(-1,4).astype(int);uv=b['uvs'].reshape(-1,2)
used={};LP=[];LW=[];parts={}
def vid(i):
    if i not in used:used[i]=len(LP);LP.append(F[i]);LW.append(W[i])
    return used[i]
def add(p,w):LP.append(p);LW.append(w);return len(LP)-1
def tri(fs,us):
    r=[]
    for f,u in zip(fs,us):
        r+=[(f[0],u[0]),(f[1],u[1]),(f[2],u[2])]
        if f[3]!=f[2] and f[3]!=f[0]:r+=[(f[0],u[0]),(f[2],u[2]),(f[3],u[3])]
    return r
def part(n,cs,UV,key):
    m={};vi=[];uu=[];ix=[]
    for c in cs:
        if c not in m:m[c]=len(vi);vi.append(key(c[0]));uu.append(UV[c[1]])
        ix.append(m[c])
    parts[n]={'v':np.array(vi),'uv':np.array(uu),'i':np.array(ix)};print(n,'verts',len(vi),'tris',len(ix)//3)
def prox(f):
    m,q=pack(f'proxies/{f}.pack');r=q['refs'].reshape(-1,3).astype(int);w=q['weights'].reshape(-1,3).astype(float);o=q['offsets'].reshape(-1,3).astype(float)
    sc=np.array([abs(C[a][k]-C[c][k])/d for k,(a,c,d) in enumerate(m['scale'])])*S
    FS=q['faceSizes'];X=q['faceVerts'].astype(int);U=q['faceUVs'].astype(int);st=len(X)//len(FS);X=X.reshape(-1,st);U=U.reshape(-1,st)
    if st==3:X=np.c_[X,X[:,2]];U=np.c_[U,U[:,2]]
    tr=FS==3;X=X.copy();U=U.copy();X[tr,3]=X[tr,2];U[tr,3]=U[tr,2]
    return dict(r=r,w=w,o=o*sc,X=X,U=U,uv=q['uvs'].reshape(-1,2),d=set(q['deleteVerts'].tolist()) if 'deleteVerts' in q else set(),p=(F[r]*w[:,:,None]).sum(1)+o*sc,W=(W[r]*w[:,:,None]).sum(1))
kneeY=BJ[BI['shinL']][1];CUT=kneeY+.062;SOCK=kneeY-.075
def normals(p,X):
    n=np.zeros_like(p);a=np.cross(p[X[:,1]]-p[X[:,0]],p[X[:,2]]-p[X[:,0]])
    for k in range(4):np.add.at(n,X[:,k],a)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9)
FN=normals(F,fv)
su=prox('outfit_male_casualsuit04');sh=prox('shoes_shoes05');ju=su['uv'];isS=np.array([ju[u][:,1].mean()>.6 for u in su['U']])
def clothes(n,o,sel,pfn=None):
    p=o['p'].copy();
    if pfn:p=pfn(p)
    m={}
    def key(i):
        if i not in m:m[i]=add(p[i],o['W'][i])
        return m[i]
    part(n,tri(o['X'][sel],o['U'][sel]),o['uv'],key)
def shirt(p):
    n=normals(p,su['X']);q=p+n*.006;hem=np.clip((BJ[BI['spine']][1]+.05-p[:,1])/.18,0,1)[:,None];q=q+n*hem*.02;q[:,1]-=np.clip(hem[:,0]*1.4,0,1)*.075;return q
WS=su['W'].copy()
for sd in'LR':WS[:,BI['pelvis']]+=WS[:,BI['thigh'+sd]];WS[:,BI['thigh'+sd]]=0
clothes('shirt',{**su,'W':WS},isS,shirt)
hipY=BJ[BI['thighL']][1]
def shorts(p):
    n=normals(p,su['X']);q=p+n*.004;s=np.where(p[:,0]>0,1,-1);k=np.clip((hipY+.02-p[:,1])/(hipY-CUT),0,1.0)
    a,z=BJ[BI['thighL']],BJ[BI['shinL']];t0=np.clip((a[1]-p[:,1])/(a[1]-z[1]),0,1)[:,None];ax=a*(1-t0)+z*t0;ax=ax*np.c_[s,np.ones(len(p)),np.ones(len(p))];r=(p-ax)*[1,0,1];l=np.linalg.norm(r,axis=1,keepdims=True)+1e-6
    q=q+r/l*(.004+k**1.1*.021)[:,None]*np.where(r[:,:1]*s[:,None]<0,.45,1);q[:,1]=np.maximum(q[:,1],CUT);return q
clothes('shorts',su,(~isS)&(su['p'][su['X']][:,:,1].max(1)>CUT+.002),shorts)
clothes('boots',sh,sh['p'][sh['X']][:,:,1].mean(1)<.118)
# גרביים מתוך עור הרגל
Y=F[fv][:,:,1];skin=(fv<13380).all(1)
rg=b['regions'][:NV]
shd=np.zeros(NV,bool);shd[[i for i in sh['d'] if i<NV and F[i,1]<.107]]=True
sel=skin&(Y.min(1)<SOCK)&~shd[fv].all(1);sv=np.unique(fv[sel]);sk={}
def skey(i):
    if i not in sk:
        q=F[i]+FN[i]*(.0065 if F[i,1]>.14 else 0);q[1]=min(q[1],SOCK);sk[i]=add(q,W[i])
    return sk[i]
tr=tri(fv[sel],fv[sel]);ang=np.arctan2(F[:,0]-np.where(F[:,0]>0,1,-1)*BJ[BI['shinL']][0],F[:,2]-BJ[BI['shinL']][2])/(2*np.pi)+.5;suv=np.c_[ang,np.clip((F[:,1]-.05)/(SOCK-.05),0,1)]
part('socks',tr,suv,skey)
# עור: מוחקים רק מה שמכוסה
cov=np.zeros(NV,bool)
for i in range(NV):
    y=F[i,1];cov[i]=(i in su['d'] and y>CUT+.035) or y<SOCK-.012
arm=W[:,[BI[x] for s in'LR' for x in('farm'+s,'wrist'+s,'hand'+s)]].sum(1)>.01;cov&=~arm|(F[:,1]<.0)
vis=lambda c:skin&~c[fv].any(1)
UVs=uv
def isl(f):return f
keep=vis(cov)
# בלי חלל הפה והשיניים הפנימיות: נשאר, זול
part('body',tri(fv[keep],fu[keep]),uv,vid)
st=prox('outfit_male_elegantsuit01');cs=np.zeros(NV,bool);cs[list(i for i in st['d'] if i<NV)]=True;cs|=(F[:,1]<.9)
hd=skin&~cs[fv].any(1);part('bodyS',tri(fv[hd],fu[hd]),uv,vid);clothes('suit',st,np.ones(len(st['X']),bool));dsh=prox('shoes_shoes04');clothes('dress',dsh,dsh['p'][dsh['X']][:,:,1].mean(1)<.095)
# חלקים שנצמדים לראש: נשמרים עם ההצמדה, ומחושבים בדפדפן לכל פנים
heads={}
def headp(n,f,ey=None):
    o=prox(f);base=len(LP);off=[]
    ids=[]
    for i in range(len(o['p'])):
        w=o['W'][i] if ey is None else np.eye(len(BN))[BI['eyeL' if o['p'][i,0]>0 else 'eyeR']]
        if ey is None and n not in('lash',):w=np.eye(len(BN))[BI['head']]
        ids.append(add(o['p'][i],w))
    heads[n]=dict(s=base,n=len(ids),r=np.array([[vid(k) for k in q] for q in o['r']]),w=o['w'],o=o['o']);part(n,tri(o['X'],o['U']),o['uv'],lambda i:ids[i])
headp('eyes','eyes_low-poly',1);headp('brow','eyebrows_eyebrow001');headp('brow2','eyebrows_eyebrow008');headp('lash','eyelashes_eyelashes01')
for h in('short01','short02','short03','afro01'):headp(h,'hair_'+h)
# ---- כתיבה
LP=np.array(LP);LW=np.array(LW);n=len(LP);B4=np.argsort(-LW,1)[:,:4];w4=np.take_along_axis(LW,B4,1);w4=w4/w4.sum(1,keepdims=True);w4=np.round(w4*255);w4[:,0]+=255-w4.sum(1)
out=bytearray();H={'bones':BN,'par':BP,'joints':np.round(BJ,4).tolist(),'n':n,'arrays':{},'parts':list(parts),'heads':{},'eyes':np.round(eyeJ,4).tolist(),'eth':[v[0] for v in VAR],'nx':len(EX),'cut':CUT,'sock':SOCK}
def put(k,a):
    while len(out)%4:out.append(0)
    H['arrays'][k]=[a.dtype.name,len(out),a.size];out.extend(a.tobytes())
Q=12000;put('pos',np.round(LP*Q).astype('<i2'));put('sb',B4.astype('u1'));put('sw',w4.astype('u1'))
inv=np.full(n,-1);
for k,v in used.items():inv[v]=k
VD=[np.where((inv>=0)[:,None],d[np.maximum(inv,0)],0) for d in V];XX=[np.where((inv>=0)[:,None],d[np.maximum(inv,0)],0) for d in XD];act=np.where((np.abs(np.array(VD+XX)).max((0,2))>1e-4))[0];put('mx',np.round(np.array(XX)[:,act]*Q*2).astype('<i2'));put('mi',act.astype('<u2'));put('md',np.round(np.array(VD)[:,act]*Q*2).astype('<i2'))
for k,p in parts.items():assert len(p['v'])<65536;put(k+'.v',p['v'].astype('<u2'));put(k+'.uv',np.round(np.clip(p['uv'],0,1)*65535).astype('<u2'));put(k+'.i',p['i'].astype('<u2'))
for k,h in heads.items():H['heads'][k]=[h['s'],h['n']];put(k+'.r',h['r'].astype('<u2'));put(k+'.w',h['w'].astype('<f4'));put(k+'.o',h['o'].astype('<f4'))
assert n<65536
hj=json.dumps(H,separators=(',',':')).encode();hj+=b' '*(-(8+len(hj))%4)
open(OUT+'human.bin','wb').write(b'VFH1'+struct.pack('<I',len(hj))+hj+out);print('verts',n,'morph',len(act),'bytes',len(out))
# ---- מרקמים
T=lambda f:Image.open(A+'textures/'+f)
def save(m,n,s,q=86):m.resize((s,s),Image.LANCZOS).save(OUT+n+'.webp',quality=q,method=6)
for n,f in(('skin0','young_caucasian_male_bare'),('skin1','young_caucasian_male2_bare'),('skin2','young_african_male_bare'),('skin3','young_asian_male_bare'),('skin4','middleage_caucasian_male_bare')):save(T(f'skin_{f}.jpg').convert('RGB'),n,2048,88)
for h in('short01','short02','short03','afro01'):
    m=T(f'hair_{h}_dye.png').convert('RGBA');save(m,h,1024 if h!='short03' else 512,80)
save(T('eyebrows_eyebrow001.png').convert('RGBA'),'brow',256);save(T('eyebrows_eyebrow008.png').convert('RGBA'),'brow2',256);save(T('eyelashes_eyelashes01.png').convert('RGBA'),'lash',256)
for e in('brown','darkbrown','blue','green','grey'):save(T(f'eyes_{e}.png').convert('RGB'),'eye_'+e,256)
save(T('outfit_male_casualsuit04_normal.jpg').convert('RGB'),'cloth_n',1024,88)
save(T('outfit_shoes05.jpg').convert('L').convert('RGB'),'boots',512)
save(T('outfit_shoes04.jpg').convert('RGB'),'dress',512)
save(T('outfit_male_elegantsuit01.jpg').convert('RGB'),'suit',1024)
json.dump({'shirtUV':[ [float(x) for x in f(ju[su['U'][isS]].reshape(-1,2),0)] for f in(np.min,np.max)]},sys.stdout)
