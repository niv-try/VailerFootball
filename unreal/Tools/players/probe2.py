import unreal, traceback
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; ML=unreal.MaterialEditingLibrary
G=lambda n:getattr(unreal,'GeometryScript_'+n)
def sm(p):
    m=unreal.new_object(unreal.DynamicMesh); r=unreal.GeometryScriptMeshReadLOD(); r.lod_index=0; o=unreal.load_asset(p)
    if isinstance(o,unreal.SkeletalMesh): G('AssetUtils').copy_mesh_from_skeletal_mesh(o,m,unreal.GeometryScriptCopyMeshFromAssetOptions(),r)
    else: G('AssetUtils').copy_mesh_from_static_mesh(o,m,unreal.GeometryScriptCopyMeshFromAssetOptions(),r)
    return m
V=lambda m:G('List').convert_vector_list_to_array(G('MeshQueries').get_all_vertex_positions(m,False)[1])
bb=lambda v:[[round(f(getattr(p,k) for p in v),1) for f in(min,max)] for k in 'xyz']
def fit():
    a=V(sm('/MetaHumanCharacter/Optional/Grooms/GroomMesh/SKM_Groom_Head_Legacy02')); b=V(sm('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh'))
    L('legacy',len(a),bb(a),'player',len(b),bb(b))
    if len(a)==len(b): d=[(x-y) for x,y in zip(a,b)]; L('index match: mean',sum(q.length() for q in d)/len(d),'max',max(q.length() for q in d), 'avg shift z',sum(q.z for q in d)/len(d))
    for n in('Hair_S_SweptUp/Hair_S_SweptUp_CardsMesh_Group0_LOD2',): 
        p='/MetaHumanCharacter/Optional/Grooms/GroomAssets/Hair/'+n
        if E.does_asset_exist(p): m=sm(p); L('cards',bb(V(m)),'uv sets',G('UVs').get_num_uv_sets(m) if hasattr(G('UVs'),'get_num_uv_sets') else '')
def hair():
    H='/MetaHumanCharacter/Optional/Grooms/GroomAssets/Hair/'
    for n in 'Hair_S_Casual Hair_S_Clean Hair_S_Messy Hair_S_SweptUp Hair_S_SideSweptFringe Hair_S_SlickBack Hair_S_BuzzCut Hair_S_CoilBuzzCut Hair_S_Coil Hair_S_CurlyFade Hair_S_AfroFade Hair_S_360Waves Hair_S_Cornrows Hair_S_BrushCut Hair_S_RecedeMessy Hair_S_PulledBack Hair_S_LowPonytail Hair_M_TwistedBraids Hair_L_AfroCurly Hair_M_FauxMohawk Hair_S_Updo Hair_M_Layered Hair_S_UpdoBuns'.split():
        o=[]
        for a in E.list_assets(H+n,True):
            d=E.find_asset_data(a); c=str(d.asset_class_path.asset_name); s=a.split('.')[0].split('/')[-1].replace(n,'~')
            if c=='StaticMesh': o.append(s+':'+str(unreal.load_asset(a).get_num_triangles(0)))
            elif c!='GroomAsset': o.append(s)
        L('HAIR',n,o)
def mats():
    for p in('/Game/MHTest/Built/Player2/Grooms/MI_WI_Hair_S_SweptUp_Hair_Cards','/Game/MHTest/Built/Player2/Grooms/MI_WI_Hair_S_SweptUp_Hair_Helmet','/Game/MHTest/Built/Player2/Face/Materials/MI_EyeL_Baked','/Game/MHTest/Built/Player2/Face/Materials/MI_Face_Eyelashes','/Game/MHTest/Built/Player2/Face/Materials/MI_Face_Skin_Baked_LOD1_VT'):
        m=unreal.load_asset(p); b=m.get_base_material(); L('MAT',p.split('/')[-1],'base',b.get_path_name(),b.get_editor_property('shading_model'),b.get_editor_property('blend_mode'))
        L(' s',{str(x):round(ML.get_material_instance_scalar_parameter_value(m,x),3) for x in ML.get_scalar_parameter_names(m)})
        L(' t',{str(x):(lambda t:t and t.get_path_name().split('.')[0])(ML.get_material_instance_texture_parameter_value(m,x)) for x in ML.get_texture_parameter_names(m)})
        try: L(' profile',m.get_editor_property('subsurface_profile') or b.get_editor_property('subsurface_profile'))
        except Exception as e: L(' profile?',str(e)[:60])
for f in(fit,hair,mats):
    try: f()
    except Exception: L('FAILED',f.__name__,traceback.format_exc().replace('\n',' | '))
L('DONE')
