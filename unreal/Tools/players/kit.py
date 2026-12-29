# Geometry of the football kit, used by body.py: shirt and shorts from the MetaHuman outfit, socks and boots from the body itself.
import unreal, math, traceback
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a))
E=unreal.EditorAssetLibrary; M=unreal.MaterialEditingLibrary; P=unreal.MaterialProperty; V=unreal.Vector; V2=unreal.Vector2D
G=lambda n:getattr(unreal,'GeometryScript_'+n)
Q,LI,ED,MA,NO,UV,BW=G('MeshQueries'),G('List'),G('MeshEdits'),G('Materials'),G('Normals'),G('UVs'),G('BoneWeights')
D='/Game/MHTest/Kit/'; B='/Game/MHTest/Built/Player2/'; ID=unreal.Transform()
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
def cut(m,z,up,fill=False,tilt=0):   # keeps what is below z (up=False) or above it (up=True)
    o=unreal.GeometryScriptMeshPlaneCutOptions(); o.fill_holes=fill; o.fill_spans=fill; o.flip_cut_side=up
    G('MeshBooleans').apply_mesh_plane_cut(m,unreal.Transform(location=V(0,0,z),rotation=unreal.Rotator(roll=tilt,pitch=0,yaw=0)),o); G('MeshRepair').compact_mesh(m)
def grow(m,d,steps=4):
    o=unreal.GeometryScriptMeshOffsetOptions(); o.offset_distance=d; o.fixed_boundary=False; o.solve_steps=steps; o.smooth_alpha=.1; G('MeshModeling').apply_mesh_offset(m,o)
def smooth(m,n,a):
    o=unreal.GeometryScriptIterativeMeshSmoothingOptions(); o.num_iterations=n; o.alpha=a; G('MeshDeformers').apply_iterative_smoothing_to_mesh(m,unreal.GeometryScriptMeshSelection(),o)
def uvs(m,ch,f,T=None):
    T=T or tris(m)
    for i,t in enumerate(T):
        u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(*f(k)) for k in t]; UV.set_mesh_triangle_u_vs(m,ch,i,u,True)
def finish(m): NO.recompute_normals(m,unreal.GeometryScriptCalculateNormalsOptions()); NO.compute_tangents(m,unreal.GeometryScriptTangentsOptions())
def loops(T):
    c={}
    for a,b,d in T:
        for e in((a,b),(b,d),(d,a)): k=(min(e),max(e)); c[k]=c.get(k,0)+1
    n={}
    for (a,b),q in c.items():
        if q==1: n.setdefault(a,[]).append(b); n.setdefault(b,[]).append(a)
    out=[]; seen=set()
    for s in n:
        if s in seen: continue
        st=[s]; seen.add(s); l=[]
        while st:
            x=st.pop(); l.append(x)
            for y in n[x]:
                if y not in seen: seen.add(y); st.append(y)
        out.append(l)
    return out
def near(v,pts):
    pts=pts[::max(1,len(pts)//160)]
    return lambda p: math.sqrt(min((p[0]-a)**2+(p[1]-b)**2+(p[2]-c)**2 for a,b,c in pts)) if pts else 99
# ---- shirt and shorts
class Bins:                                                            # a value per direction, blurred and interpolated so that no edge is ragged
    def __init__(s,items,n,pick,blur=2):
        d={}
        for a,v in items: i=int(a*n)%n; d[i]=pick(d[i],v) if i in d else v
        s.n=n; f=[]
        for i in range(n):
            k=0
            while k<n and (i+k)%n not in d and (i-k)%n not in d: k+=1
            c=[d[j] for j in((i+k)%n,(i-k)%n) if j in d]; f.append(sum(c)/len(c) if c else 0)
        s.f=[sum(f[(i+j)%n] for j in range(-blur,blur+1))/(2*blur+1) for i in range(n)]
    def __call__(s,a): x=a*s.n-.5; i=math.floor(x); t=x-i; return s.f[i%s.n]*(1-t)+s.f[(i+1)%s.n]*t
turn=lambda x,y:math.atan2(y,x)/(2*math.pi)+.5
def comps(T,n):
    p=list(range(n))
    def f(a):
        while p[a]!=a: p[a]=p[p[a]]; a=p[a]
        return a
    for a,b,c in T: p[f(b)]=f(a); p[f(c)]=f(a)
    return [f(i) for i in range(n)]
def outfit(lod):
    m=load(B+'Clothing/Player2_Outfits',lod); v=verts(m); T=tris(m); ids=[i%2 for i in mats(m)]   # 0 shorts, 1 shirt
    sh=set(k for t,i in zip(T,ids) if i==0 for k in t); st=set(k for t,i in zip(T,ids) if i==1 for k in t)
    ls=loops(T); info=[(len(l),[round(sum(v[k][j] for k in l)/len(l),1) for j in(0,1,2)],l[0] in st) for l in ls]
    if lod==0: L('loops',info)
    zt,zb=84.0,69.4; new=list(v)
    for k in sh:                                                       # longer legs, a little looser at the hem
        x,y,z=v[k]
        if z<zt:
            t=(zt-z)/(zt-zb); s=1 if x>=0 else -1; ax=s*(9.3+2.1*(94.8-z)/44.7); ay=2.7-.9*(94.8-z)/44.7; f=1+.07*t*t; d=11.5*t**1.15
            new[k]=(ax+(x-ax)*f+s*.047*d, ay+(y-ay)*f-.02*d, z-d)
    belt=[new[k] for k in sh if new[k][2]>86]                          # shirt hem stays outside the shorts
    out=Bins([(turn(p[0],p[1]-1.5),math.hypot(p[0],p[1]-1.5)) for p in belt],36,max,1)
    nr={}                                                              # the hem is folded: its inner layer must stay inside the outer one, or the two flicker through each other
    for t,i in zip(T,ids):
        if i==1:
            a,b,c=(v[k] for k in t); e1=[y-x for x,y in zip(a,b)]; e2=[y-x for x,y in zip(a,c)]; q=(e1[1]*e2[2]-e1[2]*e2[1],e1[2]*e2[0]-e1[0]*e2[2])
            for k in t: o=nr.get(k,(0,0)); nr[k]=(o[0]+q[0],o[1]+q[1])
    side=lambda k:nr[k][0]*v[k][0]+nr[k][1]*(v[k][1]-1.5)
    sg=1 if sum(side(k) for k in st if 104<v[k][2]<116 and abs(v[k][0])<24)>0 else -1
    inner=set(k for k in st if side(k)*sg<0 and v[k][2]<104)
    def fall(z): t=(118-z)/24.0; return z-5.5*t*t if t>0 else z
    lows=Bins([(turn(v[k][0],v[k][1]-1.5),fall(v[k][2])) for k in st if v[k][2]<104 and abs(v[k][0])<24],36,min,2); level=sum(lows.f)/len(lows.f)
    if lod==0: L('hem: inner',len(inner),'lowest',round(min(lows.f),1),'highest',round(max(lows.f),1))
    for k in st:
        x,y,z=v[k]
        if z<118 and abs(x)<24:
            t=(118-z)/24.0; z2=z-5.5*t*t; z2+=(level-lows(turn(x,y-1.5)))*.85*max(0,min(1,(108-z2)/14)); f=1+.035*t; x2,y2=x*f,1.5+(y-1.5)*f; r=math.hypot(x2,y2-1.5); want=out(turn(x2,y2-1.5))+(.45 if k in inner else 1.0)
            e=max(0,min(1,(101-z2)/5)); g=1+e*max(0,want/r-1); new[k]=(x2*g,1.5+(y2-1.5)*g,z2)
    put(m,new); setmats(m,ids)
    cp=comps(T,len(v)); grp={}
    for k in st: grp.setdefault(cp[k],[]).append(k)
    collar=set(k for g in grp.values() if min(v[k][2] for k in g)>146 and max(abs(v[k][0]) for k in g)<14 for k in g)
    if lod==0: L('shirt parts',[(len(g),[round(min(v[k][2] for k in g)),round(max(v[k][2] for k in g))],[round(min(v[k][0] for k in g)),round(max(v[k][0] for k in g))]) for g in grp.values()])
    A,Bx=(18.3,-2.0,144.4),(36.0,-1.2,121.2); ax=[b-a for a,b in zip(A,Bx)]; le=math.sqrt(sum(a*a for a in ax)); ax=[a/le for a in ax]
    def arm(p): q=(abs(p[0])-A[0],p[1]-A[1],p[2]-A[2]); t=sum(a*b for a,b in zip(q,ax)); return t,turn(q[1],q[0]*-ax[2]+q[2]*ax[0]),p[0]>0
    def sleeve(p,t): q=(abs(p[0])-A[0]-t*ax[0],p[1]-A[1]-t*ax[1],p[2]-A[2]-t*ax[2]); return t>7 and sum(a*a for a in q)<11.8**2   # around the arm, not the flank beside it
    def leg(p): return p[2],turn(abs(p[0])-11,p[1]-2),p[0]>0
    arms=[arm(new[k]) for k in st if sleeve(new[k],arm(new[k])[0])]; cu={s_:Bins([(a[1],a[0]) for a in arms if a[2]==s_ and a[0]>8],20,max) for s_ in(True,False)}
    he={s_:Bins([(a[1],a[0]) for a in map(leg,(new[k] for k in sh)) if a[2]==s_ and a[0]<66],20,min) for s_ in(True,False)}
    val={}
    for k,p in enumerate(new):
        if k in st:
            a=arm(p); val[k]=(0 if k in collar else 99, max(0,cu[a[2]](a[1])-a[0]) if sleeve(p,a[0]) else 99)
        else: a=leg(p); val[k]=(99,max(0,a[0]-he[a[2]](a[1])))
    low=[(new[k],k) for k in sh if new[k][2]>82]                       # the hem of the shirt moves with the shorts under it
    def wts(k): return {w.bone_index:w.weight for w in next(x for x in BW.get_vertex_bone_weights(m,k) if isinstance(x,(list,unreal.Array)))}
    todo={}
    for k in st:
        p=new[k]; e=max(0,min(1,(104-p[2])/8))
        if e<=0 or abs(p[0])>24: continue
        near9=sorted((((r[0][0]-p[0])**2+(r[0][1]-p[1])**2+.35*(r[0][2]-p[2])**2),r[1]) for r in low)[:(28,14,7,5)[lod]]; a=wts(k); b={}; tot=sum(1/(d+4) for d,_ in near9)   # several neighbours: one alone makes the hem look combed
        for d,r in near9:
            for i,w in wts(r).items(): b[i]=b.get(i,0)+w/(d+4)/tot
        b=dict(sorted(b.items(),key=lambda x:-x[1])[:8]); e*=.9; todo[k]={i:a.get(i,0)*(1-e)+b.get(i,0)*e for i in {*a,*b}}
    for k,d in todo.items():
        l=[]
        for i,w in d.items(): x=unreal.GeometryScriptBoneWeight(); x.bone_index=i; x.weight=w; l.append(x)
        BW.set_vertex_bone_weights(m,k,l)
    UV.set_num_uv_sets(m,2); uvs(m,1,lambda k:val[k],T); finish(m); L('outfit lod',lod,'tris',len(T),'collar',len(collar)); return m
# ---- socks and boots
A0=(12.4,-5.6); AX=(.165,.986)                                         # heel and direction of the left foot
def foot(p):
    s=1 if p[0]>=0 else -1; x=abs(p[0])-A0[0]; y=p[1]-A0[1]; return (x*AX[1]-y*AX[0], x*AX[0]+y*AX[1], s)   # sideways, forwards, side
def make(pts,T):                                                       # a mesh from plain lists
    m=unreal.new_object(unreal.DynamicMesh); ED.add_vertices_to_mesh(m,LI.convert_array_to_vector_list([V(*p) for p in pts])); ED.add_triangles_to_mesh(m,LI.convert_array_to_triangle_list([unreal.IntVector(*t) for t in T])); return m
def tubes(lines,n):                                                    # cords: each line is (points, radius)
    pts=[]; T=[]
    for l,r in lines:
        b=len(pts); N=len(l)
        for i,p in enumerate(l):
            a,c=l[max(0,i-1)],l[min(N-1,i+1)]; d=[y-x for x,y in zip(a,c)]; q=math.sqrt(sum(x*x for x in d)) or 1; d=[x/q for x in d]
            u=(d[1],-d[0],0); q=math.hypot(u[0],u[1]); u=(1,0,0) if q<.05 else (u[0]/q,u[1]/q,0); w=(d[1]*u[2]-d[2]*u[1],d[2]*u[0]-d[0]*u[2],d[0]*u[1]-d[1]*u[0])
            for k in range(n): t=2*math.pi*k/n; pts.append(tuple(p[j]+r*(math.cos(t)*u[j]+math.sin(t)*w[j]) for j in(0,1,2)))
        for i in range(N-1):
            for k in range(n): x,y=b+i*n+k,b+i*n+(k+1)%n; T+=[(x,x+n,y),(y,x+n,y+n)]
    return pts,T
def ring(c,rad,z,prof,n):                                              # a rolled edge around an opening: prof is a list of (outwards, up)
    pts=[]; T=[]; K=len(prof)
    for i in range(n):
        a=2*math.pi*i/n; r=rad(i/n+.5); zz=z(c[0]+r*math.cos(a),c[1]+r*math.sin(a))
        for o,u in prof: pts.append((c[0]+(r+o)*math.cos(a),c[1]+(r+o)*math.sin(a),zz+u))
    for i in range(n):
        for k in range(K-1): x,y=i*K+k,(i+1)%n*K+k; T+=[(x,y,x+1),(x+1,y,y+1)]
    return pts,T
def join(l):
    pts=[]; T=[]
    for p,t in l: b=len(pts); pts+=p; T+=[tuple(b+x for x in q) for q in t]
    return pts,T
def gusset(m,lod):
    v=verts(m); T=tris(m); I=mats(m); sh=[v[k] for k in set(k for t,i in zip(T,I) if i==0 for k in t)]; out=[]
    n=(9,6,4,3)[lod]
    for s in(1,-1):
        c=(s*10.6,2.0); band=[p for p in sh if p[0]*s>0 and 69<p[2]<86]
        o={}
        for h in range(n):
            z=86-(86-73.0)*h/(n-1); o[h]=Bins([(turn((p[0]-c[0])*s,p[1]-c[1]),math.hypot(p[0]-c[0],p[1]-c[1])) for p in band if abs(p[2]-z)<(1.2,2,3,4)[lod]],30,max,1)
        K=(13,9,7,5)[lod]; pts=[]; tr=[]                                  # 100 degrees around the outer side
        for h in range(n):
            for k in range(K): a=math.radians(-62+124*k/(K-1)); r=o[h](a/(2*math.pi)+.5)-.42; pts.append((c[0]+s*r*math.cos(a),c[1]+r*math.sin(a),86-13.0*h/(n-1)))
        for h in range(n-1):
            for k in range(K-1): x=h*K+k; q=[(x,x+K,x+1),(x+1,x+K,x+K+1)]; tr+=q if s>0 else [(a,c_,b) for a,b,c_ in q]
        out.append((pts,tr))
    p,t=join(out); g=make(p,t); BW.transfer_bone_weights_from_mesh(m,g); BW.copy_bones_from_mesh(m,g); UV.set_num_uv_sets(g,4); uvs(g,0,lambda k:(p[k][1]/110,p[k][2]/110),t); uvs(g,1,lambda k:(99,8),t); finish(g); return g,[0]*len(t)
def feet(lod):
    body=load(B+'Body/SKM_Player2_BodyMesh',lod)
    m=load(B+'Body/SKM_Player2_BodyMesh',lod); v=verts(m); T=tris(m); drop(m,[i for i,t in enumerate(T) if max(v[k][2] for k in t)>60 or abs(v[t[0]][0])>30 or min(v[k][2] for k in t)<1.5])
    cut(m,43.5,False); cut(m,4.0,True); smooth(m,6 if lod==0 else 1,.25); grow(m,.38); v=verts(m)
    put(m,[(p[0]+(p[0]-(1 if p[0]>0 else -1)*11.8)*.012,p[1]+(p[1]-1)*.012,p[2]) if p[2]>38.5 else p for p in v]); v=verts(m)
    if lod<3:                                                          # the top of the sock is a rolled edge, not paper
        rr=[]
        for s in(1,-1):
            c=(s*11.8,1.0); top=[p for p in v if p[0]*s>0 and p[2]>43.2]
            if top: rr.append(ring(c,Bins([(turn(p[0]-c[0],p[1]-c[1]),math.hypot(p[0]-c[0],p[1]-c[1])) for p in top],36,max,1),lambda x,y:43.5,[(-.02,-.45),(.13,-.32),(.17,-.08),(.10,.12),(-.06,.20),(-.24,.10),(-.6,-.5)],(48,32,20)[lod]))
        q=make(*join(rr)); BW.transfer_bone_weights_from_mesh(m,q); BW.copy_bones_from_mesh(body,q); ED.append_mesh(m,q,ID)
    v=verts(m); T=tris(m)
    UV.set_num_uv_sets(m,2)
    def ang(p): s=1 if p[0]>0 else -1; return (math.atan2(p[1]-1,p[0]-s*12)/(2*math.pi)+.5)
    def su(i):
        t=T[i]; a=[ang(v[k]) for k in t]
        if max(a)-min(a)>.5: a=[x+1 if x<.5 else x for x in a]
        return a
    for i,t in enumerate(T):
        a=su(i)
        for ch in(0,1):
            u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(a[j]*3,v[k][2]/12) if ch==0 else V2(43.5-v[k][2],99) for j,k in enumerate(t)]; UV.set_mesh_triangle_u_vs(m,ch,i,u,True)
    setmats(m,[0]*len(T)); finish(m); ns=len(T)
    src=load(B+'Body/SKM_Player2_BodyMesh',min(1,lod)); v=verts(src); T=tris(src); drop(src,[i for i,t in enumerate(T) if min(v[k][2] for k in t)>14 or abs(v[t[0]][0])>40]); 
    cut(src,12.5,False,True)
    o=unreal.GeometryScriptMorphologyOptions(); g=o.sdf_grid_parameters; g.size_method=unreal.GeometryScriptGridSizingMethod.GRID_CELL_SIZE; g.grid_cell_size=.35; o.sdf_grid_parameters=g
    o.operation=unreal.GeometryScriptMorphologicalOpType.CLOSE; o.distance=3.2; G('MeshVoxelProcessing').apply_mesh_morphology(src,o)
    o.operation=unreal.GeometryScriptMorphologicalOpType.DILATE; o.distance=.75; G('MeshVoxelProcessing').apply_mesh_morphology(src,o); smooth(src,26,.4); G('MeshRepair').compact_mesh(src)
    so=unreal.GeometryScriptSimplifyMeshOptions(); G('MeshSimplification').apply_simplify_to_triangle_count(src,[9000,3200,1200,500][lod],so); G('MeshRepair').compact_mesh(src)
    # the toe: a round cap that comes to a soft point, not the end of a foot; the opening lies close around the ankle
    pv=verts(src); fo=[foot(p) for p in pv]; cap={}
    for s in(1,-1):
        fm=max(a[1] for a in fo if a[2]==s); row=[(a[0],p[2]) for a,p in zip(fo,pv) if a[2]==s and abs(a[1]-(fm-7.5))<.6]; cap[s]=(fm,min(r[0] for r in row),max(r[0] for r in row),max(r[1] for r in row))
    out=[]
    for a,p in zip(fo,pv):
        u,f,s=a; z=p[2]; fm,lo,hi,zt=cap[s]; t=max(0,(f-fm+7.5)/7.5)
        if t>0:
            q=math.sqrt(max(.02,1-(t*.97)**2.3)); c=(lo+hi)/2-.35*t; w=(hi-lo)/2*q; u=c+max(-w,min(w,u-c)); top=.9+(zt-.9)*(1-.52*t**1.6)*math.sqrt(max(.02,1-(t*.93)**3.2)); e=min(1,abs(u-c)/w); h=max(0,min(1,(z-.9)/max(.5,top-.9))); z=min(z,top); f+=t*t*(1.5-2.1*e**2.2-1.5*h**2.5)
        k=max(0,min(1,(z-5.6)/2.6))
        if k>0 and f<13: u-=(1 if u>0 else -1)*min(abs(u),.26*k); f+=.30*k*max(0,min(1,(4-f)/4))
        out.append((s*(A0[0]+u*AX[1]+f*AX[0]),A0[1]-u*AX[0]+f*AX[1],z))
    put(src,out); smooth(src,10 if lod<2 else 2,.35)
    spring=lambda f:.026*max(0,f-21)**2                              # the toe is lifted a little
    out=[]
    for p in verts(src):
        x,y,z=p; u,f,s=foot(p)
        if z<3.2:                                                      # the waist of the boot is narrower than ball and heel
            cx=s*(A0[0]+f*AX[0]); x-=(x-cx)*.13*math.exp(-((f-10)/3.6)**2)*min(1,(3.2-z)/1.6)
        if z<1.5:                                                      # flat sole with a small welt
            u,f,s=foot(p); w=min(1,(1.5-z)/.45); cx=s*(A0[0]+f*AX[0]); x=x+(x-cx)*.075*w; y+=(.16 if f>20 else -.12 if f<3 else 0)*w; z=1.5-1.75*w if w<1 else -.25+(.18 if 10<f<15 else 0)
        out.append((x,y,z+spring(f)))
    put(src,out); cut(src,8.6,False,False,-6)
    n0=len(tris(src)); po=unreal.GeometryScriptPrimitiveOptions()
    vv=verts(src); st=unreal.new_object(unreal.DynamicMesh)
    if lod<3:
        for s in(1,-1):
            for f,off in((25.2,(0,)),(21.8,(-2.6,2.6)),(18.2,(-3.1,3.1)),(6.6,(-2.1,2.1)),(2.6,(-1.9,1.9))):
                row=[foot(p)[0] for p in vv if p[2]<.8 and p[0]*s>0 and abs(foot(p)[1]-f)<1.2]
                if not row: continue
                c=(min(row)+max(row))/2
                for e in off:
                    u=c+e; G('Primitives').append_cone(st,po,unreal.Transform(location=V(s*(A0[0]+u*AX[1]+f*AX[0]),A0[1]-u*AX[0]+f*AX[1],-1.35+spring(f))),.42,.62,1.3,10 if lod==0 else 6,0,True)
        ED.append_mesh(src,st,ID)
    T=tris(src); n1=len(T); ex=[]; rim=[]
    if lod<3:
        at=lambda s,u,f,z:(s*(A0[0]+u*AX[1]+f*AX[0]),A0[1]-u*AX[0]+f*AX[1],z)
        for s in(1,-1):
            pt=[(foot(p),p) for p in vv if p[0]*s>0]; tp=[(a[0],a[1],p[2]) for a,p in pt if p[2]>2.2]
            def top(u,f):                                              # height of the instep under a point
                q=sorted(((a-u)**2+(b-f)**2-.0*z,z) for a,b,z in tp); q=[x for x in q if x[0]<q[0][0]+.5][:14]; h=max(z for _,z in q); q=[x for x in q if x[1]>h-1.2]; w=[1/(d+.02) for d,_ in q]; return sum(a*b[1] for a,b in zip(w,q))/sum(w)
            edge=[p for a,p in pt if p[2]>7.4 and a[1]<13 and p[2]>8.6-abs(math.tan(math.radians(6))*(p[1]))-1.0]; c=(sum(p[0] for p in edge)/len(edge),sum(p[1] for p in edge)/len(edge)) if edge else (s*13,-1)
            hi=Bins([(turn(p[0]-c[0],p[1]-c[1]),p[2]) for a,p in pt if p[2]>6],40,max,1); near_=[(turn(p[0]-c[0],p[1]-c[1]),math.hypot(p[0]-c[0],p[1]-c[1])) for a,p in pt if p[2]>6 and p[2]>hi(turn(p[0]-c[0],p[1]-c[1]))-.45]
            rd=Bins(near_,40,max,1); rim.append(ring(c,rd,lambda x,y,hi=hi,c=c:hi(turn(x-c[0],y-c[1])),[(-.05,-.7),(.14,-.5),(.24,-.15),(.18,.18),(-.02,.34),(-.28,.26),(-.62,-.5)],(44,28,18)[lod]))   # padded rim
            if lod<2:
                rows=7; F=lambda i:18.3-i*1.12; hf=lambda i:1.25+.09*i; ln=[]; pp=lambda u,f,h:at(s,u,f,top(u,f)+h)
                for i in range(rows-1):                                # crossed, one over the other, and a bar at the lowest pair
                    for k,sg in enumerate((1,-1)): ln.append(([pp(sg*(-hf(i)+(hf(i)+hf(i+1))*t),F(i)+(F(i+1)-F(i))*t,.10+.13*math.sin(math.pi*t)*(1+k*.9)-.16*(t in(0,1))) for t in [j/6 for j in range(7)]],.15))
                ln.append(([pp(-hf(0)+2*hf(0)*t,F(0)+.1,.12-.2*(t in(0,1))) for t in [j/6 for j in range(7)]],.15))
                f0=F(rows-1)+.1
                for sg in(1,-1):                                       # the bow: two loops and two ends, lying to the sides
                    ln.append(([pp(sg*(.1+2.5*math.sin(math.pi*t)),f0+(t-.5)*2.6*math.sin(math.pi*t),.24+.22*math.sin(math.pi*t)) for t in [j/10 for j in range(11)]],.13)); ln.append(([pp(sg*(.1+2.7*t),f0+1.5*t*t+.5*t,.22-.10*t) for t in [j/6 for j in range(7)]],.13))
                ln.append(([pp(-.3,f0,.28),pp(0,f0,.36),pp(.3,f0,.28)],.24)); ex.append(tubes(ln,6 if lod==0 else 4))
    if rim: ED.append_mesh(src,make(*join(rim)),ID)
    n2=len(tris(src))
    if ex: ED.append_mesh(src,make(*join(ex)),ID)
    T=tris(src); setmats(src,[1]*n0+[2]*(n1-n0)+[1]*(n2-n1)+[5]*(len(T)-n2)); vv=verts(src); L('boot parts lod',lod,'upper',n0,'studs',n1-n0,'rim',n2-n1,'laces',len(T)-n2)
    BW.transfer_bone_weights_from_mesh(body,src)
    UV.set_num_uv_sets(src,2); uvs(src,0,lambda k:(foot(vv[k])[0]/10,foot(vv[k])[1]/10+vv[k][2]/10),T); uvs(src,1,lambda k:(vv[k][2],foot(vv[k])[1]),T); finish(src)
    BW.copy_bones_from_mesh(body,src); ED.append_mesh(m,src,ID); L('feet lod',lod,'sock tris',ns,'boot tris',len(T)); return m
def skin(lod):                                                         # the body without the skin that the kit hides
    m=load(B+'Body/SKM_Player2_BodyMesh',lod); v=verts(m); T=tris(m); n=len(T)
    def thin(p):                                                       # a little thinner where only the shorts are seen
        x,y,z=p
        if z<60 or z>100 or abs(x)>21: return p
        s=1 if x>0 else -1; ax,ay=s*(9.3+2.1*(94.8-z)/44.7),2.7-.9*(94.8-z)/44.7; r=math.hypot(x-ax,y-ay) or 1; g=1-1.5*min(1,(z-60)/6)/r; return (ax+(x-ax)*g,ay+(y-ay)*g,z)
    put(m,[thin(p) for p in v])
    drop(m,[i for i,t in enumerate(T) if max(v[k][2] for k in t)<40.5 or (min(v[k][2] for k in t)>71 and max(abs(v[k][0]) for k in t)<21)]); L('skin lod',lod,'tris',n,'to',len(tris(m))); return m
