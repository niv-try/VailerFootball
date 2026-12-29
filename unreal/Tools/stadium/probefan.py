import unreal
src=open('C:/Users/liamm/Documents/Unreal Projects/VailerMatch/Tools/stadium/fans.py',encoding='utf-8').read(); exec(src[:src.index('import re\n')])
m=person('P','s0',1,0,0,0,0); v=verts(m); T=tris(m); reg=mats(m); top=set(k for t,q in zip(T,reg) if q==1 for k in t); po=pose(FANS[0][6]); a=skin(m,po,v,top); L('verts',len(v),'neck',po[1][BI['neck_01']],J[BI['neck_01']],'pelvis',J[BI['pelvis']],po[1][BI['pelvis']])
def wt(k):
    w=BW.get_vertex_bone_weights(m,k); w=next((x for x in(w if isinstance(w,tuple) else(w,)) if isinstance(x,(list,unreal.Array))),[]); return [(BN[e.bone_index],round(e.weight,2)) for e in w if e.weight>.05]
r=sorted(((max(math.dist(a[t[i]],a[t[i-1]]) for i in range(3)),i) for i,t in enumerate(T) if reg[i]==1),reverse=True)[:7]
R=lambda p:tuple(round(x) for x in p)
for d,i in r: L('long',round(d),[(R(v[k]),R(a[k]),wt(k)) for k in T[i]])
b=[k for k in range(len(v)) if k in top and v[k][2]<95]; L('hem',[(R(v[k]),R(a[k])) for k in b[:30]])
L('DONE')
