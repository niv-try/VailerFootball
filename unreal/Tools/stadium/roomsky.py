# The even grey sky of the dressing room: a copy of the engine's own cube, because only /Game/VF is packed for certain.
import unreal
B='/Game/VF/Room/T_RoomSky'; L=unreal.EditorAssetLibrary
o=unreal.load_object(None,'/Engine/EngineResources/GrayLightTextureCube.GrayLightTextureCube')
n=unreal.load_object(None,B+'.T_RoomSky') if L.does_asset_exist(B) else unreal.AssetToolsHelpers.get_asset_tools().duplicate_asset('T_RoomSky','/Game/VF/Room',o)
print('ROOMSKY',o,n,n and L.save_loaded_asset(n,False)); print('SETUP DONE')
