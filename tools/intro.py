"""Introduccion (logo, pasillo, altar) y derrumbe del castillo del final: capturas del original -> tiles comprimidos -> intro.pkl
Necesita fin.pkl (fin.py)."""
import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from title import *
def lz(d):
    """LZSS: byte de banderas (bit alto primero; 1=literal), pareja = distancia-1 (12 bits) | largo-3 (4 bits)"""
    d=bytes(d); out=bytearray(); H={}; i=0; n=len(d)
    while i<n:
        f=len(out); out.append(0)
        for b in range(8):
            if i>=n: break
            best=0;bo=0
            for j in reversed(H.get(d[i:i+3],[])[-64:]):
                if i-j>4096: break
                l=3
                while l<18 and i+l<n and d[j+l]==d[i+l]: l+=1
                if l>best: best,bo=l,i-j
                if l==18: break
            if best>=3: v=(bo-1)<<4|(best-3); out+=bytes((v>>8,v&255)); s=best
            else: out[f]|=0x80>>b; out.append(d[i]); s=1
            for q in range(s): H.setdefault(d[i+q:i+q+3],[]).append(i+q)
            i+=s
    return bytes(out)
def titulo():
    x=X(0)
    for k in range(1500): x.run(1,0xff&~(0x20 if k>900 and (k%60)<8 and k<1200 else 0))
    a=x.img().copy(); x.run(5,0xfd); x.run(30); b=x.img().copy(); C.c_int.in_dll(x.l,'nospr').value=1; x.run(1); ns=x.img().copy(); r=[]
    for i in(a,b): j=ns.copy(); j[156:189]=i[156:189]; j[224:242]=i[224:242]; r.append(j[20:244])
    return r
def parche(d,im,filas,cols):
    """cambia im en las casillas dadas con las paletas de d; devuelve (tiles nuevos, lista de casillas)"""
    m=np.frombuffer(d[1],'>u2').astype(int); cr=np.frombuffer(d[2],'>u2').astype(int); P=np.array([[c>>1&7,c>>5&7,c>>9&7] for c in cr]).reshape(4,16,3); W=np.array([3,6,1.5])
    tl={d[0][i:i+32]:i//32 for i in range(0,len(d[0]),32)}; c=[]
    for y in filas:
        for x in cols:
            q=((im[y*8:y*8+8,x*8:x*8+8].astype(int).reshape(64,3))*7+127)//255; e=(((q[None,:,None]-P[:,None])**2)*W).sum(3); l=int(e.min(2).sum(1).argmin()); ix=e[l].argmin(1); b=((ix[0::2]<<4)|ix[1::2]).astype(np.uint8).tobytes(); c.append((y*32+x,tl.setdefault(b,len(tl))|l<<13))
    return b''.join(tl),c
def captura():
    x=X(0); T={}; Q=dict(logo=700,velas=1070,columnas=1540,grupo=2130,altar=2860,rayo=3290)
    for k in range(max(Q.values())+1):
        x.run(1)
        for n,f in Q.items():
            if f==k+1: T[n]=x.img().copy()
    return T
if __name__=='__main__':
    T=captura(); D={}; v=[]
    for n,im in T.items():
        if n in('velas','columnas','grupo'):   # los pardos muy oscuros se iban a rojo al pasar a 3 bits: mejor grises
            im=im.copy(); z=(im.max(-1)<60)&(im[...,2]<im[...,0]+12); im[z]=im[z].mean(-1,keepdims=True).astype(np.uint8)
        d,o=quant(im[16:240])
        D[n]=d; v.append(np.hstack([im[16:240],o]))
    F=pickle.load(open(R+'fin.pkl','rb')); fr=[(k,i) for k,s,i in F if 560<=k<=1235]
    def tono(i):   # agua y castillo: tonos que caen entre dos niveles de la consola y se iban a morado y rosa
        i=i.copy(); r,g,b=[i[...,q].astype(int) for q in range(3)]
        z=(b>r+20)&(b>=g+12); i[z]=np.stack([r[z]*.72,g[z]*.95,b[z]],1).astype(np.uint8)
        z=(r>=g)&(g>=b)&(r-b<60)&(r>50); z[:54]=False; z&=(r<165); m_=(r+g+b)/3; i[z]=np.stack([m_[z],m_[z],m_[z]*.92],1).astype(np.uint8); return i
    fr=[(k,tono(i)) for k,i in fr]; base=fr[0][1][8:232]; d,o=quant(base); m=np.frombuffer(d[1],'>u2').astype(int); cr=np.frombuffer(d[2],'>u2').astype(int); P=np.array([[c>>1&7,c>>5&7,c>>9&7] for c in cr]).reshape(4,16,3)
    tl={d[0][i:i+32]:i//32 for i in range(0,len(d[0]),32)}; W=np.array([3,6,1.5]); pasos=[]; prev=base.astype(int); cur=m.copy(); res=[o]
    for k,im in fr[1:]:
        if k-(pasos[-1][0] if pasos else 560)<45: continue
        g=im[8:232].astype(int); c=[]
        A=g.reshape(28,8,32,8,3).transpose(0,2,1,3,4).reshape(896,64,3); B=prev.reshape(28,8,32,8,3).transpose(0,2,1,3,4).reshape(896,64,3)
        for t in np.nonzero(np.abs(A-B).max((1,2))>40)[0]:
            if t%32<18: continue   # solo el lado del castillo: las nubes y las ondas del lago se quedan quietas
            q=(A[t]*7+127)//255; e=(((q[None,:,None]-P[:,None])**2)*W).sum(3); l=int(e.min(2).sum(1).argmin()); ix=e[l].argmin(1); b=((ix[0::2]<<4)|ix[1::2]).astype(np.uint8).tobytes(); w=tl.setdefault(b,len(tl))|l<<13
            if w!=cur[t]: cur[t]=w; c.append((int(t),w)); prev.reshape(28,8,32,8,3).transpose(0,2,1,3,4)
        Z=prev.reshape(28,8,32,8,3).transpose(0,2,1,3,4).copy().reshape(896,64,3); 
        for t,_ in c: Z[t]=A[t]
        prev=Z.reshape(28,32,8,8,3).transpose(0,2,1,3,4).reshape(224,256,3); pasos.append((k,c))
    D['castillo']=(b''.join(tl),d[1],d[2]); print('castillo tiles',len(tl),'pasos',[(k,len(c)) for k,c in pasos])
    out={n:(len(d[0]),lz(d[0]),lz(d[1]),d[2]) for n,d in D.items()}
    ta,tb=titulo(); dt,ot=quant(ta); F_,C_=range(17,21),range(9,23); t1,sel1=parche((dt[0],dt[1],dt[2]),tb,F_,C_); t0,sel0=parche((t1,dt[1],dt[2]),ta,F_,C_)
    end=pickle.load(open(R+'end.pkl','rb')); print('titulo',len(dt[0])//32,len(t0)//32); Image.fromarray(np.hstack([ta,ot,tb])).save(R+'png/title.png')
    for n,d in(('title',(t0,dt[1],dt[2])),('end',end)):
        out[n]=(len(d[0]),lz(d[0]),lz(d[1]),d[2])
    print({n:(q[0],len(q[1]),len(q[2])) for n,q in out.items()},'KB',sum(len(q[1])+len(q[2]) for q in out.values())/1024)
    pickle.dump((out,pasos,sel0,sel1),open(R+'intro.pkl','wb')); Image.fromarray(np.vstack(v+[np.hstack([base,o])])[::1]).save(R+'png/intro.png')
