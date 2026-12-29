# What the slowest 1 % of the frames have that the others do not: csvslow.py file.csv ... ; columns by how much more they take there.
import csv,sys
for p in sys.argv[1:]:
    r=list(csv.reader(open(p,encoding='utf-8',errors='replace'))); h=r[0]; q=h.index('FrameTime'); d=[]
    for x in r[6:]:
        try: float(x[q]); d.append(x)
        except Exception: pass
    def f(x,i):
        try: return float(x[i])
        except Exception: return 0.
    d.sort(key=lambda x:f(x,q)); k=max(1,len(d)//100); s=d[-k:]; m=lambda a,i:sum(f(x,i) for x in a)/len(a); mid=d[len(d)//4:len(d)*3//4]
    c=[(m(s,i)-m(mid,i),n,m(mid,i),m(s,i)) for i,n in enumerate(h) if n.startswith('Exclusive/') or n in('FrameTime','GPUTime','RenderThreadTime','GameThreadTime','RHIThreadTime')]
    pc=lambda z:f(d[min(len(d)-1,int(len(d)*z))],q)
    print('==',p,len(d),'frames, median %.1f, 95%% %.1f, 99%% %.1f, worst %.1f ms'%(pc(.5),pc(.95),pc(.99),pc(1)),'slow group',k)
    for a,n,b,e in sorted(c,reverse=True)[:12]: print('   %+6.2f  %5.2f -> %5.2f  %s'%(a,b,e,n))
