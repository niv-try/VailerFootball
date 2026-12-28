# בונה את public/js/looks.js מתוך looks.txt
import json,re
R='/root/game/';d=json.load(open(R+'data/db.json',encoding='utf-8'));C={c['id']:c for c in d['clubs']};out={};miss=[]
for l in open(R+'tools/looks.txt',encoding='utf-8'):
    if l[0]=='#' or not l.strip():continue
    ab,rest=l.strip().split(' ',1);P=[p for p in d['players'] if (C[p[3]]['lg'] in('uefa.champions','esp.1') if ab in('EU','ES') else C[p[3]]['lg']=='isr.1' if ab=='IL' else C.get(p[3],{}).get('ab')==ab and C[p[3]]['lg']=='eng.1')] if True else 0
    P.sort(key=lambda p:-p[5])
    for e in rest.split(';'):
        k,v=e.rsplit(':',1);assert re.fullmatch(r'[1-7][a-z][knblyrgw][0-5]',v),e
        q=[p for p in P if k in p[1] and p[0] not in out]
        if q:out[q[0][0]]=v
        else:miss.append(ab+' '+k)
s=open(R+'tools/looks_base.js',encoding='utf-8').read().replace('/*DATA*/',json.dumps(out,separators=(',',':')).replace('"',"'").replace("'",'"'))
open(R+'public/js/looks.js','w',encoding='utf-8').write(s);print(len(out),'missing',miss)
