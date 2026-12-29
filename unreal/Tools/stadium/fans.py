# The people and the seats of the stands: /Game/VF/Stadium/SM_Fan_0..9 and SM_Seat, static meshes with four levels, made from the players' own body.
# A fan holds two poses: the mesh is the first, UV1 and UV2.x lead every point to the second. UV2.y is the region, see M_Fan in mats.py.
# From about 30 pixels a metre down a fan is a card, painted by cards.mjs from the finest figure: fans.py -VFCards, then cards.mjs, then mats.py, then fans.py.
import unreal, math, traceback, time, random, json, os
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; V=unreal.Vector; V2=unreal.Vector2D
G=lambda n:getattr(unreal,'GeometryScript_'+n)
Q,LI,ED,MA,NO,UV,BW=G('MeshQueries'),G('List'),G('MeshEdits'),G('Materials'),G('Normals'),G('UVs'),G('BoneWeights'); ID=unreal.Transform()
try: unreal.load_module('StaticMeshEditor')
except Exception as e: L('module',e)
CARDS='C:/Users/liamm/Documents/Unreal Projects/VailerMatch/Import/Stadium/cards/'; P_='/Game/VF/Players/'; O='/Game/VF/Stadium/'; CMD=unreal.SystemLibrary.get_command_line()
def load(p,lod):
    m=unreal.new_object(unreal.DynamicMesh); r=unreal.GeometryScriptMeshReadLOD(); r.lod_index=lod
    G('AssetUtils').copy_mesh_from_skeletal_mesh(unreal.load_asset(p),m,unreal.GeometryScriptCopyMeshFromAssetOptions(),r); G('MeshRepair').compact_mesh(m); return m
verts=lambda m:[(p.x,p.y,p.z) for p in LI.convert_vector_list_to_array(Q.get_all_vertex_positions(m,False)[1])]
tris=lambda m:[(t.x,t.y,t.z) for t in LI.convert_triangle_list_to_array(Q.get_all_triangle_indices(m,False)[1])]
mats=lambda m:list(LI.convert_index_list_to_array(MA.get_all_triangle_material_i_ds(m)[1]))
def put(m,v): ED.set_all_mesh_vertex_positions(m,LI.convert_array_to_vector_list([V(*p) for p in v]))
def setmats(m,ids): MA.enable_material_i_ds(m); MA.set_all_triangle_material_i_ds(m,LI.convert_array_to_index_list(ids,unreal.GeometryScriptIndexType.MATERIAL_ID))
def drop(m,bad):
    if bad: ED.delete_selected_triangles_from_mesh(m,G('MeshSelection').convert_index_array_to_mesh_selection(m,bad,unreal.GeometryScriptMeshSelectionType.TRIANGLES)[1]); G('MeshRepair').compact_mesh(m)
def tuv(m,ch,f,T):
    for i,t in enumerate(T):
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(*f(i,k)) for k in t]; UV.set_mesh_triangle_u_vs(m,ch,i,u,True)
def getuv(m,ch,i):
    return next(x for x in Q.get_triangle_u_vs(m,ch,i) if isinstance(x,V2))
# ---- small vector maths, matrices as rows
def rx(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return((1,0,0),(0,c,-s),(0,s,c))
def ry(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return((c,0,s),(0,1,0),(-s,0,c))
def rz(d): a=math.radians(d); c,s=math.cos(a),math.sin(a); return((c,-s,0),(s,c,0),(0,0,1))
mv=lambda m,p:tuple(sum(a*b for a,b in zip(r,p)) for r in m)
mm=lambda a,b:tuple(tuple(sum(a[i][k]*b[k][j] for k in range(3)) for j in range(3)) for i in range(3))
sub=lambda a,b:tuple(x-y for x,y in zip(a,b)); add=lambda a,b:tuple(x+y for x,y in zip(a,b)); dot=lambda a,b:sum(x*y for x,y in zip(a,b))
unit=lambda a:(lambda n:tuple(x/n for x in a))(math.sqrt(dot(a,a)) or 1)
def between(a,b):
    a,b=unit(a),unit(b); c=dot(a,b); x=(a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    if c<-.9999: return rx(180)
    k=1/(1+c); return((c+x[0]*x[0]*k,x[0]*x[1]*k-x[2],x[0]*x[2]*k+x[1]),(x[1]*x[0]*k+x[2],c+x[1]*x[1]*k,x[1]*x[2]*k-x[0]),(x[2]*x[0]*k-x[1],x[2]*x[1]*k+x[0],c+x[2]*x[2]*k))
r=BW.get_all_bones_info(load(P_+'SKM_Body_L',3)); r=next(x for x in(r if isinstance(r,tuple) else(r,)) if isinstance(x,(list,unreal.Array)))
BN=[str(b.name) for b in r]; PAR=[b.parent_index for b in r]; J=[(lambda t:(t.x,t.y,t.z))(b.world_transform.translation) for b in r]; BI={n:i for i,n in enumerate(BN)}
def pose(d):
    """d: hip height, forward, lean, twist, head (nod, turn), arms per side (upper, fore) directions, legs per side (thigh, shin) directions, y forward"""
    R=[None]*len(BN); T=[None]*len(BN); I=((1,0,0),(0,1,0),(0,0,1)); want={}
    lean=mm(rz(d.get('twist',0)),rx(-d.get('lean',0)))
    for i in range(1,6): want['spine_%02d'%i]=mm(rz(d.get('twist',0)*i/5),rx(-d.get('lean',0)*(.35+.65*i/5)))
    hd=d.get('head',(0,0)); want['neck_01']=mm(rz(hd[1]*.4),rx(-d.get('lean',0)*.6-hd[0]*.4)); want['head']=mm(rz(hd[1]),rx(-hd[0]))
    for s,sx in(('_l',1),('_r',-1)):
        a=d['arm'+s]; g=d['leg'+s]; fl=lambda v:(v[0]*sx,v[1],v[2])
        for b,c,v in(('upperarm','lowerarm',a[0]),('lowerarm','hand',a[1]),('thigh','calf',g[0]),('calf','foot',g[1])):
            want[b+s]=between(sub(J[BI[c+s]],J[BI[b+s]]),fl(v))
        want['foot'+s]=I
    root=BI['pelvis']; at0=add(J[root],(0,d.get('fwd',0),d['hip']-J[BI['thigh_l']][2]))
    for i,n in enumerate(BN):
        p=PAR[i]
        if i==root: R[i]=I; T[i]=at0
        elif p<0 or R[p] is None or p<root: R[i]=I; T[i]=J[i]
        else: T[i]=add(T[p],mv(R[p],sub(J[i],J[p]))); R[i]=want.get(n,R[p])
    return R,T
def skin(m,po,vs,top=()):
    R,T=po; out=[]
    for k,p in enumerate(vs):
        w=BW.get_vertex_bone_weights(m,k); w=next((x for x in(w if isinstance(w,tuple) else(w,)) if isinstance(x,(list,unreal.Array))),[]); q=[0,0,0]; s=0
        for e in w:
            i=e.bone_index
            if vs[k][2]<116 and abs(vs[k][0])<30 and (k in top and not BN[i].startswith(('pelvis','spine')) or not BN[i].startswith(('pelvis','spine','thigh','calf'))) and vs[k][2]>74: i=BI['pelvis']   # a hem does not follow the thigh
            elif abs(vs[k][0])>27 and BN[i].startswith(('pelvis','thigh','calf','spine')): i=BI['lowerarm_l' if vs[k][0]>0 else 'lowerarm_r']   # nor a sleeve the thigh beside it
            z=add(T[i],mv(R[i],sub(p,J[i]))); s+=e.weight
            for c in range(3): q[c]+=z[c]*e.weight
        out.append(tuple(c/s for c in q) if s else p)
    return out
SITL=((.16,1,-.03),(.03,-.34,-1)); STDL=((.09,.02,-1),(.03,-.03,-1))
sit=lambda **k:dict(dict(hip=51,fwd=-4,lean=6,leg_l=SITL,leg_r=((.2,1,-.02),(.05,-.16,-1)),arm_l=((.28,.28,-1),(-.18,1,-.35)),arm_r=((.28,.24,-1),(-.12,1,-.38))),**k)
std=lambda **k:dict(dict(hip=93,fwd=17,lean=2,leg_l=STDL,leg_r=((.12,-.01,-1),(.05,-.04,-1)),arm_l=((.2,.05,-1),(.05,.35,-1)),arm_r=((.2,.0,-1),(.02,.3,-1))),**k)
CLAP=((.32,.55,-.75),(-.62,.72,.42)); UP=((.45,.12,1),(.12,.1,1)); FIST=((.35,.4,.9),(-.1,.25,1)); FOLD=((.22,.35,-1),(-1,.42,.12)); HEADH=((.95,.35,.5),(-.75,-.1,.75)); HOLD=((.6,.25,1),(.35,.05,1)); LEANF=((.12,.75,-.7),(-.25,.6,-.75)); PHONE=((.16,.4,-1),(-.35,1,.3))
# head, hair, wide, coat, long hair, scarf, base pose, other pose, clap (hands while in base, in other)
FANS=[('P','s0',1.00,0,0,0,sit(),std(arm_l=UP,arm_r=UP,head=(-12,0)),0,0),
 ('A','q0',1.04,1.2,0,0,sit(lean=24,head=(-8,0),arm_l=LEANF,arm_r=LEANF),std(arm_l=CLAP,arm_r=CLAP),0,1),
 ('H','h0',1.00,.6,0,0,sit(arm_l=CLAP,arm_r=CLAP,head=(0,12)),std(arm_l=((.25,.1,-1),(.05,.6,-.6)),arm_r=FIST,head=(-6,-8)),1,0),
 ('B','w',1.06,1.6,0,1,sit(head=(4,-14)),std(arm_l=HOLD,arm_r=HOLD,head=(-8,0)),0,0),
 ('C','s1',.92,.5,1,0,sit(lean=2,arm_l=((.2,.35,-1),(-.45,.9,-.2)),arm_r=((.2,.35,-1),(-.4,.9,-.25))),std(arm_l=CLAP,arm_r=CLAP),0,1),
 ('I','',1.08,1.8,0,0,sit(arm_l=FOLD,arm_r=FOLD,lean=0,head=(6,8)),std(arm_l=UP,arm_r=FIST,head=(-10,0)),0,0),
 ('G','s1',.93,1.0,1,1,sit(arm_l=CLAP,arm_r=CLAP,twist=8),std(arm_l=UP,arm_r=UP,head=(-14,0)),1,0),
 ('E','c',1.02,1.4,0,0,sit(arm_l=PHONE,arm_r=((.28,.24,-1),(-.12,1,-.38)),head=(20,0)),std(arm_l=HEADH,arm_r=HEADH),0,0),
 ('J','s0',1.03,1.0,0,0,std(arm_l=FOLD,arm_r=FOLD),std(arm_l=UP,arm_r=UP,head=(-12,0)),0,0),
 ('P','q1',1.00,1.4,0,1,std(head=(3,14)),std(arm_l=CLAP,arm_r=CLAP),0,1)]
TRI=((1500,500,150,50),(1100,220,44,16),(420,90,26,10))                # body, head, hair; each part has its own share or the face goes first
def person(h,hair,wide,coat,long_,scarf,lod):
    m=load(P_+'SKM_Body_L',min(2,lod+1)); T=tris(m); reg=[]
    for i in range(len(T)): u=getuv(m,3,i); reg.append(int(round(u.y)))
    v=verts(m); mid=lambda t,c:sum(v[k][c] for k in t)/3
    new=[1 if q in(1,6) else 2 if q==3 else 0 if q in(0,2) else -1 if q==4 or q==9 and (57<mid(t,2)<82 or 82<=mid(t,2)<143 and abs(mid(t,0))<30 or 143<=mid(t,2)<153 and math.hypot(mid(t,0),mid(t,1))>7.4) else (3 if mid(t,2)>80 else 0) for q,t in zip(reg,T)]
    # trousers: legs swell to the width of the shorts and close over the shoes; the coat stands off the body
    leg=set(k for t,q in zip(T,new) if q==0 for k in t); top=set(k for t,q in zip(T,new) if q==1 for k in t); out=[]
    for k,p in enumerate(v):
        x,y,z=p
        if k in leg and z<74: s=1 if x>0 else -1; cx,cy=s*(9.3+2.1*(94.8-z)/44.7),2.7-.9*(94.8-z)/44.7; d=math.hypot(x-cx,y-cy) or 1; g=1+(1.9+.9*max(0,(26-z)/26))/d; x,y=cx+(x-cx)*g,cy+(y-cy)*g
        if k in top and coat:
            if abs(x)<20: d=math.hypot(x,y-1.5) or 1; g=1+coat/d; x,y=x*g,1.5+(y-1.5)*g
            z+=coat*.3
        out.append((x*(wide if z<150 else 1),y,z))
    put(m,out); setmats(m,[max(q,0) for q in new]); drop(m,[i for i,q in enumerate(new) if q<0])
    UV.set_num_uv_sets(m,1); m=fewer(m,TRI[0][lod]); hm=load(P_+'SKM_Head_'+h,min(3,lod+1)); I=mats(hm); drop(hm,[i for i,q in enumerate(I) if q>(1 if lod<2 else 0)]); setmats(hm,[7 if q==1 else 4 for q in mats(hm)]); hv=verts(hm); drop(hm,[i for i,t in enumerate(tris(hm)) if sum(hv[k][2] for k in t)/3<152 and (math.hypot(sum(hv[k][0] for k in t)/3,sum(hv[k][1] for k in t)/3)>7.6 or sum(hv[k][2] for k in t)/3<142)]); UV.set_num_uv_sets(hm,1); ED.append_mesh(m,fewer(hm,TRI[1][lod],lod<2),ID)
    if hair:
        q=load(P_+'SKM_Hair_%s_%s'%(h,hair),min(3,2+lod//2)); vv=verts(q); zt=max(p[2] for p in vv)
        if long_: put(q,[(x*(1+.12*max(0,min(1,(zt-12-z)/6))),y-(1.2 if y<4 else 0)*max(0,min(1,(zt-12-z)/6)),z if z>zt-12 else zt-12-(zt-12-z)*(3.4 if y<5 else 1)) for x,y,z in vv])
        else: put(q,[(x*1.02,y*1.01,z+.2) for x,y,z in vv])
        setmats(q,[5]*len(mats(q))); UV.set_num_uv_sets(q,1); ED.append_mesh(m,fewer(q,TRI[2][lod]),ID)
    return m
def fewer(m,n,seams=False):
    if len(tris(m))<=n: return m
    full=unreal.new_object(unreal.DynamicMesh); G('MeshDecomposition').copy_mesh_to_mesh(m,full)
    o=unreal.GeometryScriptSimplifyMeshOptions(); o.allow_seam_collapse=not seams; o.allow_seam_smoothing=not seams; o.allow_seam_splits=True
    G('MeshSimplification').apply_simplify_to_triangle_count(m,n,o); G('MeshRepair').compact_mesh(m); BW.transfer_bone_weights_from_mesh(full,m); return m
def far(m,hair,long_,n):
    # far away a person is a few pixels: layers of clothes would only be many tiny triangles. One closed shell, its clothes told by place
    full=unreal.new_object(unreal.DynamicMesh); G('MeshDecomposition').copy_mesh_to_mesh(m,full)
    o=unreal.GeometryScriptSolidifyOptions(); g=o.grid_parameters; g.size_method=unreal.GeometryScriptGridSizingMethod.GRID_CELL_SIZE; g.grid_cell_size=2.2 if n>100 else 3.6; o.grid_parameters=g
    G('MeshVoxelProcessing').apply_mesh_solidify(m,o); c=unreal.GeometryScriptRemoveSmallComponentOptions(); c.min_volume=0; c.min_area=0; c.min_triangle_count=1500 if n>100 else 600; G('MeshRepair').remove_small_components(m,c); G('MeshRepair').compact_mesh(m); k=len(tris(m))
    q=unreal.GeometryScriptSimplifyMeshOptions(); q.method=unreal.GeometryScriptRemoveMeshSimplificationType.STANDARD_QEM if n>100 else unreal.GeometryScriptRemoveMeshSimplificationType.VOLUME_PRESERVING; q.allow_seam_collapse=True; G('MeshSimplification').apply_simplify_to_triangle_count(m,n,q); G('MeshRepair').compact_mesh(m); BW.transfer_bone_weights_from_mesh(full,m)
    v=verts(m); T=tris(m); zt=max(p[2] for p in v); reg=[]
    for t in T:
        x,y,z=[sum(v[k][c] for k in t)/3 for c in(0,1,2)]
        reg.append(2 if z<9 else 3 if abs(x)>45 and z<107 else 0 if z<89 else 1 if z<149 else 5 if hair and (z>zt-6.5 or y<-1.5 and z>zt-(36 if long_ else 20)) else 3)
    setmats(m,reg); UV.set_num_uv_sets(m,1); L('far',k,'->',len(T),'verts',len(v),'height',round(zt)); return m
def strip(lod,A,Bp):                                                   # the scarf: round the neck, or held between the hands
    n=(20,10,4,2)[lod]; R,T=Bp; lh,rh=T[BI['hand_l']],T[BI['hand_r']]; R0,T0=A; nk=T0[BI['neck_01']]; base,alt,tr=[],[],[]
    for i in range(n+1):
        t=i/n; a=t*2-1; sg=1 if a>0 else -1; u=abs(a)
        if u<.6: g=u/.6*2.55*sg; o=(math.sin(g),-math.cos(g),.25); c=add(nk,(o[0]*(10.6+1.6*abs(math.sin(g))),o[1]*10+1.5,3-5.5*(1-math.cos(g))/2)); wd=(o[0]*-.9,o[1]*-.9,4.2)
        else: q=(u-.6)/.4; o=(0,1,.12); c=add(nk,(sg*(6.8-1.2*q),12.2+3.2*min(1,q*2.2),-3-33*q)); wd=(sg*-4.6,0,.8)
        e=(rh[0]+(lh[0]-rh[0])*(t*1.24-.12),(lh[1]+rh[1])/2+3-(1-a*a)*2,(lh[2]+rh[2])/2+9-(1-a*a)*5); o=unit(o)
        base+=[add(add(c,wd),tuple(x*.9 for x in o)),add(sub(c,wd),tuple(x*.9 for x in o)),sub(sub(c,wd),tuple(x*.5 for x in o)),sub(add(c,wd),tuple(x*.5 for x in o))]
        alt+=[add(e,(0,.6,8)),add(e,(0,.6,-8)),add(e,(0,-.6,-8)),add(e,(0,-.6,8))]
        if i:
            k=4*i
            for x in range(4): y=(x+1)%4; tr+=[(k-4+x,k-4+y,k+x),(k-4+y,k+y,k+x)]
    return base,alt,tr
def fan(i):
    h,hair,wide,coat,long_,scarf,A,Bp,c0,c1=FANS[i]; ms=[]; pa,pb=pose(A),pose(Bp)
    for lod in range(1 if DUMP else 3):
        m=person(h,hair,wide,coat,long_,scarf,lod) if lod<2 else far(person(h,hair,wide,coat,long_,scarf,1),hair,long_,150)
        vs=verts(m); T=tris(m); reg=mats(m); top=set(k for t,q in zip(T,reg) if q==1 for k in t); a,b=skin(m,pa,vs,top),skin(m,pb,vs,top); hv=set(k for t,q in zip(T,reg) if q==3 for k in t); col=[]
        for k,p in enumerate(vs):
            z=a[k][2]; low=max(0,min(1,(z-8)/62)); sh=.34+.66*low
            if 4<p[2]-140<9 and p[1]>4: sh*=.72                         # under the chin
            col.append((sh,1. if k in hv and c0 else 0.,1. if k in hv and c1 else 0.))
        if scarf:
            q0,q1,tr=strip(lod,pa,pb); n=len(vs); s=unreal.new_object(unreal.DynamicMesh); bf=unreal.GeometryScriptSimpleMeshBuffers(); bf.vertices=[V(*p) for p in q0]; bf.triangles=[unreal.IntVector(*t) for t in tr]
            r=ED.append_buffers_to_mesh(s,bf,0); NO.compute_split_normals(s,unreal.GeometryScriptSplitNormalsOptions(),unreal.GeometryScriptCalculateNormalsOptions()); setmats(s,[6]*len(tr)); UV.set_num_uv_sets(s,1); put(m,a); ED.append_mesh(m,s,ID); a+=q0; b+=q1; col+=[(.95,0.,0.)]*len(q0); T=tris(m); reg=reg+[6]*len(tr)
            assert len(verts(m))==len(a) and len(T)==len(reg),(len(verts(m)),len(a))
        if DUMP:
            os.makedirs(CARDS,exist_ok=True); json.dump(dict(a=[[round(x,2) for x in p] for p in a],b=[[round(x,2) for x in p] for p in b],t=T,r=reg,s=[round(c[0],3) for c in col]),open(CARDS+'fan_%d.json'%i,'w')); return len(T)
        put(m,a); BW.discard_bone_weights(m) if hasattr(BW,'discard_bone_weights') else None
        UV.set_num_uv_sets(m,3); D=[sub(y,x) for x,y in zip(a,b)]
        tuv(m,1,lambda t,k:(D[k][0]/100,D[k][1]/100),T); tuv(m,2,lambda t,k:(D[k][2]/100,reg[t]),T)
        G('VertexColors').set_mesh_per_vertex_colors(m,LI.convert_array_to_color_list([unreal.LinearColor(*c,1) for c in col])) if hasattr(LI,'convert_array_to_color_list') else L('no colours')
        setmats(m,[1 if lod>1 else 0]*len(T)); NO.recompute_normals(m,unreal.GeometryScriptCalculateNormalsOptions()); ms.append(m)
        if lod==0: L('fan',i,'height',round(min(p[2] for p in a)),round(max(p[2] for p in a)),'other',round(max(p[2] for p in b)),'depth',round(min(p[1] for p in a)),round(max(p[1] for p in a)))
    ms.append(card(i)); static(ms,'SM_Fan_%d'%i,(1,.09,.055,CARD)); return [len(tris(m)) for m in ms]
def card(i):
    # one square to look at; UV1 and UV2 are its corners in metres for the first and the second pose, UV0.x is the row in the picture. Not a fourth channel: the finest level has three, and the mesh keeps no more
    bx=json.load(open(CARDS+'boxes.json'))[i]; q=[(0,0),(1,0),(1,1),(0,1)]; m=unreal.new_object(unreal.DynamicMesh); bf=unreal.GeometryScriptSimpleMeshBuffers()
    bf.vertices=[V((x*2-1)*75,0,z*240) for x,z in q]; bf.normals=[V(0,1,0)]*4; T=[(0,1,2),(0,2,3)]; bf.triangles=[unreal.IntVector(*t) for t in T]; ED.append_buffers_to_mesh(m,bf,0); UV.set_num_uv_sets(m,3)
    at=lambda b,k:(b[0]+(b[1]-b[0])*q[k][0],b[2]+(b[3]-b[2])*q[k][1])
    tuv(m,0,lambda t,k:(i,0),T); tuv(m,1,lambda t,k:at(bx[0],k),T); tuv(m,2,lambda t,k:at(bx[1],k),T); setmats(m,[2]*2); return m
def static(ms,name,scr):
    p=O+name
    if E.does_asset_exist(p): E.delete_asset(p)
    o=unreal.GeometryScriptCreateNewStaticMeshAssetOptions(); o.enable_collision=False; o.enable_nanite=False; o.enable_recompute_normals=False
    f=G('NewAssetUtils'); r=f.create_new_static_mesh_asset_from_mesh_lo_ds(ms,p,o) if hasattr(f,'create_new_static_mesh_asset_from_mesh_lo_ds') else f.create_new_static_mesh_asset_from_mesh_lods(ms,p,o)
    a=next(x for x in r if isinstance(x,unreal.StaticMesh)); SS=unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    if not SS: raise Exception('no static mesh subsystem')
    SS.set_lod_screen_sizes(a,list(scr)); 
    for l in range(len(ms)): b=SS.get_lod_build_settings(a,l); b.recompute_normals=False; b.recompute_tangents=False; b.use_full_precision_u_vs=True; b.generate_lightmap_u_vs=False; SS.set_lod_build_settings(a,l,b)
    for l in range(len(ms)):                                           # or the engine throws our levels away and halves the finest one again and again
        q=SS.get_lod_reduction_settings(a,l); q.percent_triangles=1; q.percent_vertices=1; q.base_lod_model=l; SS.set_lod_reduction_settings(a,l,q)
    a.set_material(0,unreal.load_asset(O+('M_Seat' if 'Seat' in name else 'M_Fan')));
    while 'Fan' in name and len(a.static_materials)<3: a.add_material(unreal.load_asset(O+'M_FanFar'))
    for l in (1,2) if 'Fan' in name else (): a.set_material(l,unreal.load_asset(O+('M_FanFar','M_FanCard')[l-1])); SS.set_lod_material_slot(a,l,l+1,0)
    L('slots',len(a.static_materials),[[a.get_material_index(x.material_slot_name) for x in a.static_materials]],[(l,SS.get_lod_material_slot(a,l,0)) for l in range(len(ms))]); have=[a.get_num_triangles(l) for l in range(len(ms))]; want=[len(tris(m)) for m in ms]; L('levels',name,have,'' if all(h<=w and h>w*.9 for h,w in zip(have,want)) else 'WRONG, wanted %s'%want); E.save_loaded_asset(a,False)
def seat():
    # a moulded shell: pan and back in one sweep, thicker rim, on a steel foot. The fan faces +y, so does the seat; the wall behind is at y=-22
    prof=[(24,40.5),(23,43),(17,43.6),(4,42.2),(-8,41.8),(-15,43.6),(-18.5,49),(-20,58),(-21,68),(-22,75),(-22.3,78)]; ms=[]
    for lod,(nx,pr) in enumerate(((7,prof),(4,prof[::2]),(2,[prof[1],prof[5],prof[10]]),(1,[prof[1],prof[5],prof[10]]))):
        vs,tr,uv=[],[],[]
        for side in(0,1):
            b0=len(vs)
            for j,(y,z) in enumerate(pr):
                t=j/(len(pr)-1); half=20.5-(3.5*max(0,(t-.72)/.28)**2)-(1.5*max(0,(.14-t)/.14))
                for i in range(nx+1):
                    a=i/nx*2-1; dish=2.4*(1-a*a); y2,z2=(y,z-dish*.8) if t<.5 else (y-dish*.7,z)
                    if side: y2,z2=(y2,z2-2.4) if t<.45 else (y2-2.4,z2-1)
                    vs.append((a*half,y2,z2)); uv.append((a,.25+.75*t if not side else .12))
            for j in range(len(pr)-1):
                for i in range(nx):
                    k=b0+j*(nx+1)+i; q=[(k,k+1,k+nx+1),(k+1,k+nx+2,k+nx+1)]; tr+=q if not side else [(a,c,b) for a,b,c in q]
        n=(nx+1)*len(pr); ring=[i for i in range(nx+1)]+[(j+1)*(nx+1)-1 for j in range(1,len(pr))]+[n-1-i for i in range(1,nx+1)]+[(len(pr)-1-j)*(nx+1) for j in range(1,len(pr)-1)]
        for a,b in zip(ring,ring[1:]+ring[:1]): tr+=[(a,b+n,b),(a,a+n,b+n)]
        if lod<2:
            for x in(-9,9):
                b0=len(vs); vs+=[(x+dx*1.6,y,z) for dx in(-1,1) for y,z in((-20,20),(-20,34),(-2,41),(4,40))]; uv+=[(0,.05)]*8
                tr+=[(b0+a,b0+b,b0+c) for a,b,c in((0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,5,1),(0,4,5),(1,6,2),(1,5,6),(2,7,3),(2,6,7),(3,4,0),(3,7,4))]
        m=unreal.new_object(unreal.DynamicMesh); bf=unreal.GeometryScriptSimpleMeshBuffers(); bf.vertices=[V(*p) for p in vs]; bf.uv0=[V2(*u) for u in uv]; bf.triangles=[unreal.IntVector(*t) for t in tr]; ED.append_buffers_to_mesh(m,bf,0)
        o=unreal.GeometryScriptSplitNormalsOptions(); NO.compute_split_normals(m,o,unreal.GeometryScriptCalculateNormalsOptions()); ms.append(m)
    static(ms,'SM_Seat',(1,.05,.02,.008)); L('seat',[len(tris(m)) for m in ms])
import re
DUMP='-VFCards' in CMD; CARD=.036
q=re.search(r'-VFFans=([\d,]+)',CMD); todo=[int(x) for x in q.group(1).split(',')] if q else range(len(FANS))
try:
    if '-VFNoSeat' not in CMD and not DUMP: seat()
except Exception: L('FAILED seat',traceback.format_exc().replace('\n',' | '))
for i in todo:
    t=time.time()
    try: L('OK fan',i,fan(i),round(time.time()-t),'s')
    except Exception: L('FAILED fan',i,traceback.format_exc().replace('\n',' | '))
L('DONE')
