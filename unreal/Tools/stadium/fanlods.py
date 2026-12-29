# What the fan meshes really hold: triangles, points, texture channels and slot per level
import unreal
S=unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
if not S: unreal.load_module('StaticMeshEditor'); S=unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
for i in range(10):
    a=unreal.load_asset('/Game/VF/Stadium/SM_Fan_%d'%i); n=S.get_lod_count(a)
    unreal.log('MH fan %d lods %d'%(i,n)+' '.join(str((l,a.get_num_triangles(l),S.get_number_verts(a,l),S.get_num_uv_channels(a,l),S.get_lod_material_slot(a,l,0))) for l in range(n))+' screen '+str([round(x,3) for x in S.get_lod_screen_sizes(a)])+' r '+str(round(a.get_bounds().sphere_radius)))
