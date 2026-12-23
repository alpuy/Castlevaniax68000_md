import sys,pickle,struct,numpy as np,collections;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from multiprocessing import Pool
from lze import unlze
R=(__import__('os').environ['DRA_ROOT']+'/')
D=open(R+'files1/DRA.X','rb').read(); IMG=D[64:64+0x4664a]
import os
def fdata(n):
    for d in('files/','files1/'):
        p=R+d+n+('.FON' if n=='CI_0' else '.X' if n=='DRA' else '.DRA' if n=='SAVEDATA' else '.DAT')
        if os.path.exists(p): return open(p,'rb').read()
_c={}
ALIAS={('BLK3_S',0xc000):('BLK3_V',0x1f28),('BLK3_S',0xd7c6):('BLK3_V',0x36ee)}
def asset(k):
    k=ALIAS.get(k,k)
    if k not in _c:
        src=IMG if k[0]=='T' else fdata(k[0]); _c[k]=unlze(src,k[1])[0]
    return _c[k]
def expand(met,mp,n):
    o=[]
    M=np.frombuffer(met[:len(met)//2*2],'>u2'); m=np.frombuffer(mp[:n*2],'>u2')
    out=np.zeros(n*16,np.uint16)
    for i,w in enumerate(m):
        w=int(w); b=(w&0x3fff)*16
        c=M[b:b+16].copy() if b+16<=len(M) else np.zeros(16,np.uint16)
        c=c.reshape(4,4)
        if w&0x8000: c=c[::-1]^0x8000
        if w&0x4000: c=c[:,::-1]^0x4000
        out[i*16:i*16+16]=c.ravel()
    return out
def maps(rec):
    """devuelve lista de (keymet,offmet,keymap,offmap,nblk,dst,expandido)"""
    live={}; res=[]; j=0; out={}
    lz=rec['lz']
    for a5,a4,dst,d7,n in rec['mp']:
        while j<n: 
            k,d=lz[j]; j+=1
            if d<0x100000:
                for q in [q for q in live if d<q<d+len(asset(k))]: del live[q]
                live[d]=k
        def rs(a):
            b=max(x for x in live if x<=a); return live[b],a-b
        k5,o5=rs(a5);k4,o4=rs(a4); nb=(d7&0x3ff)*64
        key=(k5,o5,k4,o4,nb)
        if key not in out: out[key]=expand(asset(k5)[o5:],asset(k4)[o4:],nb)
        res.append((key,dst))
    return res,out
def rgbmd(w):
    return TRGB[np.asarray(w).astype(int)>>2]
TABS=((1,1),(1.25,1),(1,2.),(1.1,1.6))   # (ganancia de croma, peso del croma): cada fase usa la que mas se le parece (TABSEC)
def tabla(g=1,wc=1):
    """los 16384 colores (5-5-4 bits) -> los 512 de la Mega Drive. No se redondea cada componente por separado: los grises calidos acababan verdes"""
    M=np.stack([a.ravel() for a in np.meshgrid(*[np.arange(8)]*3,indexing='ij')],1); T=np.array([[.30,.59,.11],[.5,0,-.5],[-.5,1,-.5]]).T
    w=np.arange(16384)*4; C=np.stack([w>>6&31,w>>11&31,w>>1&30],1)/31.@T; m=M/7.@T; C[:,1:]*=g*wc; m[:,1:]*=wc; return M[np.concatenate([((C[i:i+2048,None]-m[None])**2).sum(-1).argmin(1) for i in range(0,16384,2048)])]
TRGBS=[tabla(*t) for t in TABS]; TRGB=TRGBS[0]
TABSEC=[2 if s in(6,21,23,28,29,30) else 0 for s in range(31)] if 'LUTK' not in os.environ else [int(os.environ['LUTK'])]*31
# las distancias entre colores se miden en (luz, rojo-azul, verde-magenta): un tinte verde en un gris se nota mas que un poco de luz
TCO=3.4*np.array([[.30,.59,.11],[.4,0,-.4],[-.45,.9,-.45]]).T
W0=W=np.ones(3)
def reduce_cols(cols,wts,k):
    """cols: lista de indices X68k(0-511) con peso; PAL global md 3bpc. medoides."""
    u={}
    for c,w in zip(cols,wts):
        t=tuple(PAL[c]); 
        if t in u: u[t][1]+=w; 
        else: u[t]=[c,w]
    pts=np.array(list(u.keys()),float).reshape(-1,len(W)); reps=[v[0] for v in u.values()]; ww=np.array([v[1] for v in u.values()],float)
    n=len(pts)
    if n<=k: return reps,0.0
    d=((pts[:,None]-pts[None])**2*W).sum(-1); P=np.sqrt(ww)
    sel=[int(np.argmax(ww))]; best=d[:,sel[0]].copy()
    while len(sel)<k:
        i=int(np.argmax(best*P)); sel.append(i); best=np.minimum(best,d[:,i])
    for _ in range(12):
        a=np.argmin(d[:,sel],1); ns=[]
        for j in range(k):
            m=np.nonzero(a==j)[0]
            if len(m)==0: ns.append(sel[j]);continue
            ns.append(int(m[np.argmin((d[np.ix_(m,m)]*ww[m][:,None]).sum(0))]))
        if ns==sel: break
        sel=ns
    return [reps[i] for i in sel],float((d[:,sel].min(1)*ww).sum())
def texto(rec):
    tv=rec['shots'][0]; return sum(np.unpackbits(tv[k*0x20000:k*0x20000+0x8000].reshape(256,128),axis=1).astype(int)<<k for k in range(4))
def mezcla(rec,sec,PZ):
    """fases 4 y 5: capas BG0 (columnas doradas), BG1 (gris) y texto (morada), con el desfase que tienen al empezar la fase, en un
    solo plano de 32x32 tiles que se repite. Indices de color, -1 = transparente"""
    s=rec['shots'][1]; tx=texto(rec); w=lambda o:int(s[o])<<8|int(s[o+1]); x0,y0,x1,y1=w(0x800),w(0x802),w(0x804),w(0x806); X2=x1//2
    X,Y=np.meshgrid(np.arange(256),np.arange(256))
    def bg(tab,xs,ys):
        t=np.frombuffer(s[tab:tab+0x2000].tobytes(),'>u2').reshape(64,64).astype(int); XX=(X+xs)&511; YY=(Y+ys)&511; c=t[YY>>3,XX>>3]; px=np.where(c&0x4000,7-(XX&7),XX&7); py=np.where(c&0x8000,7-(YY&7),YY&7)
        b=s[0x8000+(c&255)*32+py*4+px//2].astype(int); v=np.where(px&1,b&15,b>>4); i=256+(c>>8&15)*16+v; return np.where((v==0)|PZ[i],-1,i)
    a=bg(0xe000,x0,y0); b=bg(0xc000,x1,y1); t=tx[Y,(X+X2)&127]; t=np.where((t==0)|PZ[256+t],-1,256+t)
    o=np.where(a>=0,a,np.where(b>=0,b,t)); o[:32]=-1; o=np.roll(o,x1&255,1)
    return o.reshape(32,8,32,8).transpose(0,2,1,3).reshape(1024,64)
def luna(rec,PZ):
    tx=texto(rec)[32:255,256:512]; ys,xs=np.nonzero(tx); y0,x0=int(ys.min()),int(xs.min()); print('luna',x0,y0+32,xs.max(),ys.max()+32); b=np.zeros((80,64),int); q=tx[y0:y0+80,x0:x0+64]; b[:q.shape[0]]=q
    global LUNA; LUNA=(x0,y0+32); b=np.where((b==0)|PZ[512+b],-1,512+b); return b.reshape(10,8,8,8).transpose(0,2,1,3).reshape(80,64)
def vq(C,wt,k):
    W=W0
    """C: tiles n x 64 x 3 (colores MD); devuelve representantes y asignacion"""
    n=len(C); F=(C*np.sqrt(W)).reshape(n,-1).astype(np.float32); L=C.reshape(n,8,8,3)
    G=L.reshape(n,4,2,4,2,3).mean((2,4)); F=np.hstack([F,((G*np.sqrt(W)).reshape(n,-1)*2).astype(np.float32)]); q=(F*F).sum(1); D=np.maximum(0,q[:,None]+q[None]-2*F@F.T)
    sel=[int(np.argmax(wt))]; best=D[sel[0]].copy()
    while len(sel)<min(k,n): i=int(np.argmax(best*np.sqrt(wt))); sel.append(i); best=np.minimum(best,D[i])
    for _ in range(8):
        a=np.argmin(D[:,sel],1); ns=[]
        for j in range(len(sel)): m=np.nonzero(a==j)[0]; ns.append(int(m[np.argmin((D[np.ix_(m,m)]*wt[m][:,None]).sum(0))]) if len(m) else sel[j])
        if ns==sel: break
        sel=ns
    return sel,np.argmin(D[:,sel],1)
def cubrir(m):
    """mascara de tiles 8x8 -> rectangulos de sprite (hasta 4x4), voraz"""
    m=m.copy(); H,Wd=m.shape; out=[]
    while m.any():
        best=None
        for y in range(H):
            for x in range(Wd):
                for h in(4,3,2,1):
                    for w in(4,3,2,1):
                        if y+h>H or x+w>Wd: continue
                        c=m[y:y+h,x:x+w].sum()
                        if c:
                            v=(c-(w*h-c)-1.5,c)
                            if best is None or v>best[0]: best=(v,x,y,w,h)
        _,x,y,w,h=best; m[y:y+h,x:x+w]=False; out.append((x,y,w,h))
    return out
def trozos(a,paso=2):
    """imagen de indices (0 = nada) -> (dx,dy,lista de (x,y,w,h), imagen alineada a 8)"""
    H,Wd=a.shape; best=None
    for oy in range(0,8,paso):
        for ox in range(0,8,paso):
            h=(H+oy+7)//8*8; w=(Wd+ox+7)//8*8; b=np.zeros((h,w),int); b[oy:oy+H,ox:ox+Wd]=a; t=(b.reshape(h//8,8,w//8,8)!=0).any((1,3))
            if best is None or t.sum()<best[0]: best=(t.sum(),ox,oy,b,t)
    _,ox,oy,b,t=best; return -ox,-oy,cubrir(t),b
def iguales(L):
    """mismo reparto en sprites para todas las imagenes: se actualizan sobre los mismos tiles"""
    dx,dy,q,_=trozos((np.stack(L)!=0).any(0).astype(int)); H,Wd=L[0].shape; o=[]
    for a in L: b=np.zeros(((H-dy+7)//8*8,(Wd-dx+7)//8*8),int); b[-dy:H-dy,-dx:Wd-dx]=a; o.append((dx,dy,q,b))
    return o
def rueda(L,r0,cy,cx,n):
    """giros sucesivos de un engranaje -> n fases de un diente; solo se mueve la corona (radio > r0), para que el ciclo cierre"""
    yy,xx=np.mgrid[:L[0].shape[0],:L[0].shape[1]]; r=np.hypot(yy-cy,xx-cx); c=r>r0; k=min(range(3,len(L)),key=lambda i:((L[i]!=0)[c]!=(L[0]!=0)[c]).mean()); o=[]
    for f in range(n): q=L[(f*k+n//2)//n].copy(); q[~c]=L[0][~c]; o.append(q)
    print('rueda: diente cada',k,'pasos'); return o
def objetos(sec):
    """posturas de los objetos girados por software: [(nombre,[imagenes])]"""
    e=EX
    if sec==0: return [('arbol',[a for a,_,_ in e['arbol']],[(x,y) for _,x,y in e['arbol']])]
    if sec==3: return [('acido',[e['acido'][0][0],e['acido'][1][0]],[(0,0)]*2)]
    if sec==19: return [('gui',[a for a,_,_ in e['gui']],[(0,0)]*8)]
    if sec==15:
        P=[a.copy() for a,_,_ in e['pue']]
        for a in P[:5]: a[78:]=0
        for a in P: a[:8]=0
        P[5][:64]=0; return [('pue',P[:6],[(0,0)]*6)]   # 5 giros del tablero y el pilar (derecho)
    if sec==13:
        yy,xx=np.mgrid[:64,:64]; m=np.hypot(yy-31.5,xx-31.5)<31.5; G=[a[...,0] for a in e['eng'][0]]; H=[np.where(m,a[...,1],0) for a in e['eng'][1]]
        return [('engg',rueda(G,48,64,64,3),[(0,0)]*3),('engp',rueda(H,22,31.5,31.5,3),[(0,0)]*3)]
    return []
# colores que el original hace rotar (cascadas de la fase 5): cada grupo de 5 tonos tiene su sitio fijo en una linea, y el motor los mueve
RAMPA={4:{**{i:(i-2)//2 for i in range(2,12)},**{i:(i-16)//2 for i in range(16,26)}}}
FIJOS={4:[17,19,21,23,25]}
def go(rec):
    global PAL,W,TRGB
    TRGB=TRGBS[TABSEC[rec['sec']]]
    np.random.seed(1); sec=rec['sec']; pals=np.stack(rec['pals']); p=np.frombuffer(np.median(pals.reshape(len(pals),-1,2)@np.array([256,1]),0).astype('>u2').tobytes(),'>u2')
    if sec in(24,26): p=np.frombuffer(pals[int(np.argmax([rgbmd(np.frombuffer(q.tobytes(),'>u2')).sum() for q in pals]))].tobytes(),'>u2')
    if sec==6:   # chorros de la fuente: 64 colores que solo se cargan (y giran) al llegar a ella; aqui, su valor medio
        p=p.copy(); p[192:224]=18<<11|20<<6|27<<1; p[224:256]=14<<11|14<<6|28<<1
    ex=np.zeros(16,int) if rec.get('lnt') is None else rec['lnt'][128,2:18].astype(int)
    PAL=rgbmd(np.concatenate([p,ex])); PZ=np.concatenate([p,ex])==0   # color 0000 = transparente en texto, sprites y BG
    # paletas de sprites que el juego carga a mitad de fase (jefes y demas): cada color pasa a ser su valor en todas ellas
    VP,VS,CAM=rec.get('vu') or VU.get(sec,([],{},None)); nv=sum(n for _,n in VP); vs=[np.concatenate([p[:256],q]) for q,n in VP if n>=(.01 if sec==28 else .05)*nv and (np.concatenate([p[:256],q])!=p).any()]; sh=[n/nv for q,n in VP if n>=(.01 if sec==28 else .05)*nv and (np.concatenate([p[:256],q])!=p).any()]
    if vs: PZ[256:512]&=np.stack([v[256:512]==0 for v in vs]).all(0); print('fase',sec+1,'otras paletas',[(round(h,2),sorted({int(i)//16-16 for i in np.nonzero(v!=p)[0]})) for h,v in zip(sh,vs)])
    wv=np.array([max(.15,1-sum(sh))]+[max(.15,h) for h in sh],float); wv/=wv.sum(); W=np.concatenate([W0*w_ for w_ in wv]); PAL2=[rgbmd(np.concatenate([v,ex])) for v in vs]
    # colores del fondo que el juego reescribe a mitad de fase (el 91 de la fase 9): sus extremos cuentan como dos paletas mas, para no usarlos de sustitutos de otros
    if CAM is not None and sec not in(3,4) and (CAM[1]-CAM[0]).max()>3:
        for m_ in CAM: PAL2.append(rgbmd(np.concatenate([(m_@np.array([64,2048,2])).astype(int),p[256:512],ex])))
        W=np.concatenate([W,W0*.15,W0*.15])
    comp=None
    if sec in(3,4): comp=mezcla(rec,sec,PZ)
    if sec==4: comp=np.vstack([comp,mezcla(dict(shots=EX['muro']),sec,PZ)])   # y la pared azul del ultimo tramo
    if sec==13:
        for c,pat in EX['bg13']: rec['bgc'][(c,pat)]+=300
    if sec==15: comp=luna(rec,PZ)
    if sec==29: comp=rec['llamas'][:3].astype(int).reshape(3,12,8,16,8).transpose(0,1,3,2,4).reshape(-1,64); comp=np.where(comp==0,-1,comp)
    if sec==0:   # la capa de texto usa la paleta 0: cuenta como caracteres BG
        tvr=rec['shots'][0]; P=[np.unpackbits(tvr[k*0x20000+0x1000:k*0x20000+0x8000].reshape(224,128)[:,:64],axis=1) for k in range(4)]; im=sum(P[k].astype(np.uint8)<<k for k in range(4))
        for y in range(0,224,8):
            for x_ in range(0,512,8): t=im[y:y+8,x_:x_+8]; rec['bgc'][(0,((t[:,0::2]<<4)|t[:,1::2]).tobytes())]+=1
    TR=np.zeros(528,bool)
    if sec in(3,4,5):   # agua: los indices impares de la pagina 0 son translucidos (color = el par anterior a medias con lo de detras)
        TR[1:256:2]=True; im=rec['img'].reshape(-1,3)/255.*7; bg=im.mean(0) if sec!=5 else np.array([1.2,1.2,1.8]); q=PAL.copy(); PAL=PAL.astype(float); PAL[1:256:2]=np.rint((q[0:256:2]+bg)/2); print('agua fase',sec+1,'fondo medio',bg)
    PAL=np.concatenate([PAL@TCO]+[np.concatenate([PAL[:256] if k_<len(vs) else v[:256],v[256:512],PAL[512:]])@TCO for k_,v in enumerate(PAL2)],1)
    # ---- sprites
    use=collections.defaultdict(lambda:np.zeros(16))
    for (c,pat),n in rec['spr'].items():
        a=np.frombuffer(pat,np.uint8); h=np.bincount(np.concatenate([a>>4,a&15]),minlength=16); h[0]=0; h[PZ[256+c*16:272+c*16]]=0; use[c]+=h*min(n,60)
    for (c,pat),n in VS.items():
        a=np.frombuffer(pat,np.uint8); h=np.bincount(np.concatenate([a>>4,a&15]),minlength=16); h[0]=0; h[PZ[256+c*16:272+c*16]]=0; use[c]+=h*min(n,30)
    if sec==28: use[7]*=2.5   # la esfera azul de la Muerte: sin esto sus tonos oscuros se van al negro
    font=np.zeros(16); f=np.frombuffer(FONT,np.uint8); font=np.bincount(f.ravel(),minlength=16)*20.; font[0]=0
    if sec==30: font*=6.
    if sec==28: # que el marcador no pierda el rojo y el naranja
        font*=6.; print('usos',{c:int(v.sum()) for c,v in use.items()},'fuente',font.astype(int).tolist(),[PAL2[0][256+i].tolist() if PAL2 else 0 for i in range(16)])
    use[0]=use[0]+font
    cs=sorted(use); tot=sum(use[c].sum() for c in cs)
    def cost(g):
        cols=[];w=[]
        for c in g:
            for i in range(1,16):
                if use[c][i]>0: cols.append(256+c*16+i);w.append(use[c][i]/tot+1e-4)
        if not cols: return [],0
        return reduce_cols(cols,w,14 if 0 in g else 15)
    # linea 1 = paleta 1 (protagonista) tal cual: sus tiles van por DMA directa desde ROM. El resto, en la linea que menos error de
    H=[256+16+i for i in range(1,16)]; hq=PAL[H].astype(float)
    def cost1(c): return float(sum(use[c][i]*(((PAL[256+c*16+i]-hq)**2*W).sum(-1)).min() for i in range(1,16))/tot)
    g=[[0]+[c for c in cs if c>1],[1]]; best=cost(g[0])[1]
    for it in range(4):
        ch=False
        for c in cs:
            if c<=1: continue
            a=0 if c in g[0] else 1; h=[list(g[0]),list(g[1])]; h[a].remove(c);h[1-a].append(c); v=cost(h[0])[1]+sum(cost1(x) for x in h[1] if x!=1)
            if v<best-1e-9: best=v;g=h;ch=True
        if not ch: break
    L=[[-1]+cost(g[0])[0],H]  # -1 = negro fijo
    # ---- fondos
    mres,mout=maps(rec); used=collections.Counter()
    for k,o in mout.items():
        idx=(o&0x3ff)|((o&0x400)<<0); u,n=np.unique(idx,return_counts=True)
        for a,b in zip(u,n): used[int(a)]+=int(b)
    todos=sorted(used)
    if sec in CUB:   # solo los tiles que la fase puede llegar a leer (cubre.py); mas los de zonas del mapa que no lee ninguna: trozos que el juego copia de sitio
        used=collections.Counter()
        for k,d in mres:
            o=mout[k].astype(int); c=(d-0xe50000>>8)+((np.arange(len(o))*2+(d&255))>>8); z=np.zeros(768,bool)
            for v in CUB.values():
                if len(v)==768: z|=v
            z=CUB[sec]|(~z if sec<24 else False); o=o[z[np.minimum(c,767)]]
            for a,b in zip(*np.unique(o&0x7ff,return_counts=True)): used[int(a)]+=int(b)
        used[0]+=0
        for i in np.nonzero(CUB.get('t%d'%sec,np.zeros(1)))[0]: used[int(i)]+=8   # trozos sueltos (muros que se rompen, animaciones)
        todos=sorted(set(todos)|set(used))
    if sec==29: used=collections.Counter({0:200}); todos=[]   # en el salon en llamas solo se ven el fondo BG y las llamas
    # tileset: ultimo destino en e1..e3
    tv=rec['shots'][0][0x10000:0x50000]
    ids=sorted(used); T=np.stack([tv[((i&0x3ff)+((i&0x400)<<1))*64:][:64] for i in ids])
    cw=np.array([min(used[i],200) for i in ids],float)
    if sec==28: cw=np.array([min(used[i],4000) for i in ids],float)**.8   # galeria: mandan las superficies grandes (cuadro, hierba, suelo)
    if sec==6:   # la fuente solo sale una vez, pero es lo que mas se mira: chorros y pila cuentan mas
        PI=np.array([[int(v)>>6&31,int(v)>>11&31,int(v)>>1&31] for v in p[:512]]); pil=(PI[:,0]-PI[:,2]>=2)&(PI[:,0]-PI[:,2]<=7)&(PI[:,0]>=9)&(PI[:,0]>=PI[:,1])&(PI[:,1]>=PI[:,2])
        ch=np.array([(t>=192).sum() for t in T]); pi=np.array([pil[t].mean() for t in T]); print('fuente: chorros',(ch>0).sum(),'pila',(pi>.6).sum()); cw*=1+30*(ch>3)+10*(pi>.6)
    if sec==5: # la charca (tiles lisos translucidos) la hace el motor tintando la paleta: aqui queda transparente
        for n in range(len(ids)):
            if T[n].any() and np.isin(T[n],(23,31)).all() and (T[n]==31).sum()>=16: T[n]=0
    nz=[i for i in range(len(ids)) if T[i].any()]
    pf=PAL.astype(float)
    cnt=np.zeros((len(ids),528)); 
    for i in range(len(ids)): cnt[i]=np.bincount(T[i],minlength=528)
    cnt[:,0]=0
    # caracteres BG (PCG) como tiles adicionales en el reparto de paletas
    BG=[k for k in rec['bgc'] if any(k[1])]; nb=len(BG); nt=len(ids)
    if nb:
        cb=np.zeros((nb,528))
        for j,(c,pat) in enumerate(BG):
            a=np.frombuffer(pat,np.uint8); h=np.bincount(np.concatenate([a>>4,a&15]),minlength=16); h[0]=0; h[PZ[256+c*16:272+c*16]]=0; cb[j,256+c*16:272+c*16]=h
        f=cw.sum()*(6. if sec==5 else 1.); wb=np.array([min(rec['bgc'][k],3000) for k in BG],float); wb*=f/wb.sum()
        cnt=np.vstack([cnt,cb]); cw=np.concatenate([cw,wb]); nz+=list(range(nt,nt+nb))
    ncmp=len(cnt); FJ=FIJOS.get(sec,[]); RP=RAMPA.get(sec,{})
    if comp is not None:
        cc=np.stack([np.bincount(t[t>=0],minlength=528) for t in comp]).astype(float); m=cc.any(1); wc=np.where(m,1.,0.)*np.where(np.arange(len(m))<1024,1.,.6)*cw.sum()*(float(os.environ.get('CW','.4')) if sec!=15 else .15)/m.sum()
        if sec!=15: cw=np.concatenate([cw,wc]); cnt=np.vstack([cnt,cc]); nz=[i for i in nz if i<nt]+[ncmp+int(i) for i in np.nonzero(m)[0]]; cw[nt:ncmp]*=0.02 if sec!=29 else 1.
        else: cc[:]=cc.sum(0); cnt=np.vstack([cnt,cc]); cw=np.concatenate([cw,wc]); nz+=list(range(ncmp,ncmp+len(cc)))   # toda la luna en una linea
    nx0=len(cnt); OB=[(n,iguales(im) if n[:3]=='eng' else [trozos(a) for a in im],pos) for n,im,pos in objetos(sec)]
    if OB:   # sus colores tambien cuentan al repartir las paletas
        xc=np.stack([np.bincount(b[y*8:y*8+h*8,x*8:x*8+w*8].ravel(),minlength=528) for _,P,_ in OB for _,_,q,b in P for x,y,w,h in q]).astype(float); xc[:,0]=0; xc[:,np.nonzero(PZ)[0]]=0
        cnt=np.vstack([cnt,xc]); cw=np.concatenate([cw,np.full(len(xc),{0:.05,3:.3,13:.1,15:.05,19:.12}[sec]*(cw*cnt[:nx0].sum(1)).sum()/xc.sum())]); nz+=list(range(nx0,len(cnt)))
    fea=(cnt@(pf[:528]*np.sqrt(W)))/np.maximum(1,cnt.sum(1))[:,None]
    def repdist(reps,peor=False):
        q=np.array([pf[r]*0 if r<0 else pf[r] for r in reps]); d=(pf[:528,None]-q[None])**2
        d=(d.reshape(528,len(reps),-1,3)*W0).sum(-1).max(-1) if peor else (d*W).sum(-1)   # peor: que aguante todas las paletas de la fase (fondos)
        if RP:   # los tonos que rotan solo valen en su sitio de la linea que los tiene
            for i,k in RP.items(): d[i]=1e4; 
            if FJ[0] in reps:
                for i,k in RP.items(): d[i]=1e4; d[i,reps.index(FJ[k])]=0
                for r in FJ: d[[i for i in range(528) if i not in RP],reps.index(r)]+=300   # y nadie mas los usa
        return d
    NZ=np.array(nz); bestall=None
    for seed in range(4):
        rng=np.random.RandomState(seed); ctr=fea[NZ[rng.choice(len(NZ),2,replace=False)]]
        for _ in range(8):
            lab=np.argmin(((fea[:,None]-ctr[None])**2).sum(-1),1)
            for j in(0,1):
                m=NZ[lab[NZ]==j]
                if len(m): ctr[j]=np.average(fea[m],axis=0,weights=cw[m])
        for it in range(10):
            B=[]
            for j in(0,1):
                w=(cnt*cw[:,None])[lab==j].sum(0); c=[int(x) for x in np.nonzero(w)[0] if int(x) not in RP]; F=FJ if j==0 else []
                B.append((reduce_cols(c,w[c]/w.sum(),15-len(F))[0] if c else [0])+F)
            dm=[repdist(b).min(1) for b in B]; e=np.stack([cnt@d for d in dm],1); nl=np.argmin(e,1)
            if (nl==lab).all(): break
            lab=nl
        err=(e.min(1)*cw).sum()
        if bestall is None or err<bestall[0]: bestall=(err,B,)
    # los colores 512+ no estan en la paleta que ve el motor: se cambian por el mas parecido de los que si
    us=np.nonzero(cnt[:,:512].any(0)&~TR[:512])[0]
    AG=[]
    for b in bestall[1]:
        for i,r in enumerate(b):
            if 0<=r<512 and TR[r]: AG.append((int(r)-1,b,i))   # el motor mezcla el color par con el fondo en cada cuadro
            if r>=512: j=int(us[np.argmin(((pf[us]-pf[r])**2*W).sum(1))]); print('fase',sec+1,'color',r,PAL[r],'->',j,PAL[j]); b[i]=j
    AG=[(r,32+16*[id(x) for x in bestall[1]].index(id(b))+1+i) for r,b,i in AG]; print('fase',sec+1,'agua',AG) if AG else 0
    B=bestall[1]; LN=[L[0],L[1],B[0],B[1]]
    if sec==5 and nb:   # la pared (caracteres BG) no puede ir en la linea 3, que en la pelea es del dragon: si es la que mejor le va, se cambia por la 2
        z=[repdist(l,True).min(1) for l in LN]; u=(cnt[nt:ncmp]*cw[nt:ncmp,None]).sum(0); c_=[float((d*u).sum()) for d in z]; print('pared fase 6 por linea',c_)
        if c_[3]<c_[2]: LN[2],LN[3]=LN[3],LN[2]
    ds=[repdist(l,True) for l in LN]; e=np.stack([cnt@d.min(1) for d in ds],1); lab=np.argmin(e,1)
    near=[d.argmin(1)+1 for d in ds]
    tab=np.zeros(2048,np.uint16); tiles=[bytes(32)]; dd={bytes(32):0}
    for n,i in enumerate(ids):
        t=T[n]; 
        if not t.any(): continue
        q=near[lab[n]][t].astype(np.uint8); q[t==0]=0; b=bytes((q[0::2]<<4)|q[1::2])
        if b not in dd: dd[b]=len(tiles);tiles.append(b)
        tab[i]=dd[b]|int(lab[n])<<11
    # LUT de caracteres BG
    lutb=np.zeros((16,256),np.uint8); linb=np.zeros(16,np.uint8)
    for c in range(16):
        if nb:
            u=cnt[nt:ncmp]*cw[nt:ncmp,None]; u=u[:,256+c*16:272+c*16].sum(0)
            if not u.any(): u=np.ones(16); u[0]=0
            l=int(np.argmin([(d.min(1)[256+c*16:272+c*16]*u).sum()+(1e12 if sec==5 and n_==3 else 0) for n_,d in enumerate(ds)])); m=near[l][256+c*16:272+c*16].copy(); m[0]=0; m[PZ[256+c*16:272+c*16]]=0; linb[c]=l
            for v in range(256): lutb[c,v]=m[v>>4]<<4|m[v&15]
    # LUT sprites. Si el juego cambia una paleta a mitad de fase, cada version tiene su tabla; se reconocen por los colores 2 y 3
    lut=np.zeros((16,256),np.uint8); lin=np.zeros(16,np.uint8); alt=[]; vt=[np.concatenate([p,ex])]+list(vs)
    def lutde(c,l,ks):
        q=np.array([pf[r]*0 if r<0 else pf[r] for r in L[l]]); dm=np.concatenate([np.arange(3*k,3*k+3) for k in ks]); m=np.zeros(16,int)
        for i in range(1,16):
            if any(vt[k][256+c*16+i] for k in ks): m[i]=int((((pf[256+c*16+i]-q)**2*W)[:,dm]).sum(-1).argmin())+1
        return np.array([m[v>>4]<<4|m[v&15] for v in range(256)],np.uint8)
    for c in range(16):
        l=0 if c in g[0] else 1; q=np.array([pf[r]*0 if r<0 else pf[r] for r in L[l]]); m=np.zeros(16,int)
        for i in range(1,16): 
            dd_=((pf[256+c*16+i]-q)**2*W).sum(-1); m[i]=int(dd_.argmin())+1
        if not PZ[256+c*16:272+c*16].all(): m[PZ[256+c*16:272+c*16]]=0
        if c==1: l=1; m=np.arange(16)
        if c==10:
            co=(((rgbmd(ORBE)@TCO)[:,None]-q[None,:,:3])**2*W0).sum(-1).argmin(1)+1; co[0]=0; lorb=np.array([co[v>>4]<<4|co[v&15] for v in range(256)],np.uint8)
        for v in range(256): lut[c,v]=m[v>>4]<<4|m[v&15]
        gr={}
        for k,v in enumerate(vt):
            if v[256+c*16:272+c*16].any(): gr.setdefault((int(v[258+c*16])<<16)|int(v[259+c*16]),[]).append(k)
        if c!=1 and len(gr)>1:
            k0=(int(vt[0][258+c*16])<<16)|int(vt[0][259+c*16]); print('fase',sec+1,'paleta',c,'versiones',{hex(k):x for k,x in gr.items()})
            for k,x in gr.items():
                if k==k0: lut[c]=lutde(c,l,x)
                else: alt.append((c,k,lutde(c,l,x)))
        lin[c]=l
    refj=None
    if sec==5:   # pelea con el jefe: linea 3 = paleta 11 (cabeza) + los pares de la 0 (cuerpo); la pared pasa a usar sus propios colores
        lin[11]=3; lut[11]=np.arange(256); refj=np.array([-1]*64); 
        for l in range(3):
            for i,r in enumerate(LN[l]): refj[l*16+1+i]=r
        uc=(cnt[nt:ncmp]*cw[nt:ncmp,None]).sum(0); v={}
        for c in range(16):
            for i in range(1,16):
                if linb[c]==2 and lutb[c,i] and uc[256+c*16+i]: v.setdefault(int(lutb[c,i]),{}).update({256+c*16+i:uc[256+c*16+i]})
        for k,x in v.items(): refj[32+k]=max(x,key=x.get)
        for i in range(1,16): refj[48+i]=i if i in(2,4,6,8,10,12) else 256+11*16+i
    txt=None
    if sec==0:   # capa de texto de la fase 1 (muralla y cielo) -> tiles de 4bpp
        tvr=rec['shots'][0]; P=[np.unpackbits(tvr[k*0x20000:k*0x20000+0x8000].reshape(256,128)[:,:64],axis=1) for k in range(4)]; im=sum(P[k].astype(np.uint8)<<k for k in range(4))
        im[:32]=np.tile(im[32:40],(4,1)); q=lutb[0][:16]; im=q[im]&15; tt={};tm=[];tl=[]
        for r in range(32):
            for c in range(64):
                t=im[r*8:r*8+8,c*8:c*8+8]; b=bytes((t[:,0::2]<<4|t[:,1::2]).ravel())
                if b not in tt: tt[b]=len(tl);tl.append(b)
                tm.append(tt[b])
        txt=(b''.join(tl),np.array(tm,np.uint16)|int(linb[0])<<13); print('texto fase1 tiles',len(tl))
    cmpo=None
    if comp is not None and sec!=29:
        lb=lab[ncmp:ncmp+len(comp)]; Q=np.stack([np.where(t<0,0,near[l][t]) for t,l in zip(comp,lb)]).astype(int); pack=lambda t:bytes(((t[0::2]<<4)|t[1::2]).astype(np.uint8))
        if sec==15:
            v=Q.reshape(10,8,64); o=[]
            for y in(0,4,8):
                for x in(0,4): o+=[pack(v[yy,xx]) for xx in range(x,x+4) for yy in range(y,min(y+4,10))]
            cmpo=(b''.join(o),int(lb[0]),LUNA)
        else:
            RG=np.stack([np.concatenate([[pf[0,:3]*0],[pf[r,:3]*0 if r<0 else pf[r,:3] for r in LN[l]],np.zeros((16,3))])[:16][t] for t,l in zip(Q,lb)]); key={}; ix=[]
            for t,l in zip(Q,lb): ix.append(key.setdefault((pack(t),int(l) if t.any() else 0),len(key)))
            ix=np.array(ix); first=[int(np.nonzero(ix==j)[0][0]) for j in range(len(key))]; z=[j for j,(t,_) in enumerate(key) if not any(t)]; rest=[j for j in range(len(key)) if j not in z]
            if len(comp)==1024: sel,a=vq(RG[[first[j] for j in rest]],np.bincount(ix)[rest].astype(float),384)
            else:   # fase 5: 320 tiles para la cueva y 64 para la pared
                n1=sum(first[j]<1024 for j in rest); assert all((first[j]<1024)==(i<n1) for i,j in enumerate(rest)); bc=np.bincount(ix)[rest].astype(float); fr=RG[[first[j] for j in rest]]
                s1,a1=vq(fr[:n1],bc[:n1],320); s2,a2=vq(fr[n1:],bc[n1:],64); sel=list(s1)+[n1+s for s in s2]; a=np.concatenate([a1,a2+len(s1)])
            print('fase',sec+1,'mezcla: tiles distintos',len(rest),'->',len(sel))
            K=list(key); num={j:0xffff for j in z}; num.update({rest[i]:int(a[i])|K[rest[sel[a[i]]]][1]<<13 for i in range(len(rest))})
            cmpo=(b''.join(K[rest[i]][0] for i in sel),np.array([num[int(j)] for j in ix],np.uint16))
    xob={}
    for n,P,pos in OB:
        i=nx0+sum(len(q[2]) for m,PP,_ in OB[:[o[0] for o in OB].index(n)] for q in PP); o=[]
        for (dx,dy,q,b),(ax,ay) in zip(P,pos):
            tl=[];sp=[]
            for x,y,w,h in q:
                l=int(lab[i]); i+=1; g_=b[y*8:y*8+h*8,x*8:x*8+w*8]; g_=np.where(PZ[g_],0,near[l][g_])*(g_!=0); sp.append((ax+dx+x*8,ay+dy+y*8,w,h,l,len(tl)))
                for c in range(w):
                    for r in range(h): t=g_[r*8:r*8+8,c*8:c*8+8].ravel(); tl.append(bytes((t[0::2]<<4|t[1::2]).astype(np.uint8)))
            o.append((sp,b''.join(tl)))
        xob[n]=o; print('objeto',n,'posturas',len(o),'tiles',[len(t)//32 for _,t in o],'sprites',[len(s) for s,_ in o],'lineas',sorted({s[4] for q in o for s in q[0]}))
    # permitir -1 como negro
    ref=np.full(64,-1,int)
    for l in range(4):
        for i,r in enumerate(LN[l]): ref[l*16+1+i]=r
    if sec==2:   # noche tras los cristales: color de fondo (posicion 32 de CRAM) = el morado mas usado de la capa de texto
        h=np.bincount(texto(rec)[64:224,:512].ravel(),minlength=16)[1:]; k=np.argsort(-h)[:4]; m=np.average(pf[257+k],axis=0,weights=h[k]); ref[32]=257+int(k[np.argmin(((pf[257+k]-m)**2*W).sum(1)+99*(np.abs(pf[257+k,:3]).sum(1)<.01))]); print('noche',ref[32],PAL[ref[32]])
    ee=e.min(1)[:ncmp]/np.maximum(1,cnt[:ncmp].sum(1)); k=np.argsort(-ee)[:6]; print('peores',sec+1,'media>3:',int((ee>3).sum()),[(round(float(ee[j]),1),round(float(cw[j]),4)) for j in k],'LN',[[tuple(map(int,PAL[r][:3])) if r>=0 else -1 for r in l] for l in LN[2:]])
    rms=np.sqrt((e.min(1)*cw).sum()/max(1,(cnt.sum(1)*cw).sum()))
    if sec==29:
        l=int(np.argmin([(cc.sum(0)*d.min(1)).sum() for d in ds])); mm=near[l].copy(); q=np.where(comp<0,0,mm[np.maximum(comp,0)]).astype(np.uint8); dl={bytes(32):0}; nm=[]
        for t in q: t=t.reshape(8,8); nm.append(dl.setdefault(bytes((t[:,0::2]<<4|t[:,1::2]).ravel()),len(dl)))
        cmpo=(b''.join(list(dl)[1:]),np.array([(480+v)|l<<13 if v else 480 for v in nm],np.uint16)); print('llamas: tiles',len(dl)-1,'linea',l)
    falta=[i for i in todos if i not in used]
    if falta:   # los que no se guardan apuntan al guardado mas parecido
        g8=lambda l:np.stack([pf[tv[((i&0x3ff)+((i&0x400)<<1))*64:][:64]][:,:3].reshape(8,8,3).reshape(4,2,4,2,3).mean((1,3)).ravel() for i in l]); A=g8(falta); B=g8(ids)
        for j in range(0,len(falta),64):
            for i,m in zip(falta[j:j+64],((A[j:j+64,None]-B[None])**2).sum(-1).argmin(1)): tab[i]=tab[ids[m]]
    return dict(alt=alt,xob=xob,lorb=lorb,ag=(AG,(np.rint(bg)[2]*512+np.rint(bg)[1]*32+np.rint(bg)[0]*2) if TR.any() else 0),refj=refj,sec=sec,txt=txt,comp=cmpo,tab=tab,tiles=b''.join(tiles),lut=lut,lin=lin,lutb=lutb,linb=linb,nb=nb,ref=ref,mres=mres,mout=mout,pal=p,rms=rms,sprcost=best)
def fontpix():
    a=asset(('T',0x4455a)); n=len(a)//32; o=np.zeros((n,8,8),np.uint8)
    for i in range(n):
        for y in range(8):
            for p in range(4):
                b=a[i*32+y*4+p]
                for x in range(8): o[i,y,x]|=(b>>(7-x)&1)<<p
    return o
FONT=fontpix()
if __name__=='__main__':
    rec=pickle.load(open(R+'rec.pkl','rb'))+pickle.load(open(R+'salas.pkl','rb'))
    CUB={k:v.astype(bool) for k,v in pickle.load(open(R+'cubre.pkl','rb')).items()}; VU=pickle.load(open(R+'vuelos.pkl','rb')); ORBE=rec[0]['orbe']; EX=pickle.load(open(R+'extra.pkl','rb'))
    with Pool() as p: r=p.map(go,rec,1)
    pickle.dump(r,open(R+'conv.pkl','wb')); tot=0;mk={}
    for q in r:
        print(q['sec'],'bgch',q['nb'],'tiles',len(q['tiles'])//32,'mapas',[(k[2],k[4],hex(d)) for k,d in q['mres']][-3:],'rms %.2f spr %.4f'%(q['rms'],q['sprcost'])); tot+=len(q['tiles']); mk.update(q['mout'])
    print('tiles KB',tot//1024,'mapas',len(mk),sum(len(v)*2 for v in mk.values())//1024,'KB')
