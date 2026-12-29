import unreal,os
s=open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()),'Tools/players/heads2.py'),encoding='utf-8').read(); exec(s[:s.index("gv=verts(")])
def uvr(p,l):
    m=load(p,l); i=mats(m); r={}
    for t,q in enumerate(i):
        if q==0: continue
        u=[x for x in Q.get_triangle_u_vs(m,0,t) if isinstance(x,unreal.Vector2D)]
        for a in u: k=r.setdefault(q,[9,-9,9,-9]); k[0]=min(k[0],a.x);k[1]=max(k[1],a.x);k[2]=min(k[2],a.y);k[3]=max(k[3],a.y)
    L(p.split('/')[-1],l,{q:(i.count(q),[round(z,3) for z in k]) for q,k in r.items()})
uvr('/Game/MHTest/Built/Player2/Face/SKM_Player2_FaceMesh',0)
for l in(0,1,2): uvr(OUT+'SKM_Head_P',l)
PNG=unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_saved_dir())+'Review/player/tex/'
for n in('T_Iris','T_Sclera','T_Lash'):
    x=unreal.AssetExportTask(); x.object=unreal.load_asset(OUT+n); x.filename=PNG+n+'.png'; x.automated=True; x.prompt=False; x.replace_identical=True; x.exporter=unreal.TextureExporterPNG(); L(n,unreal.Exporter.run_asset_export_task(x))
b=lambda v:[[round(min(p[i] for p in v),1),round(max(p[i] for p in v),1)] for i in(0,1,2)]
for h in('MH_Groom_Head','SKM_Groom_Head_Legacy01','SKM_Groom_Head_Legacy02'):
    try: L(h,b(verts(load(GR+'GroomMesh/'+h,0))))
    except Exception as e: L(h,e)
L('DONE')
