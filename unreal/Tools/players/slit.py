import unreal,os
s=open(os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()),'Tools/players/heads2.py'),encoding='utf-8').read(); exec(s[:s.index("ref=load(")])
for l in(0,1):
    m=load(OUT+'SKM_Body_S',l); v=verts(m); T=[(t.x,t.y,t.z) for t in LI.convert_triangle_list_to_array(Q.get_all_triangle_indices(m,False)[1])]; d={}
    for i,t in enumerate(T):
        c=[sum(v[k][j] for k in t)/3 for j in(0,1,2)]
        if not(14<abs(c[0])<24 and 84<c[2]<100 and abs(c[1])<6): continue
        u=lambda ch:[x for x in Q.get_triangle_u_vs(m,ch,i) if isinstance(x,unreal.Vector2D)][0]
        r=round(u(3).y,1); a=u(1); z=u(2).y; k=(r,int(c[2]//3*3),'+' if c[0]>0 else '-'); d.setdefault(k,[]).append((round(abs(c[0]),1),round(a.x,1),round(a.y,1),round(z,2)))
    for k in sorted(d): L('lod',l,k,len(d[k]),'x',min(q[0] for q in d[k]),max(q[0] for q in d[k]),'u1',d[k][len(d[k])//2])
L('DONE')
