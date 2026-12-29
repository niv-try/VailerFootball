# From the assembled MetaHumans to light game parts: SKM_Head_<X> (skin, eyes, lashes on the body's own bones, no face rig) and
# SKM_Hair_<X>_<style>, cards refitted to that head. Give names after -VFHeads=A,B or it does all that exist.
import unreal, math, traceback, time, re
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; V=unreal.Vector
G=lambda n:getattr(unreal,'GeometryScript_'+n)
Q,LI,ED,MA,NO,UV,BW=G('MeshQueries'),G('List'),G('MeshEdits'),G('Materials'),G('Normals'),G('UVs'),G('BoneWeights'); ID=unreal.Transform()
OUT='/Game/VF/Players/'; BODY='/Game/MHTest/Built/Player2/Body/SKM_Player2_BodyMesh'; GR='/MetaHumanCharacter/Optional/Grooms/'
CMD=unreal.SystemLibrary.get_command_line()
def load(p,lod):
    o=unreal.load_asset(p); assert o,p
    m=unreal.new_object(unreal.DynamicMesh); r=unreal.GeometryScriptMeshReadLOD(); r.lod_index=lod
    f=G('AssetUtils').copy_mesh_from_skeletal_mesh if isinstance(o,unreal.SkeletalMesh) else G('AssetUtils').copy_mesh_from_static_mesh
    f(o,m,unreal.GeometryScriptCopyMeshFromAssetOptions(),r); G('MeshRepair').compact_mesh(m); return m
verts=lambda m:[(p.x,p.y,p.z) for p in LI.convert_vector_list_to_array(Q.get_all_vertex_positions(m,False)[1])]
mats=lambda m:list(LI.convert_index_list_to_array(MA.get_all_triangle_material_i_ds(m)[1]))
def put(m,v): ED.set_all_mesh_vertex_positions(m,LI.convert_array_to_vector_list([V(*p) for p in v]))
def setmats(m,ids): MA.enable_material_i_ds(m); MA.set_all_triangle_material_i_ds(m,LI.convert_array_to_index_list(ids,unreal.GeometryScriptIndexType.MATERIAL_ID))
def drop(m,bad):
    if bad: ED.delete_selected_triangles_from_mesh(m,G('MeshSelection').convert_index_array_to_mesh_selection(m,bad,unreal.GeometryScriptMeshSelectionType.TRIANGLES)[1]); G('MeshRepair').compact_mesh(m)
def bones(m):
    r=BW.get_all_bones_info(m); r=r[1] if isinstance(r,tuple) else r; return [str(b.name) for b in r],[b.parent_index for b in r]
def asset(ms,name,slots):
    p=OUT+name
    if E.does_asset_exist(p): E.delete_asset(p)
    g=unreal.load_asset('/Engine/EngineMaterials/DefaultMaterial'); o=unreal.GeometryScriptCreateNewSkeletalMeshAssetOptions(); o.materials={s:g for s in slots}; o.use_mesh_bone_proportions=True
    a,r=G('NewAssetUtils').create_new_skeletal_mesh_asset_from_mesh_lods(ms,unreal.load_asset(OUT+'SK_Player'),p,o); assert a,(name,r); E.save_loaded_asset(a,False)
ref=load(BODY,3); BN,_=bones(ref); BI={n:i for i,n in enumerate(BN)}
def rebone(m):                                                         # weights of the face joints go to the nearest body bone above them
    n,par=bones(m); to=[]
    for i,x in enumerate(n):
        k=i
        while k>=0 and n[k] not in BI: k=par[k]
        to.append(BI[n[k]] if k>=0 else BI['head'])
    cnt=Q.get_num_vertex_i_ds(m); W=[]
    for v in range(cnt):
        r=BW.get_vertex_bone_weights(m,v); r=next((x for x in (r if isinstance(r,tuple) else (r,)) if isinstance(x,(list,unreal.Array))),[]); d={}
        for w in r: b=to[w.bone_index]; d[b]=d.get(b,0)+w.weight
        W.append(d or {BI['head']:1})
    BW.copy_bones_from_mesh(ref,m); weights(m,W)
def weights(m,W):
    try: BW.mesh_create_bone_weights(m,True)
    except Exception as e: L('create weights',e)
    for v,d in enumerate(W):
        a=[]
        for b,w in d.items(): x=unreal.GeometryScriptBoneWeight(); x.bone_index=b; x.weight=w; a.append(x)
        BW.set_vertex_bone_weights(m,v,a)
def head(N,X):
    ms=[]
    for lod in range(4):
        m=load('/Game/MHTest/Built/%s/Face/SKM_%s_FaceMesh'%(N,N),lod); i=mats(m)
        eye=(3,4) if lod==0 else (2,3); lash={0:6,1:5}.get(lod)        # section order differs between the levels
        keep=[0 if q==0 else 1 if q in eye else 2 if q==lash else -1 for q in i]
        setmats(m,[max(q,0) for q in keep]); drop(m,[k for k,q in enumerate(keep) if q<0]); rebone(m); ms.append(m)   # materials first: compacting reorders the triangles
    L('head',X,'tris',[len(mats(m)) for m in ms]); asset(ms,'SKM_Head_'+X,('Skin','Eye','Lash'))
# ---- hair: the cards were made on Epic's groom head. Seen from the middle of the skull every direction has a radius on both heads; a card keeps its height above the skin
NA,NE=48,24
def dirs(p,c): x,y,z=(a-b for a,b in zip(p,c)); r=math.sqrt(x*x+y*y+z*z) or 1e-6; return (math.atan2(y,x)/(2*math.pi)+.5)*NA,math.acos(max(-1,min(1,z/r)))/math.pi*NE,r
def radius(vs,c):
    g=[[[] for _ in range(NE)] for _ in range(NA)]
    for p in vs: a,e,r=dirs(p,c); g[int(a)%NA][min(NE-1,int(e))].append(r)
    f=[[(sorted(q)[int(len(q)*.6)] if q else 0) for q in row] for row in g]
    for _ in range(24):                                                # fill, then soften
        f=[[f[a][e] or (lambda n:sum(n)/len(n) if n else 0)([x for x in(f[(a+1)%NA][e],f[a-1][e],f[a][max(0,e-1)],f[a][min(NE-1,e+1)]) if x]) for e in range(NE)] for a in range(NA)]
    for _ in range(2): f=[[(2*f[a][e]+f[(a+1)%NA][e]+f[a-1][e]+f[a][max(0,e-1)]+f[a][min(NE-1,e+1)])/6 for e in range(NE)] for a in range(NA)]
    return f
def at(f,a,e):
    a-=.5; e=max(0,min(NE-1.001,e-.5)); i,j=math.floor(a),int(e); s,t=a-i,e-j
    return (f[i%NA][j]*(1-s)+f[(i+1)%NA][j]*s)*(1-t)+(f[i%NA][j+1]*(1-s)+f[(i+1)%NA][j+1]*s)*t
def centre(v): top=max(p[2] for p in v); return (0,2.2,top-10.5)
GH={}
for h in('SKM_Groom_Head_Legacy02','SKM_Groom_Head_Legacy01'): gv=verts(load(GR+'GroomMesh/'+h,0)); c=centre(gv); GH[h[-1]]=(c,radius([p for p in gv if p[2]>c[2]-13],c))
SMALL=('h1','e','l')                                                   # these three were made on the smaller of Epic's two groom heads
STYLE={'s0':'Hair_S_Clean','s1':'Hair_S_Casual','q0':'Hair_S_SweptUp','q1':'Hair_S_SideSweptFringe','w':'Hair_S_Messy','g':'Hair_S_SlickBack','m':'Hair_S_PulledBack','c':'Hair_S_CurlyFade','h0':'Hair_S_AfroFade','h1':'Hair_S_Coil','a':'Hair_L_AfroCurly','e':'Hair_S_Cornrows','l':'Hair_M_TwistedBraids'}
FINE='-VFFine' in CMD                                                 # the sample's finest cards for close-ups
LIGHT='s0 s1 q0 q1 w g m c'; DARK='s0 m c h0 h1 a e l'
WHO={'P':('Player2',LIGHT),'A':('H_A',LIGHT),'B':('H_B',LIGHT),'C':('H_C',LIGHT),'D':('H_D',LIGHT),'E':('H_E',LIGHT),'F':('H_F',LIGHT+' h0 h1 l'),'G':('H_G',LIGHT+' h0 h1 l'),'H':('H_H',DARK),'I':('H_I',DARK),'J':('H_J',DARK),'K':('H_K',DARK)}
def pieces(st):
    n=STYLE[st]; d=GR+'GroomAssets/Hair/'+n+'/'+n
    if st=='l': return [[d+'_CardsMesh_Group0_LOD1',d+'_CardsMesh_Group1_LOD1'],[d+'_CardsMesh_Group0_LOD2',d+'_CardsMesh_Group1_LOD2'],[d+'_Helmet_LOD5'],[d+'_Helmet_LOD7']]
    h=lambda k:next(p for p in(d+'_Helmet_LOD%d'%k,d+'_HelmetLOD%d'%k,d+'_LOD%d'%k) if unreal.load_asset(p))
    top=d+'_CardsMesh_Group0_LOD0'; return [[top if E.does_asset_exist(top) and FINE else d+'_CardsMesh_Group0_LOD1'],[d+'_CardsMesh_Group0_LOD3'],[h(5)],[h(7)]]
def round_normals(m,o,c):                                             # lit as one round head of hair, not as loose cards
    n=[]
    for p in o: d=[a-b for a,b in zip(p,c)]; r=math.sqrt(sum(x*x for x in d)) or 1; n.append(V(*(x/r for x in d)))
    NO.set_mesh_per_vertex_normals(m,LI.convert_array_to_vector_list(n))
def hair(X,st,hv,hc,hf):
    ms=[]; GC,GF=GH['1' if st in SMALL else '2']
    for lod,ps in enumerate(pieces(st)):
        m=None
        for p in ps:
            q=load(p,0); G('MeshRepair').compact_mesh(q)
            if m is None: m=q
            else: ED.append_mesh(m,q,ID)
        o=[]
        for p in verts(m):
            a,e,r=dirs(p,GC); k=(at(hf,a,e)+(r-at(GF,a,e)))/r; o.append(tuple(c+(x-g)*k for c,x,g in zip(hc,p,GC)))
        put(m,o); n=len(mats(m)); setmats(m,[1 if lod>1 else 0]*n); BW.copy_bones_from_mesh(ref,m); weights(m,[{BI['head']:1}]*len(o)); round_normals(m,o,hc); NO.compute_tangents(m,unreal.GeometryScriptTangentsOptions()); ms.append(m)
    asset(ms,'SKM_Hair_%s_%s'%(X,st),('Cards','Helmet')); return [len(mats(m)) for m in ms]
def main():
    q=re.search(r'-VFHeads=([\w,]+)',CMD); only=q.group(1).split(',') if q else list(WHO); s=re.search(r'-VFHair=([\w,]+)',CMD); hs=s.group(1).split(',') if s else None
    for X in only:
        N,st=WHO[X]
        if not E.does_asset_exist('/Game/MHTest/Built/%s/Face/SKM_%s_FaceMesh'%(N,N)): L('not built yet',N); continue
        t=time.time()
        try:
            if '-VFNoHead' not in CMD: head(N,X)
            hv=verts(load('/Game/MHTest/Built/%s/Face/SKM_%s_FaceMesh'%(N,N),1)); hc=centre(hv); hf=radius([p for p in hv if p[2]>hc[2]-13],hc)
            r={x:hair(X,x,hv,hc,hf) for x in st.split() if not hs or x in hs}; L('OK',X,round(time.time()-t),'s',r)
        except Exception: L('FAILED',X,traceback.format_exc().replace('\n',' | '))
if '-VFProbe' in CMD:
    L('fns',[x for x in dir(BW) if 'bone' in x or 'weight' in x]); m=load('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh',3); r=BW.get_vertex_bone_weights(m,0); L(type(r),r); L('head verts',Q.get_num_vertex_i_ds(m))
else: main()
L('DONE')
