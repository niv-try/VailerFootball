# Where each hair sits on Epic's groom head and how the head sections are ordered
import unreal,os,re
s=open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()),'Tools/players/heads2.py'),encoding='utf-8').read(); exec(s[:s.index("def main():")])
b=lambda v:[[round(min(p[i] for p in v),1),round(max(p[i] for p in v),1)] for i in(0,1,2)]
L('groom head',b(gv),'centre',GC)
for st in STYLE:
    v=verts(load(pieces(st)[1][0],0)); h=verts(load(pieces(st)[2][0],0)); L(st,STYLE[st],'cards',b(v),'helmet',b(h))
v=verts(load('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh',1)); L('face',b(v),'c',centre(v))
for n in('SKM_Head_P',):
    a=unreal.load_asset(OUT+n); L([str(m.material_slot_name) for m in a.materials])
for l in(0,1,2):
    m=load('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh',l); v=verts(m); i=mats(m); T=[(t.x,t.y,t.z) for t in LI.convert_triangle_list_to_array(Q.get_all_triangle_indices(m,False)[1])]
    for q in sorted(set(i)): L('lod',l,'sec',q,'n',i.count(q),b([v[k] for t,c in zip(T,i) if c==q for k in t]))
a=unreal.load_asset('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh'); L([str(m.material_slot_name) for m in a.materials])
L('DONE')
