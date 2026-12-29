# Exports the baked groom masks (face layout) and the hair atlases as PNG for masks.mjs
import unreal, os
L=lambda *a: unreal.log('MH '+' '.join(str(x) for x in a)); E=unreal.EditorAssetLibrary
O=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+'Review/player/tex/m/'; os.makedirs(O,exist_ok=True)
G='/MetaHumanCharacter/Optional/Grooms/GroomAssets/'
def out(p,n):
    t=unreal.load_asset(p)
    if not t: L('missing',p); return
    x=unreal.AssetExportTask(); x.object=t; x.filename=O+n+'.png'; x.automated=True; x.prompt=False; x.replace_identical=True; x.exporter=unreal.TextureExporterPNG(); L(n,unreal.Exporter.run_asset_export_task(x))
for k,s in(('Beards','Beard_S_Stubble Beard_M_Stubble Goatee_S_ChinStrap'),('Mustaches','Mustache_S_Stubble Mustache_M_Stubble Mustache_L_Stubble'),('Eyebrows','Eyebrows_M_Dense Eyebrows_M_Full Eyebrows_M_Messy Eyebrows_M_Natural Eyebrows_M_SlightArch Eyebrows_M_Thick'),('Hair','Hair_S_BuzzCut Hair_S_CoilBuzzCut Hair_S_360Waves Hair_S_CurlyFade Hair_S_AfroFade Hair_S_PulledBack')):
    for n in s.split(): out('%s%s/%s/%s_baked'%(G,k,n,n),n)
out(G+'Eyebrows/Eyebrows_M_FlatThick/Eyebrows_M_ThickFlat_baked','Eyebrows_M_FlatThick')
for n in 'Hair_S_Casual Hair_S_Clean Hair_S_Messy Hair_S_SweptUp Hair_S_SideSweptFringe Hair_S_SlickBack Hair_S_Coil Hair_S_CurlyFade Hair_S_AfroFade Hair_S_Cornrows Hair_S_PulledBack Hair_M_TwistedBraids Hair_L_AfroCurly'.split():
    for s in('_CardsAtlas_Attribute',):
        out(G+'Hair/%s/%s%s'%(n,n,s),n+s)
L('DONE')
