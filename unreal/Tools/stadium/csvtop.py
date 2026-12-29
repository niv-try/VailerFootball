# Averages of a profile's columns, highest first: csvtop.py file.csv [file2.csv]; with two files also the difference. Then the slowest frames.
import csv,sys
def load(p):
    r=list(csv.reader(open(p,encoding='utf-8',errors='replace'))); h=r[0]; d={}
    for i,n in enumerate(h):
        v=[]
        for x in r[1:]:
            try: v.append(float(x[i]))
            except Exception: pass
        if len(v)>50: d[n]=v
    return d
F=[load(p) for p in sys.argv[1:3]]; m=lambda v:sum(v)/len(v)
k=[n for n in F[0] if n.startswith('GPU/') or n in('FrameTime','GPUTime','RenderThreadTime','GameThreadTime','RHIThreadTime') or 'Draw' in n or 'Primitives' in n]
for n in sorted(k,key=lambda n:-m(F[0][n]))[:45]: print('%-44s'%n,*['%10.2f'%m(f[n]) if n in f else '         -' for f in F])
t=F[0]['FrameTime']; print('slowest frames:',sorted(((round(x,1),i) for i,x in enumerate(t)),reverse=True)[:10])
