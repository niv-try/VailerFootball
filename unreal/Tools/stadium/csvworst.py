# The single worst frames and what was long in each, against the median: csvworst.py n file.csv ...
import csv,sys
n=int(sys.argv[1])
for p in sys.argv[2:]:
    r=list(csv.reader(open(p,encoding='utf-8',errors='replace'))); h=r[0]; q=h.index('FrameTime'); d=[]
    def f(x,i):
        try: return float(x[i])
        except Exception: return 0.
    for k,x in enumerate(r[6:],5):
        if len(x)>q and f(x,q)>0: d.append((k,x))
    med=[sorted(f(x,i) for _,x in d)[len(d)//2] for i in range(len(h))]
    print('==',p,len(d),'median',round(med[q],1))
    for k,x in sorted(d,key=lambda t:-f(t[1],q))[:n]:
        c=sorted(((f(x,i)-med[i],a) for i,a in enumerate(h) if a.startswith('Exclusive/') or a in('GPUTime','RenderThreadTime','GameThreadTime','RHIThreadTime')),reverse=True)[:5]
        print('  frame',k,round(f(x,q),1),'ms:',', '.join('%s %+.1f'%(a.replace('Exclusive/','').replace('RenderThread/','RT/').replace('GameThread/','GT/'),v) for v,a in c))
