# /Game/VF/Players/SKM_Body_S, _L, _K: one shared athletic body in its kit with short sleeves, long sleeves, and a goalkeeper's gloves.
# Section 0 is the whole kit (one material), section 1 the bare skin. UV1 distances to seams, UV2 bind x,z in metres, UV3 bind y and region:
# 0 shorts, 1 shirt, 2 sock, 3 boot, 4 stud, 5 glove, 6 long sleeve.
import unreal, math, traceback, time, os, sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0].endswith('.py') else __file__)),'kit.py'),encoding='utf-8').read())
OUT='/Game/VF/Players/'; BODY=B+'Body/SKM_Player2_BodyMesh'
SH,EL,WR=(18.3,-2.0,144.4),(36.0,-1.2,121.2),(50.1,16.0,104.3)
sub=lambda a,b:tuple(x-y for x,y in zip(a,b)); dot=lambda a,b:sum(x*y for x,y in zip(a,b)); ln=lambda a:math.sqrt(dot(a,a)); unit=lambda a:tuple(x/ln(a) for x in a)
UA,FA=unit(sub(EL,SH)),unit(sub(WR,EL)); LU,LF=ln(sub(EL,SH)),ln(sub(WR,EL))
def along(p):                                                          # cm along the arm from the shoulder, elbow at LU, wrist at LU+LF
    q=(abs(p[0]),p[1],p[2]); a=dot(sub(q,SH),UA); b=dot(sub(q,EL),FA); return LU+b if b>0 and a>LU*.8 else min(a,LU)
def isarm(p):                                                          # near the line shoulder, elbow, wrist; the hip is as far out as the arm and must not count
    if abs(p[0])<=19 or p[2]<=80: return False
    t=along(p); c=tuple(a+u*t for a,u in zip(SH,UA)) if t<LU else tuple(a+u*(t-LU) for a,u in zip(EL,FA)); return ln(sub((abs(p[0]),p[1],p[2]),c))<(15 if t>LU+LF else 12)
def slab(m,s,at,keep_hand):                                            # clean cut across the forearm, `at` cm along it
    c=tuple(e+f*(at-LU) for e,f in zip(EL,FA)); d=(FA[0]*s,FA[1],FA[2]); rot=unreal.MathLibrary.make_rot_from_z(V(*d))
    o=unreal.GeometryScriptMeshPlaneCutOptions(); o.fill_holes=False; o.fill_spans=False; o.flip_cut_side=keep_hand
    G('MeshBooleans').apply_mesh_plane_cut(m,unreal.Transform(location=V(c[0]*s,c[1],c[2]),rotation=rot),o); G('MeshRepair').compact_mesh(m)
def tube(lod,s,t0,t1,d,body=None):                                    # the player's own body has no arm under the short sleeve; the suit takes the whole one
    m=load(body or BODY,lod); v=verts(m); T=tris(m); drop(m,[i for i,t in enumerate(T) if min(v[k][0]*s for k in t)<19 or min(v[k][2] for k in t)<80 or max(along(v[k]) for k in t)<t0 or min(along(v[k]) for k in t)>t1+4 or not all(isarm(v[k]) for k in t)])
    slab(m,s,t1,False); smooth(m,[8,3,1,0][lod] or 1,.3 if lod<3 else .01); grow(m,d,2); return m
def hands(lod,s):
    m=load(BODY,lod); v=verts(m); T=tris(m); w=LU+LF-5; drop(m,[i for i,t in enumerate(T) if min(v[k][0]*s for k in t)<19 or min(v[k][2] for k in t)<80 or max(along(v[k]) for k in t)<w-3 or not all(isarm(v[k]) for k in t)])
    slab(m,s,w,True); smooth(m,[6,2,1,1][lod],.25); grow(m,.32,2); v=verts(m)
    def cuff(p):                                                       # the cuff goes over the sleeve
        t=along(p); k=max(0,min(1,(LU+LF+1.5-t)/3)); c=tuple(e+f*(t-LU) for e,f in zip(EL,FA)); c=(c[0]*s,c[1],c[2]); r=sub(p,c); n=ln(r) or 1; return tuple(a+b*(1+.75*k/n) for a,b in zip(c,r))
    put(m,[cuff(p) for p in v]); return m
def bare(lod,sleeve):
    m=skin(lod)
    if sleeve:
        v=verts(m); T=tris(m); lim=LU+LF-(2.5 if sleeve==1 else -99); drop(m,[i for i,t in enumerate(T) if all(isarm(v[k]) or abs(v[k][0])>19 and v[k][2]>80 for k in t) and max(along(v[k]) for k in t)<lim])
        if sleeve==2: v=verts(m); T=tris(m); drop(m,[i for i,t in enumerate(T) if max(v[k][2] for k in t)>80])
    return m
def tuck(m,lod,stop=None,deep=False):                                                       # with long sleeves the rim of the short sleeve dives under the long one
    b=load(BODY if stop is None and not deep else WHOLE,min(lod+1,3)); mid=lambda p:(lambda t,s:(t,sub(p,tuple(q*(s if i==0 else 1) for i,q in enumerate(tuple(a+u*t for a,u in zip(SH,UA)) if t<=LU else tuple(a+u*(t-LU) for a,u in zip(EL,FA)))))))(along(p),1 if p[0]>0 else -1)
    arm=[(p[0]>0,)+mid(p) for p in verts(b) if isarm(p)]; arm=[(s,t,ln(r),unit(r)) for s,t,r in arm if t<LU+4 and ln(r)>.5]; v=verts(m); I=mats(m); st=set(k for t,i in zip(tris(m),I) if i==1 for k in t)
    sl=[(k,)+mid(v[k]) for k in st if isarm(v[k])]; end={s:max(t for k,t,r in sl if (v[k][0]>0)==s) if stop is None else stop for s in(True,False)}
    for k,t,r in sl:
        s=v[k][0]>0; w=max(0,min(1,(t-1)/7.5 if deep else (t-end[s]+9)/7)); w=w*w*(3-2*w)
        if w<=0 or ln(r)<.5: continue
        u=unit(r); rb=min(arm,key=lambda a:(9e9 if a[0]!=s else (a[1]-t)**2+60*(1-dot(a[3],u))))[2]; R=ln(r); g=(R*(1-w)+(rb-.1 if deep else rb+.25)*w)/R; v[k]=tuple(p+(g-1)*q for p,q in zip(v[k],r))
    put(m,v); gone=0
    if deep:                                                           # the hidden end goes: lying close under the long sleeve it came through as dark patches
        far=set(k for k,t,r in sl if t>9.5); bad=[i for i,(t,q) in enumerate(zip(tris(m),I)) if q==1 and all(k in far for k in t)]; gone=len(bad); drop(m,bad)
    finish(m); L('sleeve tucked',lod,len(sl),'end',[round(x,1) for x in end.values()],'hidden end removed',gone)
def mend(m,reg,lod):                                                   # a sleeve beside the hip took weights of the thigh; the two edges of a side seam moved apart
    r=BW.get_all_bones_info(m); r=next(x for x in(r if isinstance(r,tuple) else(r,)) if isinstance(x,(list,unreal.Array))); bn=[str(b.name) for b in r]; leg=set(i for i,n in enumerate(bn) if n.startswith(('pelvis','thigh','calf','foot','ball')))
    get=lambda q,k:{w.bone_index:w.weight for w in next(x for x in BW.get_vertex_bone_weights(q,k) if isinstance(x,(list,unreal.Array)))}
    def put_w(k,d):
        d=dict(sorted(d.items(),key=lambda x:-x[1])[:8]); t=sum(d.values()) or 1; l=[]
        for i,w in d.items(): x=unreal.GeometryScriptBoneWeight(); x.bone_index=i; x.weight=w/t; l.append(x)
        BW.set_vertex_bone_weights(m,k,l)
    v=verts(m); W={k:get(m,k) for k,p in enumerate(v) if abs(p[0])>24 and 80<p[2]<125}; bad=[k for k,d in W.items() if sum(w for i,w in d.items() if i in leg)>.02]; good=[k for k in W if k not in set(bad)]
    for k in bad:
        n=sorted(good,key=lambda g:sum((x-y)**2 for x,y in zip(v[g],v[k])))[:4]; d={}
        for g in n:
            c=1/(sum((x-y)**2 for x,y in zip(v[g],v[k]))+.05)
            for i,w in W[g].items(): d[i]=d.get(i,0)+w*c
        put_w(k,d)
    T=tris(m); edge={}
    for t,q in zip(T,reg):
        if q==0:
            for a,b in zip(t,t[1:]+t[:1]): e=(min(a,b),max(a,b)); edge[e]=edge.get(e,0)+1
    rim=sorted(set(k for e,c in edge.items() if c==1 for k in e if v[k][2]<92)); done=set(); far=0; n=0; new=list(v)
    for k in rim:
        if k in done: continue
        g=[j for j in rim if j not in done and sum((x-y)**2 for x,y in zip(v[j],v[k]))<.7**2 and (j==k or (min(j,k),max(j,k)) not in edge)]
        if len(g)<2: continue
        done|=set(g); d={}; n+=1
        for j in g:
            for i,w in get(m,j).items(): d[i]=d.get(i,0)+w
        p=tuple(sum(v[j][c] for j in g)/len(g) for c in(0,1,2))
        for j in g: put_w(j,d); new[j]=p
    put(m,new); L('mended',lod,'sleeve points',len(bad),'of',len(W),'seam places',n,'rim',len(rim))
def build(kind,lod):
    t0=time.time(); m=outfit(lod)
    if kind: tuck(m,lod,None,True)
    reg=[(i,) for i in mats(m)]; reg=[r[0] for r in reg]
    UV.set_num_uv_sets(m,4); parts=[]
    f=feet(lod); parts.append((f,[2+i for i in mats(f)])); parts.append(gusset(m,lod))
    if kind:
        for s in(1,-1):
            q=tube(lod,s,1.5,LU+LF-1.5,.62,WHOLE); v=verts(q); T=tris(q); UV.set_num_uv_sets(q,4)
            uvs(q,0,lambda k:(math.atan2(v[k][1]-along(v[k])*.15,v[k][2]-110)*.35,along(v[k])/50),T); uvs(q,1,lambda k:(99,max(0,LU+LF-1.5-along(v[k]))),T); finish(q); parts.append((q,[6]*len(T)))
        if kind==2:
            for s in(1,-1):
                q=hands(lod,s); v=verts(q); T=tris(q); UV.set_num_uv_sets(q,4); uvs(q,1,lambda k:(99,max(0,along(v[k])-(LU+LF-5))),T); finish(q); parts.append((q,[5]*len(T)))
    for q,r in parts:
        UV.set_num_uv_sets(q,4); ED.append_mesh(m,q,ID); reg+=r
    n=len(reg); sk=bare(lod,kind); UV.set_num_uv_sets(sk,4); ED.append_mesh(m,sk,ID); T=tris(m); v=verts(m); assert len(T)>=n,(len(T),n)
    reg+=[9]*(len(T)-n)
    mend(m,reg,lod); v=verts(m)
    for i,t in enumerate(T):
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(v[k][0]/100,v[k][2]/100) for k in t]; UV.set_mesh_triangle_u_vs(m,2,i,u,True)
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(v[k][1]/100,reg[i]) for k in t]; UV.set_mesh_triangle_u_vs(m,3,i,u,True)
    setmats(m,[0]*n+[1]*(len(T)-n)); L('body',kind,'lod',lod,'kit tris',n,'skin tris',len(T)-n,round(time.time()-t0,1),'s'); return m
def asset(ms,name):
    p=OUT+name
    if E.does_asset_exist(p): E.delete_asset(p)
    o=unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); g=unreal.load_asset('/Engine/EngineMaterials/DefaultMaterial'); o.materials={'Kit':g,'Skin':g}; o.use_mesh_bone_proportions=True
    a,r=G('NewAssetUtils').create_new_skeletal_mesh_asset_from_mesh_lods(ms,SKEL,p,o); L(name,r); E.save_loaded_asset(a,False)
SKEL='/Game/VF/Players/SK_Player'
if not E.does_asset_exist(SKEL):
    E.duplicate_asset(unreal.load_asset(BODY).skeleton.get_path_name().split('.')[0],SKEL)
    E.save_asset(SKEL,False)
SKEL=unreal.load_asset(SKEL); CMD=unreal.SystemLibrary.get_command_line()
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0].endswith('.py') else __file__)),'staff.py'),encoding='utf-8').read())
for k,n in enumerate(('SKM_Body_S','SKM_Body_L','SKM_Body_K','SKM_Body_T','SKM_Body_U')):          # -VFKind=1 makes only that one, so three can run at once
    if '-VFKind=' in CMD and '-VFKind=%d'%k not in CMD: continue
    try: asset([(dressed if k>2 else build)(k,l) for l in range(4)],n)
    except Exception: L('FAILED',n,traceback.format_exc().replace('\n',' | '))
L('DONE')
