import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
x=X(0);x.run(560);x.pw(0xd06,23);x.pw(0xca6,0);x.pw(0xca4,6)
while x.w(0xca4)!=9: x.run(1)
x.run(60);x.pw(0x1968,x.w(0x1968)|1)
while x.w(0xca4)!=13: x.run(1)
b=x.arr('bpt',0x28000)
n=C.c_uint32.in_dll(x.l,'nblog'); bl=x.arr('blog',65536*10,C.c_uint32).reshape(-1,10); n.value=0
import dradis as D,struct
for a in range(0,0x463e0,2):
    if struct.unpack_from('>H',D.img,a)[0]==0x4e40: b[a//2]=1
F=[]; k=0; ns=C.c_int.in_dll(x.l,'nospr'); ly=C.c_int.in_dll(x.l,'layers')
while x.w(0xca4)==13 and k<6200:
    x.run(9); ns.value=0; ly.value=0xdf; x.run(1); k+=10; F.append((k,x.w(0xca6),x.img().copy())); ns.value=0; ly.value=0xff
fr0=0; print(k,[(hex(int(q[0])),hex(int(q[2])&255),int(q[1])) for q in bl[:n.value] if (int(q[2])&255)>=0xb0]); pickle.dump(F,open(R+'fin.pkl','wb'))
sheet([f[2] for f in F[130:470:9]],10,R+'png/q.png')
