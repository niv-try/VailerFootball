# when the slow frames come: csvspikes.py limit_ms file.csv ...   A steady beat between them means something outside the game that runs on a clock.
import csv,sys
for f in sys.argv[2:]:
    r=list(csv.reader(open(f))); i=r[0].index('FrameTime'); t=[]
    for x in r[1:]:
        try: t.append(float(x[i]))
        except (ValueError,IndexError): pass
    c=0; o=[]
    for v in t:
        c+=v
        if v>float(sys.argv[1]): o.append('%.1fs:%.0f'%(c/1000,v))
    s=sorted(t); n=len(s); print(f[-10:-4],n,'median %.1f, 99 %% under %.1f ms'%(s[n//2],s[int(n*.99)]),o)
