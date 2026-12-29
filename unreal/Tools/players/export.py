import unreal
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary
O=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+'Review/player/tex/'
B='/Game/MHTest/Built/Player2/'
for n in ['Face/Baked/T_Head_LOD%s_%s_VT'%(l,k) for l in('1','3','5to7') for k in('BC','N')]+['Face/Baked/T_Head_LOD1_SRMF_VT','Face/Baked/T_Head_LOD1_Scatter_VT','Body/Baked/T_Body_BC_VT','Face/Baked/T_EyeIrisL_BC','Face/Baked/T_EyeScleraL_BC','Grooms/Textures/Hair_S_SweptUp_CardsAtlas_Attribute','Grooms/Textures/Hair_S_SweptUp_RootUVSeedCoverage']:
    t=unreal.load_asset(B+n)
    x=unreal.AssetExportTask(); x.object=t; x.filename=O+n.split('/')[-1]+'.png'; x.automated=True; x.prompt=False; x.replace_identical=True; x.exporter=unreal.TextureExporterPNG()
    L(n,unreal.Exporter.run_asset_export_task(x))
L('eyes',[p for p in dir(unreal.MetaHumanCharacterEyesSettings()) if p[0]!='_'][:40]); L('iris',[p for p in dir(unreal.load_asset('/Game/MHTest/Player2').get_editor_property('eyes_settings').eye_left) if p[0]!='_'])
L('build',[p for p in dir(unreal.MetaHumanCharacterEditorBuildParameters()) if p[0]!='_'])
L('DONE')
