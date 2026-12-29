import unreal, traceback, json
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; ML=unreal.MaterialEditingLibrary
G=lambda n:getattr(unreal,'GeometryScript_'+n)
S=unreal.get_editor_subsystem(unreal.MetaHumanCharacterEditorSubsystem)
def presets():
    for n in 'Bo Bruce Cameron Dominic Isaiah Jorge Kelvin Lorenzo Mateo Mikel Omari Orlando Trey Victor Walter'.split():
        p=unreal.load_asset('/MetaHumanCharacter/Optional/Presets/'+n); k=p.get_editor_property('skin_settings').skin
        L('PRESET',n,'u %.2f v %.2f face %d body %d rough %s'%(k.u,k.v,k.face_texture_index,k.body_texture_index,k.get_editor_property('roughness')))
def load(p,lod):
    m=unreal.new_object(unreal.DynamicMesh); r=unreal.GeometryScriptMeshReadLOD(); r.lod_index=lod
    G('AssetUtils').copy_mesh_from_skeletal_mesh(unreal.load_asset(p),m,unreal.GeometryScriptCopyMeshFromAssetOptions(),r); return m
V=lambda m:G('List').convert_vector_list_to_array(G('MeshQueries').get_all_vertex_positions(m,False)[1])
def meshes():
    a=V(load('/Game/MHTest/Built/Player1/Body/SKM_Player1_BodyMesh',0)); b=V(load('/Game/MHTest/Built/Player2/Body/SKM_Player2_BodyMesh',0))
    d=[(x-y).length() for x,y in zip(a,b)]; L('BODY same?',len(a),len(b),'max diff',max(d),'mean',sum(d)/len(d),'top z',max(x.z for x in a))
    f=unreal.load_asset('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh'); L('FACE mats',[(str(m.material_slot_name),m.material_interface and m.material_interface.get_path_name()) for m in f.materials],'bones',f.skeleton.get_name())
    for l in range(8):
        try:
            m=load('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh',l); i=list(G('List').convert_index_list_to_array(G('Materials').get_all_triangle_material_i_ds(m)[1])); L('face lod',l,'v',len(V(m)),{q:i.count(q) for q in sorted(set(i))})
        except Exception as e: L('face lod',l,str(e)[:80]); break
def bones():
    ps=load('/Game/MHTest/Built/Player2/Body/SKM_Player2_BodyMesh',0); bw=G('BoneWeights'); r=bw.get_all_bones_info(ps); r=r[1] if isinstance(r,tuple) else r
    o=[]
    for b in r:
        w=b.world_transform; t=w.translation; q=w.rotation; o.append([str(b.name),b.parent_index,[t.x,t.y,t.z],[q.x,q.y,q.z,q.w]])
    json.dump(o,open(unreal.Paths.project_saved_dir()+'Review/player/bones.json','w')); L('bones',len(o))
def grooms():
    for a in sorted(E.list_assets('/Game/MHTest/Built/Player2',True)):
        x=unreal.load_asset(a); n=a.split('.')[0].replace('/Game/MHTest/Built/Player2/','')
        i=''
        if isinstance(x,unreal.Texture2D): i='%dx%d %s vt %s srgb %s'%(x.blueprint_get_size_x(),x.blueprint_get_size_y(),x.get_editor_property('compression_settings'),x.get_editor_property('virtual_texture_streaming'),x.get_editor_property('srgb'))
        if isinstance(x,unreal.MaterialInstanceConstant): i='parent '+x.get_editor_property('parent').get_path_name()
        if isinstance(x,unreal.StaticMesh): i='lods %d tris %d'%(x.get_num_lods(),x.get_num_triangles(0))
        L('A',type(x).__name__,n,i)
    b=unreal.load_asset('/MetaHumanCharacter/Optional/Grooms/Bindings/Hair/Hair_S_SweptUp_Binding'); 
    for k in('source_skeletal_mesh','target_skeletal_mesh','groom','groom_binding_type'):
        try: L('binding',k,b.get_editor_property(k))
        except Exception as e: L('binding',k,'?',str(e)[:90])
    g=unreal.load_asset('/Game/MHTest/Built/Player2/Grooms/Hair_S_SweptUp')
    for c in g.get_editor_property('hair_groups_cards'):
        L('cards lod',c.get_editor_property('lod_index'),c.get_editor_property('imported_mesh'),{k:str(c.textures.get_editor_property(k)) for k in('layout','textures')})
for f in(presets,meshes,bones,grooms):
    try: f()
    except Exception: L('FAILED',f.__name__,traceback.format_exc().replace('\n',' | '))
L('DONE')
