"""Objetos que el original dibuja por software girando texturas en la VRAM grafica (arbol de la fase 1, acido de la 4, engranajes de la 14,
puente de la 16 y guillotina de la 20): se capturan sus posturas del original para mostrarlas como sprites. Tambien la pared azul del
final de la fase 5 y los caracteres de la maquinaria de la 14."""
import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
from multiprocessing import Pool
W=lambda x,r:(int(x.arr('crtc',64)[2*r])<<8|int(x.arr('crtc',64)[2*r+1]))
gvv=lambda x:x.arr('gv',0x80000).reshape(512,512,2)
def ini(s):
    x=X(0); x.run(560); x.pw(0xd06,s);x.pw(0xca6,0);x.pw(0xca4,6)
    while x.w(0xca4)!=9: x.run(1)
    return x
def ir(x,cx,y=120,dx=12,n=4000,px=None):
    """vuela con el protagonista (invencible) hasta que la camara llega a cx"""
    for i in range(n):
        x.pw(0xcf8,0); x.pw(0x191a,16); x.pw(0xdaa,128+dx if px is None else px); x.pw(0xdae,y); x.pw(0xdac,0); x.pw(0xdb0,0); x.run(1)
        if (dx>0 and x.w(0xaa4)>=cx) or (dx<0 and x.w(0xaa4)<=cx): break
    return x
def quieto(x,y=120,px=128): x.pw(0xcf8,0); x.pw(0x191a,16); x.pw(0xdaa,px); x.pw(0xdae,y); x.pw(0xdac,0); x.pw(0xdb0,0)
def arbol():
    x=ir(ini(0),0x100); P={}
    for i in range(700):
        quieto(x,px=132 if x.w(0xaa4)<560 else 128); x.run(1); cam=x.w(0xaa4); k=x.w(0xcda); sx,sy=W(x,16),W(x,17)
        g=gvv(x)[(np.arange(256)+sy)&511][:,(np.arange(256)+sx)&511,0]
        if cam>=0x178 and g.any():
            ys,xs=np.nonzero(g); P[k]=(g[ys.min():ys.max()+1,xs.min():xs.max()+1].copy(),int(xs.min())+cam-512,int(ys.min()))   # la ultima imagen de cada angulo: ya completa
    ks=sorted(P); print('arbol',len(ks),ks[-1]); o=[P[min(ks,key=lambda k:abs(k-a))] for a in range(0,73,8)]; return o
def acido():
    x=ir(ini(3),226)
    for i in range(200): quieto(x,100); x.run(1)
    a=gvv(x)[64:192,384:416,1].copy(); o=[j for j in range(59) if x.w(0xe06+j*48)==0x78 and x.w(0xe06+j*48+0x20)==0x80][0]
    x.pw(0xe06+o*48+0x1c,3)
    for i in range(12): quieto(x,100); x.run(1)
    return [(a,0,0),(gvv(x)[64:192,384:416,1].copy(),0,0)]
def gira(x,ang,cmd,crop,mask=None):
    for i in range(12):
        x.pw(0xcda,ang); x.pw(0xcd8,cmd); quieto(x); x.run(1)
    return crop(gvv(x))
def guillotina():
    x=ir(ini(19),3300); o=[]
    for a in range(0,48,6):
        n=0; g=gira(x,a,1,lambda v:v[0:128,0:128,0].copy()); g[:2]=0; o.append((g,0,0))
    return o
def engranajes():
    x=ir(ini(13),420)
    f=lambda v:v[151:255,48:176].copy(); G=[gira(x,a,3,f) for a in range(0,8)]; h=lambda v:v[104:168,120:184].copy(); H=[gira(x,a,3,h) for a in range(0,16)]
    return G,H
def puente():
    x=ini(15)
    for i in range(1500):
        quieto(x,215,150); x.run(1)
        if x.w(0xaa8)>=1024: break
    ir(x,2380,120); print('puente',x.w(0xaa4),x.w(0xaa8),x.w(0xcd4),[x.w(a) for a in range(0xcd8,0xce8,2)]); r=[]
    o=[j for j in range(59) if x.w(0xe06+j*48) and x.w(0xe06+j*48+8)==162 and x.w(0xe06+j*48+0x20)==0][0]; b=0xe06+o*48; print('objeto',x.w(b))
    for t in(0,1):
        for a in range(0,-20,-4):
            for i in range(10): quieto(x); x.pw(b+0x1e,a*8&0xffff); x.pw(b+0x22,t); x.pw(b+0x1c,0); x.pw(b+0x24,200); x.run(1)
            r.append((gvv(x)[122:234,0:128,1].copy(),0,0))
    return r
def muro():
    x=ini(4)
    for i in range(6000):
        c=x.w(0xaa4); quieto(x,215 if c>2300 and x.w(0xaa8)<700 else 120,140); x.run(1)
        if c>=3700: break
    print('muro',c,x.w(0xaa8)); return x.arr('tv',0x80000).copy(),x.arr('spr',0x10000).copy()
def bg13():
    x=ini(13); u={}
    for i in range(1000):
        quieto(x,px=140); x.run(1)
        if i%16==0:
            s=x.arr('spr',0x10000); t=np.frombuffer(s[0xe000:0x10000].tobytes(),'>u2')&0xfff
            for e in np.unique(t): e=int(e); u[(e>>8&15,bytes(s[0x8000+(e&255)*32:0x8020+(e&255)*32]))]=1
        if x.w(0xaa4)>=2300: break
    return list(u)
F=dict(arbol=arbol,acido=acido,gui=guillotina,eng=engranajes,pue=puente,muro=muro,bg13=bg13)
def h(k): return k,F[k]()
if __name__=='__main__':
    ks=sys.argv[1:] or list(F)
    with Pool(4) as p: r=dict(p.map(h,ks,1))
    if sys.argv[1:]: r={**pickle.load(open(R+'extra.pkl','rb')),**r}
    pickle.dump(r,open(R+'extra.pkl','wb')); print({k:len(v) for k,v in r.items()})
