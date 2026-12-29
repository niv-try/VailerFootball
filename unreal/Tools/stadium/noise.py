# Writes Import/Stadium/noise.png, 512 x 512, seamless: red = value noise, 32 cells across; green = three octaves of it. Our own picture, no licence needed.
import random,zlib,struct,os,sys
N=512; R=random.Random(5)
def layer(c):
    g=[[R.random() for _ in range(c)] for _ in range(c)]; s=N//c; w=[(lambda f:f*f*(3-2*f))(i/s) for i in range(s)]; out=[]
    for y in range(N):
        a,b=g[y//s],g[(y//s+1)%c]; t=w[y%s]; row=[p+(q-p)*t for p,q in zip(a,b)]; out.append([row[x//s]+(row[(x//s+1)%c]-row[x//s])*w[x%s] for x in range(N)])
    return out
A,B,C=layer(32),layer(64),layer(128); q=lambda v:max(0,min(255,int(v*255+.5)))
raw=b''.join(b'\0'+bytes(k for x in range(N) for k in(q(A[y][x]),q(A[y][(x+171)%N]*.5+B[y][x]*.3+C[y][x]*.2),0)) for y in range(N))
ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../Import/Stadium/noise.png'),'wb').write(b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))+ch(b'IDAT',zlib.compress(raw,9))+ch(b'IEND',b''))
