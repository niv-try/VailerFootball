import csv,sys
for f in sys.argv[1:]:
    r=list(csv.reader(open(f,encoding='utf-8',errors='replace'))); h=r[0]; q=h.index('FrameTime'); e=h.index('GPUTime') if 'GPUTime' in h else q; d=[x for x in r[1:] if len(x)>max(q,e) and x[q].replace('.','',1).isdigit() and x[e].replace('.','',1).isdigit()] # the last row is a footer, not a picture
    g=lambda n:[float(x[h.index(n)]) for x in d if len(x)>h.index(n) and x[h.index(n)].replace('.','',1).isdigit()]
    t=sorted(g('FrameTime')[5:]); k=max(1,len(t)//100); w=t[-k:]
    print(f.split('csv-')[-1],'frames',len(t),'avg fps %.1f'%(1000*len(t)/sum(t)),'slowest 1%% fps %.1f'%(1000/(sum(w)/k)),*['%s %.1f'%(n,sum(g(n))/max(1,len(g(n)))) for n in h if n in('GPUTime','GameThreadTime','RenderThreadTime') or 'GPUMem' in n and ('Local' in n)])
