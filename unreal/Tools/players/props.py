# For the dressing room: SM_Shirt (a shirt on its hanger), SM_Boot, and where eyes and lips are in every head (Source/VailerMatch/VFFaces.inl). -VFFaces only measures.
import unreal, math, traceback, os, sys
HERE='C:/Users/liamm/Documents/Unreal Projects/VailerMatch/Tools/players/'
exec(open(HERE+'kit.py',encoding='utf-8').read())
OUT='/Game/VF/Room/'; CMD=unreal.SystemLibrary.get_command_line()
def bind(m,reg,T,v):                                                   # what the kit's material wants to know: where each point was on the body, and what it is
    UV.set_num_uv_sets(m,4)
    for i,t in enumerate(T):
        for ch,f in((2,lambda k:(v[k][0]/100,v[k][2]/100)),(3,lambda k:(v[k][1]/100,reg[i]))):
            u=unreal.GeometryScriptUVTriangle(); u.uv0,u.uv1,u.uv2=[V2(*f(k)) for k in t]; UV.set_mesh_triangle_u_vs(m,ch,i,u,True)
def asset(ms,name):
    p=OUT+name
    if E.does_asset_exist(p): E.delete_asset(p)
    o=unreal.GeometryScriptCreateNewStaticMeshAssetOptions(); o.enable_recompute_normals=False; o.enable_recompute_tangents=False
    for k,x in(('enable_nanite',False),('enable_collision',False)):
        try: o.set_editor_property(k,x)
        except Exception: pass
    r=G('NewAssetUtils').create_new_static_mesh_asset_from_mesh_lods(ms,p,o); a=unreal.load_asset(p); a.set_material(0,unreal.load_asset('/Game/VF/Players/M_Kit')); b=a.get_bounding_box(); L(name,[round(x,1) for x in(b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z)],'lods',a.get_num_lods()); E.save_loaded_asset(a,False)
def shirt(lod):
    m=outfit(lod); I=mats(m); drop(m,[i for i,k in enumerate(I) if k==0]); v=verts(m); T=tris(m); bind(m,[1]*len(T),T,v)
    def hang(p):
        x,y,z=p; s=1 if x>=0 else -1; ax=abs(x)
        q=(ax-17.5,z-143.5); t=q[0]*.61-q[1]*.79; w=max(0,min(1,(ax-15.5)/6))*max(0,min(1,(z-112)/8+max(0,(ax-19)/3))); w=w*w*(3-2*w); a=math.radians(27)*w   # empty sleeves drop
        ax=17.5+q[0]*math.cos(a)+q[1]*math.sin(a); z=143.5-q[0]*math.sin(a)+q[1]*math.cos(a)
        y=(y+.6)*(.40+.10*max(0,min(1,(z-140)/12))); d=max(0,(146-z)/50); y+=.9*math.sin(x*.23+1)*d; z-=1.2*d*math.sin(x*.12+.6)*d
        return (-s*ax,-y,z-122)
    put(m,[hang(p) for p in v]); finish(m); setmats(m,[0]*len(T)); return m
def boot(lod):
    m=feet(lod); I=mats(m); v=verts(m); T=tris(m); drop(m,[i for i,(t,k) in enumerate(zip(T,I)) if k==0 or v[t[0]][0]<0]); I=mats(m); v=verts(m); T=tris(m); bind(m,[2+k for k in I],T,v)
    lo=min(p[2] for p in v); put(m,[(foot(p)[0],foot(p)[1]-11,p[2]-lo) for p in v]); finish(m); setmats(m,[0]*len(T)); return m
def faces():
    out=[]
    for X in 'PABCDEFGHIJK':
        m=load('/Game/VF/Players/SKM_Head_'+X,0); v=verts(m); T=tris(m); I=mats(m); ey=set(k for t,i in zip(T,I) if i==1 for k in t if v[k][0]>0)
        c=[(min(v[k][j] for k in ey)+max(v[k][j] for k in ey))/2 for j in(0,1,2)]; r=(max(v[k][2] for k in ey)-min(v[k][2] for k in ey))/2
        hd=set(k for t,i in zip(T,I) if i==0 for k in t); pr={}
        for k in hd:
            x,y,z=v[k]
            if abs(x)<.35 and c[2]-11<z<c[2] and y>c[1]-3: b=round((z-c[2])/.12); pr[b]=max(pr.get(b,-99),y)
        ks=sorted(pr); sm=lambda b:max([pr[k] for k in ks if abs(k-b)<=1]); cand=[b for b in ks if -8.35<b*.12<-7.1]; best=min(cand,key=sm); my,mz=sm(best),c[2]+best*.12
        L('face',X,'eye',[round(q,2) for q in c],round(r,2),'mouth',round(my,2),round(mz,2),'profile',[(round(b*.12,1),round(pr[b],1)) for b in ks[::3]])
        out.append('\t{TEXT("%s"), FLinearColor(%.2ff, %.2ff, %.2ff, %.2ff), FLinearColor(%.2ff, %.2ff, 2.45f, %.2ff)},\n'%(X,c[0],c[1],c[2],r,my,mz,c[1]-7))
    open(HERE+'../../Source/VailerMatch/VFFaces.inl','w').write(''.join(out))
for f in((faces,) if '-VFFaces' in CMD else (faces,lambda:asset([shirt(l) for l in(0,1,2)],'SM_Shirt'),lambda:asset([boot(l) for l in(0,1,2)],'SM_Boot'))):
    try: f()
    except Exception: L('FAILED',traceback.format_exc().replace('\n',' | '))
L('DONE')
