# final: imagen de fondo + paginas de creditos (1bpp) -> end.pkl ; necesita fin.pkl (tools/fin.py)
import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from title import *
F=pickle.load(open(R+'fin.pkl','rb')); G=[(k,i) for k,s,i in F if 2300<k<5000]
base=next(i for k,i in G if k>=4740)
def mask(i,k): m=(i.max(-1)<120)&(base.max(-1)>200); m[112 if k>2130 else 46:]=0; return m
ms=[(k,mask(i,k)) for k,i in [(k,i) for k,s,i in F if 1400<k<4800]]; pg=[];last=None
for n in range(1,len(ms)-1):
    k,m=ms[n]; same=(m==ms[n+1][1]).mean()
    if (m!=ms[n+1][1]).sum()>6 or (m!=ms[n-1][1]).sum()>6: continue
    if m.sum()<40: m=m&False
    if last is None or (m!=last).sum()>30: pg.append((k,m)); last=m
print(len(pg),[(k,int(m.sum())) for k,m in pg])
d,o=quant(base[8:232],True); cram=bytearray(d[2]); print('tiles',len(d[0])//32)
tl={bytes(8):0}; P=[]
for k,m in pg:
    q=m[8:112].reshape(13,8,32,8).transpose(0,2,1,3).reshape(416,8,8); P.append((k,[tl.setdefault(np.packbits(t,axis=1).tobytes(),len(tl)) for t in q]))
print('letras',len(tl)); pickle.dump((d[0],d[1],bytes(cram),b''.join(tl),P),open(R+'end.pkl','wb'))
v=[base[8:232],o]
for k,m in pg: t=o.copy(); t[m[8:232]]=0; v.append(t)
while len(v)%6: v.append(o*0)
Image.fromarray(np.vstack([np.hstack(v[i:i+6]) for i in range(0,len(v),6)])).save(R+'png/q.png')
