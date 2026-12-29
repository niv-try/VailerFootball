# Ordinary streamed textures for the players in /Game/VF/Players, made from the baked MetaHuman ones. -VFHeads=A,B limits the heads.
import unreal, os, re, traceback
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary; OUT='/Game/VF/Players/'
WHO={'P':'Player2',**{x:'H_'+x for x in 'ABCDEFGHIJK'}}; B='/Game/MHTest/Built/'; C='/Game/MHTest/Common/'; X=C+'Optional/Clothing/DefaultGarment/ClothAssets/bodyShapeA/Textures/DG_bodyShapeA_'; Y=C+'Optional/Clothing/Common/Materials/Textures/Clothing/'
TC=unreal.TextureCompressionSettings; PNG=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+'Review/player/tex/'
def tex(src,name,size,tc=None,force=False):
    p=OUT+name
    if E.does_asset_exist(p):
        if not force: return unreal.load_asset(p)
        E.delete_asset(p)
    t=unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset(name,OUT[:-1],unreal.load_asset(src)); assert t,src
    t.set_editor_property('virtual_texture_streaming',False); t.set_editor_property('max_texture_size',size); t.set_editor_property('lod_group',unreal.TextureGroup.TEXTUREGROUP_CHARACTER); t.set_editor_property('never_stream',False)
    if tc: t.set_editor_property('compression_settings',tc)
    E.save_loaded_asset(t,False); return t
def png(t,n):
    x=unreal.AssetExportTask(); x.object=t; x.filename=PNG+n+'.png'; x.automated=True; x.prompt=False; x.replace_identical=True; x.exporter=unreal.TextureExporterPNG(); return unreal.Exporter.run_asset_export_task(x)
def shared():
    d=B+'Player2/'
    tex(d+'Body/Baked/T_Body_BC_VT','T_Body_BC',1024); tex(d+'Body/Baked/T_Body_N_VT','T_Body_N',1024); tex(d+'Body/Baked/T_Body_SRMF_VT','T_Body_S',512)
    tex(d+'Face/Baked/T_EyeIrisL_BC','T_Iris',512); tex(d+'Face/Baked/T_EyeScleraL_BC','T_Sclera',512); tex(C+'Textures/Eyelashes/T_Eyelashes_S_Sparse_Coverage','T_Lash',512)
    for k in('Shirt','Short'): tex(X+k+'_Normal','T_%s_N'%k,2048 if k=='Shirt' else 1024); tex(X+k+'_AO','T_%s_AO'%k,1024 if k=='Shirt' else 512,TC.TC_MASKS)
    tex(Y+'Micros/micro_knit_front_N','T_Knit_N',512); tex(Y+'Wrinkles/crease_a_tileable_N','T_Crease_N',1024)
    G='/MetaHumanCharacter/Optional/Grooms/GroomAssets/Hair/'
    for n in 'Hair_S_Casual Hair_S_Clean Hair_S_Messy Hair_S_SweptUp Hair_S_SideSweptFringe Hair_S_SlickBack Hair_S_Coil Hair_S_CurlyFade Hair_S_AfroFade Hair_S_Cornrows Hair_S_PulledBack Hair_M_TwistedBraids Hair_L_AfroCurly'.split():
        tex(G+n+'/'+n+'_CardsAtlas_Attribute','T_%s_A'%n,1024)
        r=[p for p in(G+n+'/'+n+s for s in('_RootUVSeedCoverage','_RooUVSeedCoverage')) if unreal.load_asset(p)]; tex(r[0],'T_%s_R'%n,512)
    s=C+'Lookdev_UHM/Skin/Materials/SSP_skin_unified'
    if not E.does_asset_exist(OUT+'SSP_Skin'): E.duplicate_asset(s,OUT+'SSP_Skin'); E.save_asset(OUT+'SSP_Skin',False)
    L('shared ok')
def heads(only):
    for x in only:
        d=B+WHO[x]+'/Face/Baked/T_Head_LOD1_'
        if not E.does_asset_exist(d+'BC_VT'): L('not built',x); continue
        tex(d+'BC_VT','T_Head_%s_BC'%x,2048); tex(d+'N_VT','T_Head_%s_N'%x,2048); tex(d+'SRMF_VT','T_Head_%s_S'%x,1024); L('head tex',x,png(unreal.load_asset(d+'BC_VT'),'face_'+x))
def masks():                                                           # written by masks.mjs
    for n in('T_Brow','T_Beard','T_Scalp'):
        f=PNG+n+'.png'
        if not os.path.exists(f): L('no',f); continue
        t=unreal.AssetImportTask()
        for k,v in dict(filename=f,destination_path=OUT[:-1],destination_name=n,automated=True,save=False,replace_existing=True).items(): t.set_editor_property(k,v)
        unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([t]); a=unreal.load_asset(OUT+n); a.set_editor_property('srgb',False); a.set_editor_property('compression_settings',TC.TC_BC7); a.set_editor_property('lod_group',unreal.TextureGroup.TEXTUREGROUP_CHARACTER); E.save_loaded_asset(a,False); L('mask',n)
cmd=unreal.SystemLibrary.get_command_line(); q=re.search(r'-VFHeads=([\w,]+)',cmd)
for f in(shared,masks,lambda:heads(q.group(1).split(',') if q else list(WHO))):
    try: f()
    except Exception: L('FAILED',traceback.format_exc().replace('\n',' | '))
L('DONE')
