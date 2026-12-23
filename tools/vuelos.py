"""Recorre cada fase original entera, volando e invencible, y anota lo que no sale al principio: sprites (con su paleta) y cambios de paleta.
Salida: vuelos.pkl = {fase: ([(paleta 256-511, cuadros)], Counter{(banco, patron): n}, (min,max) de los colores 0-255)}"""
import sys,os,pickle,collections
import numpy as np
from multiprocessing import Pool
R=(__import__('os').environ['DRA_ROOT']+'/')
def sv(v): return v-65536 if v>32767 else v
def cambian(G):
    # cuanto se aparta cada color del fondo (0-255) de su valor inicial, sin contar los fundidos (paleta entera): [(r,g,b) min, max]
    g=np.stack(G).astype(int); c=g[:,0::2]<<8|g[:,1::2]; m=np.stack([c>>6&31,c>>11,c>>1&31],2); base=np.median(m,0); d=np.abs(m-base).max(2)>1; ok=d.mean(1)<.3
    return m[ok].min(0) if ok.any() else base,m[ok].max(0) if ok.any() else base
def vuela(sec,N=2400,seq='RLULURURDLDRD'):
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from x68 import X
    x=X(0); x.run(560); x.pw(0xd06,sec);x.pw(0xca6,0);x.pw(0xca4,6); n=0
    while x.w(0xca4)!=9 and n<1500: x.run(1); n+=1
    x.run(30); G=[]; P=collections.Counter(); S=collections.Counter(); leg=quiet=0; last=None; t=x.w(0xcaa)
    for i in range(N):
        if x.w(0xca4)!=9 or x.w(0xd06)!=sec: break
        x.pw(0xcf8,0); x.pw(0x191a,16); nt=x.w(0xcaa)
        if nt!=t:
            dt=min(4,(nt-t)&0xffff); t=nt; cam=(sv(x.w(0xaa4)),sv(x.w(0xaa8))); quiet=0 if cam!=last else quiet+dt; last=cam
            if quiet>45: leg+=1; quiet=0
            if leg>=len(seq): break
            d=seq[leg]; x.pw(0xdaa,128+4*dt if d=='R' else 128-4*dt if d=='L' else 128); x.pw(0xdae,100 if d=='U' else 215 if d=='D' else(150 if nt//64&1 else 120)); x.pw(0xdac,0);x.pw(0xdb0,0)
        x.run(1)
        if i%8==0:
            G.append(x.arr('io_vc',0x700)[:0x200].copy()); P[x.arr('io_vc',0x700)[0x200:0x400].tobytes()]+=1; s=x.arr('spr',0x10000)
            for e in s[:1024].reshape(-1,8):
                if e[7]&3: S[(int(e[4]&15),bytes(s[0x8000+int(e[5])*128:0x8080+int(e[5])*128]))]+=1
    return sec,([(np.frombuffer(k,'>u2').astype('>u2'),n) for k,n in P.most_common()],S,cambian(G))
def puertas(sec):
    """lo mismo cruzando las puertas de dentro de la fase (el laboratorio de la 20...); las salas con decorado propio van en salas.py"""
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); import salas; x=salas.abre(sec); x.pw(0xd06,sec);x.pw(0xca6,0);x.pw(0xca4,6); G=[]; n=0
    while x.w(0xca4)!=9 and n<1500: x.run(1); n+=1
    P=collections.Counter(); S=collections.Counter(); x.pw(0x1974,0x77); x.run(30)
    def mira(m,i):
        m.pw(0xcf8,0); m.pw(0x191a,16)
        if i%8==0 and m.w(0xca4)==9:
            P[m.arr('io_vc',0x700)[0x200:0x400].tobytes()]+=1; s=m.arr('spr',0x10000)
            for e in s[:1024].reshape(-1,8):
                if e[7]&3: S[(int(e[4]&15),bytes(s[0x8000+int(e[5])*128:0x8080+int(e[5])*128]))]+=1
    salas.viaja(x,sec,2400,mira); return sec,[(np.frombuffer(k,'>u2').astype('>u2'),n) for k,n in P.most_common()],S
if __name__=='__main__':
    with Pool() as p:
        r=dict(p.imap_unordered(vuela,range(24),1))
        for sec,P,S in p.imap_unordered(puertas,[s for s in range(24) if s not in(14,20,21,23)],1):
            a,b,c=r[sec]; k={q.tobytes() for q,_ in a}; na=sum(n for _,n in a)
            nu=[(q,n) for q,n in P if q.tobytes() not in k and n>=12]   # paletas nuevas que duran
            if nu: print('puertas: fase',sec+1,'paletas nuevas',[n for _,n in nu]); r[sec]=(a+[(q,max(n,na//12)) for q,n in nu],b+S,c)
    pickle.dump(r,open(R+'vuelos.pkl','wb'))
    for s in sorted(r): print(s+1,'paletas',[n for _,n in r[s][0]][:8],'cambian',np.nonzero((r[s][2][1]-r[s][2][0]).max(1)>3)[0].tolist(),'sprites',len(r[s][1]),'bancos',sorted({c for c,_ in r[s][1]}))
