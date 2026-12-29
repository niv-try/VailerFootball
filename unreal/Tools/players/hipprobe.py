# which bodies still have their hips
import unreal,os,sys
exec(open(os.path.join(os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0].endswith('.py') else __file__)),'kit.py'),encoding='utf-8').read())
r=unreal.AssetRegistryHelpers.get_asset_registry(); L('assets',len(E.list_assets('/Game/MHTest',True,False)))
for a in E.list_assets('/Game/MHTest',True,False):
    a=a.split('.')[0]
    if 'BodyMesh' in a and not a.endswith('_DNA') and ('H_A/' in a or 'Player' in a or 'Combined' in a):
        try:
            m=load(a,0); v=verts(m); T=tris(m); L('hips',a,len(T),[sum(1 for t in T if z<=v[t[0]][2]<z+10 and abs(v[t[0]][0])<24) for z in range(0,150,10)])
        except Exception as e: L('hips',a,'ERR',e)
for a in ('/MetaHumanCharacter/Optional/Clothing/DefaultGarment/ClothAssets/bodyShapeA/bodyShapeA_CombinedSkelMesh','/MetaHumanCharacter/Body/IdentityTemplate/SKM_Body'):
    try:
        m=load(a,0); v=verts(m); T=tris(m); L('hips',a,len(T),[sum(1 for t in T if z<=v[t[0]][2]<z+10 and abs(v[t[0]][0])<24) for z in range(0,150,10)])
    except Exception as e: L('hips',a,'ERR',e)
for a in E.list_assets('/MetaHumanCharacter/Body',True,False): L('plug',a)
m=outfit(0); v=verts(m); T=tris(m); I=mats(m); s=[t for t,i in zip(T,I) if i==0]; L('shorts',len(s),'z',min(v[k][2] for t in s for k in t),max(v[k][2] for t in s for k in t),[sum(1 for t in s if z<=v[t[0]][2]<z+5) for z in range(50,110,5)])
