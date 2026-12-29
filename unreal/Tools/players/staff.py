# Clothes of the people beside the pitch, run by body.py when -VFKind=3 (SKM_Body_T: track top and trousers, bibs too) or 4 (SKM_Body_U: jacket, shirt, tie, trousers).
# The suit's lapels, collars, tie, pocket flaps and buttons are pieces of their own, laid on the jacket: tailor().
# Regions in UV3.y: 15 lapel, collar, flap, 16 shirt collar, 17 tie, 18 button, 7 jacket, 8 its sleeve, 10 suit trousers, 11 plain shoe, 12 track top, 13 its sleeve, 14 track trousers, 3 trainer.
axis=lambda s,z:(s*(9.3+2.1*(94.8-z)/44.7),2.7-.9*(94.8-z)/44.7)       # middle of a leg
WHOLE='/Game/MHTest/Built/H_A/Body/SKM_H_A_BodyMesh'                      # the same body; the player's own lost its hips under the shorts
def trousers(lod,suit):
    m=load(WHOLE,lod); v=verts(m); T=tris(m); drop(m,[i for i,t in enumerate(T) if max(v[k][2] for k in t)>103 or max(abs(v[k][0]) for k in t)>24 or any(isarm(v[k]) for k in t)])
    cut(m,11.5,True); cut(m,99.0,False); smooth(m,[10,4,1,0][lod] or 1,.35 if lod<3 else .01); grow(m,.9 if suit else 1.0,3); v=verts(m); hem=2.6 if suit else 4.4; new=[]
    R=(lambda z:8.3+(z>45)*(z-45)*.05) if suit else (lambda z:6.7+max(0,min(z,60)-14)*.045)   # half width the cloth hangs to
    for x,y,z in v:
        s=1 if x>0 else -1; z2=z if z>34 else 34-(34-z)*(34-hem)/(34-11.5)
        ax,ay=axis(s,z); r=math.hypot(x-ax,y-ay) or 1; w=max(0,min(1,(76-z)/18)); a=math.atan2(y-ay,(x-ax)*s)
        fold=.35*math.sin(z2*.42+2.2*a)*math.exp(-((z2-10)/11)**2)+.25*math.sin(z2*.5+a*1.5)*math.exp(-((z2-48)/7)**2)   # breaks over the shoe and at the knee
        want=max(r,R(z2))*.75+R(z2)*.25 if r<R(z2) else r; r2=r+(want-r)*w+fold*w; c=1-min(1,z2/40); q=max(0,(y-ay)/r)*max(0,(14-z2)/12)
        nx=ax+(x-ax)/r*r2
        if w>0 and nx*s<.35: nx=s*.35                                  # the legs do not grow into each other
        new.append((nx,ay+1.4*c+(y-ay)/r*r2,z2+q*(2.4 if suit else 1.6)))
    put(m,new); v=verts(m); T=tris(m); UV.set_num_uv_sets(m,4)
    def ang(p): ax,ay=axis(1 if p[0]>0 else -1,p[2]); return math.atan2(p[1]-ay,abs(p[0])-abs(ax))
    A=[ang(p) for p in v]
    for i,t in enumerate(T):
        a=[A[k] for k in t]
        if max(a)-min(a)>math.pi: a=[q+2*math.pi if q<0 else q for q in a]
        for ch in(0,1):
            u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(a[j]*.17,v[k][2]/50) if ch==0 else V2(a[j]*9,max(0,v[k][2]-hem)) for j,k in enumerate(t)]; UV.set_mesh_triangle_u_vs(m,ch,i,u,True)
    finish(m); return m
def top(lod,suit):
    m=outfit(lod); drop(m,[i for i,q in enumerate(mats(m)) if q!=1]); tuck(m,lod,7.5 if suit else None); v=verts(m); T=tris(m); col=set()
    for i,t in enumerate(T):
        for k,q in zip(t,[x for x in Q.get_triangle_u_vs(m,1,i) if isinstance(x,V2)]):
            if q.x<50: col.add(k)
    global NECK
    body=[k for k,p in enumerate(v) if abs(p[0])<24 and k not in col]; low=min(v[k][2] for k in body); foot_=Bins([(turn(v[k][0],v[k][1]-1),v[k][2]) for k in col],24,min,1); head_=Bins([(turn(v[k][0],v[k][1]-1),v[k][2]) for k in col],24,max,1); want=78.5 if suit else 87.5; k1=(112-want)/(112-low); new=list(v)
    for k,(x,y,z) in enumerate(v):
        if k in col:                                                   # the round neck becomes a collar that stands
            q=turn(x,y-1); b=max(0,min(1,(z-foot_(q)-.25)/max(.5,head_(q)-foot_(q)-.25))); up=(1.5 if suit else 2.8)*b; n=math.hypot(x,y-1) or 1; o=(.9 if suit else .55)*(1-b)-(.35*b); new[k]=(x+x/n*o,y+(y-1)/n*o,z+up); continue
        if abs(x)>24: continue
        z2=112-(112-z)*k1 if z<112 else z; t=max(0,min(1,(112-z2)/30)); f=1+((.045 if suit else .02)*t) + (0 if suit else -.035*max(0,min(1,(94-z2)/5)))
        n=math.hypot(x,y-1.5) or 1; o=(.9 if suit else .55)*max(0,min(1,(150-z2)/10)); x2,y2=x*f+x/n*o,1.5+(y-1.5)*f+(y-1.5)/n*o
        if suit and y>2:
            c=max(0,min(1,(z2-114)/32)); hw=7.4*c**.8; ax=abs(x2)
            if c>0:
                e=hw-ax; y2+=-1.0*max(0,min(1,e/1.0))+.55*math.exp(-((ax-hw-3)/3.2)**2)*min(1,c*4)      # the opening lies deeper, the lapels lie on top
            if z2<116: y2+=.35*(1 if x2>.8 else 0)
        if suit:                                                       # a padded shoulder, straight out from the neck, and a waist
            ax=abs(x2); s=1 if x2>0 else -1; pad=math.exp(-((ax-15.0)/5.5)**2)*max(0,min(1,(z2-136)/8)); z2+=.6*pad; x2+=s*.2*pad; wa=math.exp(-((z2-108)/8)**2); x2*=1-.03*wa
        new[k]=(x2,y2,z2)
    if suit:                                                           # the round neck of the shirt goes; what stood there is remembered for the collars
        NECK=(foot_,Bins([(turn(v[k][0],v[k][1]-1),math.hypot(v[k][0],v[k][1]-1)) for k in col],24,min,1)); put(m,new); drop(m,[i for i,t in enumerate(T) if all(k in col for k in t) or all(isarm(v[k]) for k in t) and min(along(v[k]) for k in t)>7.2]); finish(m); w=verts(m)
        if lod==0:
            for z in range(84,156,6): r=[p for p in w if abs(p[2]-z)<2 and abs(p[0])<5]; L('trunk z',z,'front',round(max([p[1] for p in r] or [0]),1),'back',round(min([p[1] for p in r] or [0]),1),'half width',round(max([abs(p[0]) for p in w if abs(p[2]-z)<2 and not isarm(p)] or [0]),1))
        L('top',lod,'suit'); return m
    put(m,new); finish(m); L('top',lod,'suit' if suit else 'track','low',round(low,1),'collar',len(col)); return m
def tailor(m,lod):                                                     # everything on a jacket that has an edge of its own
    v=verts(m); T=tris(m); nn=[[0,0,0] for _ in v]
    for t in T:
        a,b,c=(v[k] for k in t); e,f=sub(b,a),sub(c,a); q=(e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0])
        for k in t:
            for j in(0,1,2): nn[k][j]+=q[j]
    ks=[k for k,p in enumerate(v) if abs(p[0])<23 and ln(nn[k])>1e-6]; nn={k:unit(nn[k]) for k in ks}
    if sum(nn[k][1]*(v[k][1]-1.5) for k in ks if 100<v[k][2]<130)<0: nn={k:tuple(-x for x in n) for k,n in nn.items()}
    cell={}
    for k in ks: cell.setdefault((int(v[k][0]//5),int(v[k][1]//5),int(v[k][2]//5)),[]).append(k)
    def lay(p,off):                                                    # the point of the jacket under p, off cm above the cloth
        c=[int(x//5) for x in p]; R=1; l=[]
        while len(l)<6 and R<5: l=[k for x in range(-R,R+1) for y in range(-R,R+1) for z in range(-R,R+1) for k in cell.get((c[0]+x,c[1]+y,c[2]+z),())]; R+=1
        l=sorted((sum((x-y)**2 for x,y in zip(v[k],p)),k) for k in l)[:7]; w=[1/(d+.25) for d,_ in l]; W=sum(w); n=unit(tuple(sum(a*nn[k][j] for a,(_,k) in zip(w,l)) for j in(0,1,2)))
        h=sum(a*dot(sub(v[k],p),n) for a,(_,k) in zip(w,l))/W; return tuple(x+y*(h+off) for x,y in zip(p,n))
    fr=lambda x,z,off: lay((x,max([p[1] for k in ks for p in (v[k],) if abs(p[0]-x)<3.2 and abs(p[2]-z)<3.2 and p[1]>0] or [10]),z),off)
    out=[]                                                             # (points, triangles, uv1, region)
    def sheet(rows,reg,flip,ed):                                       # rows of points; ed(i,j): cm to the edge
        n=len(rows[0]); pts=[p for r in rows for p in r]; tr=[]; al=[0]
        for a,b in zip(rows,rows[1:]): al.append(al[-1]+ln(sub(b[n//2],a[n//2])))
        for i in range(len(rows)-1):
            for j in range(n-1): x=i*n+j; q=[(x,x+n,x+1),(x+1,x+n,x+n+1)]; tr+=[(a,c,b) for a,b,c in q] if flip else q
        out.append((pts,tr,[(ed(i,j),al[i]) for i in range(len(rows)) for j in range(n)],reg))
    st=(1,1.6,2.6,4)[lod]; N=lambda k:max(3,int(k/st)); foot_,rad=NECK
    hw=lambda z:7.4*max(0,min(1,(z-114)/32))**.8; ss=lambda t:(lambda q:q*q*(3-2*q))(max(0,min(1,t)))
    prof=[(-.07,-.55),(-.03,.35),(.04,.95),(.20,1.0),(.45,.82),(.75,.72),(.95,.70),(1.0,.45),(1.005,-.05)] if lod<2 else [(-.05,-.4),(.05,.6),(.5,.52),(1,.35),(1.005,-.05)]   # rolls over at the front edge, lies flat, has a thickness
    for s in(1,-1):
        rows=[]; U=N(26); wide=lambda z:7.6*ss((z-114)/20)               # lapel
        for i in range(U+1):
            u=i/U; row=[]
            for t,o in prof: z=114.6+u*(141.6-3.1*max(0,min(1,t))-114.6); x=hw(z)+wide(z)*t; row.append(fr(s*max(.4,x),z,o*(.35+.65*ss(u*5))))
            rows.append(row)
        W_=[wide(114.6+i/U*25) for i in range(U+1)]; sheet(rows,15,s<0,lambda i,j:max(0,min((1-prof[j][0])*W_[i],(1-i/U)*27)))
        rows=[]; A=N(18); F=N(8); ring_=[]                               # the jacket's collar, from the middle of the back to the notch
        for i in range(A+1):
            th=math.pi-(math.pi-1.0)*i/A; q=turn(s*math.sin(th),math.cos(th)); r=rad(q)+1.15; ring_.append(((s*r*math.sin(th),1+r*math.cos(th),foot_(q)+1.5),(s*math.sin(th),math.cos(th),-.25),4.3))
        a=ring_[-1]; e=(fr(s*(hw(142.4)+.1),142.4,.5),(s*.98,0,.02),4.9)
        for i in range(1,F+1): t=i/F; w=ss(t); ring_.append((tuple(x+(y-x)*t for x,y in zip(a[0],e[0])),unit(tuple(x+(y-x)*w for x,y in zip(a[1],e[1]))),a[2]+(e[2]-a[2])*t))
        cp=[(0,-.9),(.02,0),(.10,.30),(.30,.95),(.60,.85),(.93,.78),(1,.50),(1.01,-.05)]
        for i,(p,d,w) in enumerate(ring_):
            row=[]
            for t,o in cp:
                g=tuple(x+y*w*t for x,y in zip(p,d)); l=lay(g,o); k=ss(t/.30)*1.0; up=(p[0]+d[0]*w*t*.8,p[1]+d[1]*w*t*.8,p[2]+(-1.6 if t==0 else .15*math.sin(min(1,t*3)*math.pi))); row.append(tuple(x+(y-x)*k for x,y in zip(up,l)))
            rows.append(row)
        sheet(rows,15,s>0,lambda i,j:max(0,min((1-cp[j][0])*4.5,(len(ring_)-1-i)*.8)))
        rows=[]; C=N(22)                                                # the shirt's collar: a stand, folded over, with points
        for i in range(C+1):
            th=.03+(math.pi-.03)*i/C; f=math.exp(-((th-.03)/.46)**1.5); q=turn(s*math.sin(th),math.cos(th)); r=rad(q)+.05; z0=foot_(q)-.2; top=z0+3.5-.7*f; L_=3.5+2.9*f; row=[]
            for d,o,b in((0,0,0),(0,0,.5),(0,.02,1),(.04,.32,1),(.14,.62,1),(.45,.85,1),(.75,1.05,1),(1,1.2,1),(1.0,.95,1)):
                if o<.1: z=z0+(top-z0)*b; rr=r; t2=th
                else: z=top+.12-L_*d; rr=r+o+f*2.6*d; t2=th+f*.30*d*d
                p=(s*rr*math.sin(t2),1+rr*math.cos(t2),z)
                if o>.1 and d>.3 and math.cos(t2)>.3:                      # never through the breast under it
                    g=lay(p,.45 if d<1 or o>1 else .15); p=(p[0],max(p[1],g[1]),p[2]) if g[2]<151 else p
                row.append(p)
            rows.append(row)
        sheet(rows,16,s<0,lambda i,j:(9,9,9,9,2.6,1.7,.8,0,0)[j] if i else (.8 if j<4 else 0))
        fl=[(-.02,-.1),(.0,.42),(.12,.46),(.5,.44),(.93,.44),(1,.28),(1.01,-.05)]; rows=[]; H=N(9)     # flap of the pocket
        for i in range(H+3):
            i2=max(0,min(H,i-1)); x=8.4+9.8*i2/H; c=.6*max(0,abs(i2/H*2-1)-.8)/.2; z1=97.6-(x-14)*.09
            rows.append([fr(s*x,z1-(5.0-c)*t,o if 0<i<H+2 else -.1) for t,o in fl])
        sheet(rows,15,s<0,lambda i,j,H=H:max(0,min((1-fl[j][0])*5 if fl[j][0]>.1 else 5,min(i-1,H+1-i)*9.8/H)))
    # the tie: a knot with a dimple under it, then the blade over the shirt
    K=[(x/4) for x in range(-4,5)] if lod<2 else [-1,0,1]; rows=[]; B_=N(26)
    for i in range(B_+1):
        z=144.6-29.4*i/B_; w=min(1.5+2.7*ss(i/B_*1.05)**.8,hw(z)+.5); dim=.5*math.exp(-((143.6-z)/3.2)**2); dn=ss((121-z)/5)
        rows.append([fr(k*w,z,-.30*dn+(.40+.42*(1-.7*dn)*math.sqrt(max(0,1-k*k))-dim*math.exp(-(k/.33)**2) if abs(k)<1 else .05)) for k in K])
    sheet(rows,17,False,lambda i,j:(1-abs(K[j]))*3); rows=[]
    yk=fr(0,145.5,0)[1]
    for i in range(9):
        t=i/8; z=150.7-6.5*t; w=(2.65-1.0*t)*(1 if 0<i<8 else .72); b=(1.75-.3*t)*math.sin(math.pi*(.18+.72*t))**.5*(1 if 0<i<8 else .4); y=yk-.35+(145.5-z)*.42
        rows.append([(math.sin(a)*w*(1+.18*math.cos(a)**2),y+math.cos(a)*b+.2,z+(.25*math.cos(a) if i==0 else 0)) for a in [math.pi*(-.62+1.24*j/10) for j in range(11)]])
    sheet(rows,17,False,lambda i,j:2)
    for z in(111.6,102.2):                                              # buttons
        c=fr(-.9,z,.35); n=unit(sub(fr(-.9,z,1.35),c)); a=unit((n[1],-n[0],0)); b=(n[1]*a[2]-n[2]*a[1],n[2]*a[0]-n[0]*a[2],n[0]*a[1]-n[1]*a[0]); S=(16,10,6,5)[lod]
        rows=[[tuple(c[q]+n[q]*h+(a[q]*math.cos(2*math.pi*j/S)+b[q]*math.sin(2*math.pi*j/S))*r for q in(0,1,2)) for r,h in((.98,-.3),(1.0,.12),(.90,.27),(.72,.24),(.64,.15),(.02,.15))] for j in range(S+1)]
        sheet(rows,18,True,lambda i,j:(0,0,.1,.28,.36,1)[j])
    g=None; reg=[]
    for pts,tr,uv,r in out:
        q=make(pts,tr); assert len(tris(q))==len(tr); UV.set_num_uv_sets(q,4); uvs(q,0,lambda k:(uv[k][1]/50+.013*uv[k][0],uv[k][0]/50+pts[k][0]/200),tr); uvs(q,1,lambda k:uv[k],tr); reg+=[r]*len(tr)
        BW.transfer_bone_weights_from_mesh(m,q); BW.copy_bones_from_mesh(m,q); finish(q)
        if g is None: g=q
        else: ED.append_mesh(g,q,ID)
    L('tailor',lod,'pieces',len(out),'tris',len(reg)); return g,reg
def sleeve(lod,s,suit):
    end=LU+LF-(1.2 if suit else 1.0); q=tube(lod,s,1.5,end,.5,WHOLE if suit else None)
    if suit: smooth(q,[14,6,2,1][lod],.4)                              # cloth does not show every muscle
    v=verts(q); new=[]
    for p in v:
        t=along(p); c=tuple(a+u*t for a,u in zip(SH,UA)) if t<=LU else tuple(a+u*(t-LU) for a,u in zip(EL,FA)); c=(c[0]*s,c[1],c[2]); r=sub(p,c); n=ln(r) or 1
        k=max(0,min(1,(t-(-1 if suit else 1.5))/(5 if suit else 9))); j=.5+.5*math.sin(t*.9+math.atan2(r[1],r[2])*2); g=k*((1.15-.45*max(0,min(1,(t-LU)/LF)) if suit else .6)+(.75 if suit else .4)*(j**2.2 if suit else j)*math.exp(-((t-LU)/6)**2)+(.16*math.exp(-((t-6)/4)**2)+.30*j**2*math.exp(-((t-end+9)/5)**2) if suit else 0)); cu=max(0,min(1,(t-end+5)/3)); g*=1-(.1 if suit else .75)*cu; new.append(tuple(a+b*(1+g/n) for a,b in zip(c,r)))
    put(q,new); v=verts(q); T=tris(q); UV.set_num_uv_sets(q,4)
    uvs(q,0,lambda k:(math.atan2(v[k][1]-along(v[k])*.15,v[k][2]-110)*.35,along(v[k])/50),T); uvs(q,1,lambda k:(99,max(0,end-along(v[k]))),T); finish(q); return q
def dressed(kind,lod):
    t0=time.time(); suit=kind==4; m=top(lod,suit); UV.set_num_uv_sets(m,4); piece=tailor(m,lod) if suit else None; reg=[7 if suit else 12]*len(tris(m)); parts=[]
    f=feet(lod); I=mats(f); drop(f,[i for i,q in enumerate(I) if q!=1]); parts.append((f,11 if suit else 3)); parts.append((trousers(lod,suit),10 if suit else 14))
    for s in(1,-1): parts.append((sleeve(lod,s,suit),8 if suit else 13))
    for q,r in parts: UV.set_num_uv_sets(q,4); n0=len(tris(m)); reg+=[r]*len(tris(q)); ED.append_mesh(m,q,ID); assert len(tris(m))==len(reg),(r,len(tris(m)),len(reg))
    if suit: q,r=piece; ED.append_mesh(m,q,ID); reg+=r
    n=len(reg); sk=bare(lod,1); v=verts(sk); T=tris(sk); drop(sk,[i for i,t in enumerate(T) if min(v[k][2] for k in t)<110 and not any(isarm(v[k]) or abs(v[k][0])>26 for k in t)]); UV.set_num_uv_sets(sk,4); ED.append_mesh(m,sk,ID)
    T=tris(m); assert len(T)>=n,(len(T),n); reg+=[9]*(len(T)-n); mend(m,reg,lod); v=verts(m)
    for i,t in enumerate(T):
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(v[k][0]/100,v[k][2]/100) for k in t]; UV.set_mesh_triangle_u_vs(m,2,i,u,True)
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(v[k][1]/100,reg[i]) for k in t]; UV.set_mesh_triangle_u_vs(m,3,i,u,True)
    setmats(m,[0]*n+[1]*(len(T)-n)); L('staff',kind,'lod',lod,'cloth tris',n,'skin tris',len(T)-n,round(time.time()-t0,1),'s'); return m
