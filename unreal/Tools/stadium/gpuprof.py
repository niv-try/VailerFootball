# The graphics profiles in a run's log (r.ProfileGPU.ShowUI 0;ProfileGPU) side by side, passes over a limit: gpuprof.py log [ms] [depth]
import re,sys
L=open(sys.argv[1],encoding='utf-8',errors='replace').read().split('\n'); lim=float(sys.argv[2]) if len(sys.argv)>2 else .15; dep=int(sys.argv[3]) if len(sys.argv)>3 else 99; F=[]; cur=None
for l in L:
    if 'LogRHI: Display:' not in l: continue
    t=l.split('LogRHI: Display:')[1]
    if 'GPU Profile for Frame' in t: cur={} if 'raphics' in t else None; F+=[cur] if cur is not None else []; path=[]
    c=t.split('┃')
    if cur is None or len(c)<4: continue
    m=re.search(r'([\d.]+)% ┊[^│]*│\s*([\d.]+) ms',c[2])
    if not m: continue
    n=c[-1].rstrip() or c[-2].rstrip(); d=(len(n)-len(n.lstrip())-1)//3; path=path[:d]+[re.sub(r'\d{3,}.*|\(.*','',n.strip())]; k='/'.join(path[2:]); cur[k]=cur.get(k,0)+float(m.group(2))
for k in dict.fromkeys(k for f in F for k in f):
    v=[f.get(k,0) for f in F]
    if max(v)>=lim and k.count('/')<=dep: print(*['%7.2f'%x for x in v],'  '*k.count('/')+k.split('/')[-1][:80])
