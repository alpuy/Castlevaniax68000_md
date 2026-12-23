"""Que columnas de los mapas de fondo llega a leer cada fase (vuelos por todo el recorrido del original, por puertas y sin ellas).
Salida: cubre.pkl = {seccion: bool[768]} con una entrada por cada 256 bytes de $e50000-$e7ffff, ya ensanchada un margen a cada lado"""
import sys,os,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
import salas
from salas import *
SALE={k:'A' for k in(0,1,3,6,10,18,19)}   # portones que se cruzan sin fundido
MARGEN=10   # columnas de 32 puntos: algo mas de una pantalla
def go(q):
    n,modo=q; x=abre(n); C.c_int.in_dll(x.l,'track').value=2; tvR=x.arr('tvR',0x30000); bl=x.arr('blkT',0x800); BL={}
    x.pw(0xd06,n);x.pw(0xca6,0);x.pw(0xca4,6); k=0
    while x.w(0xca4)!=9 and k<2000: x.run(1); k+=1
    x.run(30); tvR[:]=0; bl[:]=0; cam=[]; cu={}; sal=[0]
    def ver(m,i):
        s=sal[0]
        for a in OBJ:   # al cruzar una puerta con decorado propio, lo leido es de la sala
            if m.w(a)==0xc and m.w(0xdc2) and m.w(a+0x1c) in P: t=P[m.w(a+0x1c)]; s=t if t else s
        if s!=sal[0] or i%50==0:
            cu[sal[0]]=cu.get(sal[0],0)|tvR.reshape(768,256).any(1); BL[sal[0]]=BL.get(sal[0],0)|bl.astype(bool)
            if s!=sal[0]: tvR[:]=0; bl[:]=0
            sal[0]=s
        return modo==2 and m.w(0x1974)!=0x77   # ha empezado el jefe
    if modo==2: x.pw(0x1974,0x77)
    salas.espera[0]=modo==1
    P={d:v for v,(f,d,_) in SALAS.items() if f==n}
    if n==21: P[0x1f]=21
    if n==23: P[0x24]=30
    viaja(x,n,2500 if modo==1 else 6500,ver)
    if modo==2:   # pelea con el jefe: de un lado a otro de su sala, para que rompa lo que tenga que romper
        rnd=np.random.RandomState(n)
        for i in range(2600):
            if x.w(0xca4)!=9 or x.w(0xd06)!=n: break
            x.pw(0xcf8,0); x.pw(0x191a,16)
            if i%50==0: px,py=rnd.randint(20,236),int(rnd.choice([60,100,150,190]))
            if i%50<20: x.pw(0xdaa,px); x.pw(0xdae,py); x.pw(0xdac,0); x.pw(0xdb0,0)
            x.run(1)
    elif x.w(0xd06)==n+1:   # la puerta de fin de fase: lo que se lee mientras se abre todavia es de esta
        for i in range(400):
            t=[x.w(a+0x1e) for a in OBJ if x.w(a)==0xc and x.w(a+0x1c)]
            if not t or t[0]>=(0x3d if SALE.get(n)!='A' else 0x150): break
            x.pw(0x191a,16); x.run(1)
    cu[sal[0]]=cu.get(sal[0],0)|tvR.reshape(768,256).any(1)
    BL[sal[0]]=BL.get(sal[0],0)|bl.astype(bool)
    return n,{(k or n):v for k,v in cu.items()},{(k or n):v for k,v in BL.items()}
if __name__=='__main__':
    os.dup2(os.open('/dev/null',os.O_WRONLY),2); D={}; T={}
    with Pool(4) as p:
        for n,c,b in p.imap_unordered(go,[(s,m) for m in(0,1,2) for s in range(24) if m<2 or s%3==2],1):
            for k,v in c.items(): D[k]=D.get(k,np.zeros(768,bool))|v
            for k,v in b.items(): T[k]=T.get(k,np.zeros(0x800,bool))|v
    for k in sorted(D):
        v=D[k].astype(bool); e=v.copy()
        for h in(0,1):   # los dos mapas ($e50000 y $e70000) no se mezclan
            a=slice(0,512) if h==0 else slice(512,768); i=np.nonzero(v[a])[0]
            for j in i: e[a][max(0,j-MARGEN):j+MARGEN+1]=True
        D[k]=e; r=np.nonzero(v)[0]; print(k,'columnas',v.sum(),'con margen',e.sum(),'de',r.min() if len(r) else '-','a',r.max() if len(r) else '-')
    for k in T: D['t%d'%k]=T[k]; print(k,'tiles sueltos',T[k].sum())
    pickle.dump(D,open(R+'cubre.pkl','wb'))
