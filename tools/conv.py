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
    w=np.asarray(w).astype(int); g=w>>11&31;r=w>>6&31;b=w>>1&31
    q=lambda v:np.minimum(7,(v*7+18)//31)
    return np.stack([q(r),q(g),q(b)],-1)
W=np.array([3.,6.,1.5])
def reduce_cols(cols,wts,k):
    """cols: lista de indices X68k(0-511) con peso; PAL global md 3bpc. medoides."""
    u={}
    for c,w in zip(cols,wts):
        t=tuple(PAL[c]); 
        if t in u: u[t][1]+=w; 
        else: u[t]=[c,w]
    pts=np.array(list(u.keys()),float).reshape(-1,3); reps=[v[0] for v in u.values()]; ww=np.array([v[1] for v in u.values()],float)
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
def go(rec):
    global PAL
    np.random.seed(1); sec=rec['sec']; pals=np.stack(rec['pals']); p=np.frombuffer(np.median(pals.reshape(len(pals),-1,2)@np.array([256,1]),0).astype('>u2').tobytes(),'>u2')
    if sec in(24,26): p=np.frombuffer(pals[int(np.argmax([rgbmd(np.frombuffer(q.tobytes(),'>u2')).sum() for q in pals]))].tobytes(),'>u2')
    PAL=rgbmd(p)
    if sec==0:   # la capa de texto usa la paleta 0: cuenta como caracteres BG
        tvr=rec['shots'][0]; P=[np.unpackbits(tvr[k*0x20000+0x1000:k*0x20000+0x8000].reshape(224,128)[:,:64],axis=1) for k in range(4)]; im=sum(P[k].astype(np.uint8)<<k for k in range(4))
        for y in range(0,224,8):
            for x_ in range(0,512,8): t=im[y:y+8,x_:x_+8]; rec['bgc'][(0,((t[:,0::2]<<4)|t[:,1::2]).tobytes())]+=1
    # ---- sprites
    use=collections.defaultdict(lambda:np.zeros(16))
    for (c,pat),n in rec['spr'].items():
        a=np.frombuffer(pat,np.uint8); h=np.bincount(np.concatenate([a>>4,a&15]),minlength=16); h[0]=0; use[c]+=h*min(n,60)
    font=np.zeros(16); f=np.frombuffer(FONT,np.uint8); font=np.bincount(f.ravel(),minlength=16)*20.; font[0]=0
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
    # tileset: ultimo destino en e1..e3
    tv=rec['shots'][0][0x10000:0x50000]
    ids=sorted(used); T=np.stack([tv[((i&0x3ff)+((i&0x400)<<1))*64:][:64] for i in ids])
    cw=np.array([min(used[i],200) for i in ids],float)
    nz=[i for i in range(len(ids)) if T[i].any()]
    pf=PAL.astype(float)
    cnt=np.zeros((len(ids),512)); 
    for i in range(len(ids)): cnt[i]=np.bincount(T[i],minlength=512)
    cnt[:,0]=0
    # caracteres BG (PCG) como tiles adicionales en el reparto de paletas
    BG=[k for k in rec['bgc'] if any(k[1])]; nb=len(BG); nt=len(ids)
    if nb:
        cb=np.zeros((nb,512))
        for j,(c,pat) in enumerate(BG):
            a=np.frombuffer(pat,np.uint8); h=np.bincount(np.concatenate([a>>4,a&15]),minlength=16); h[0]=0; cb[j,256+c*16:272+c*16]=h
        f=cw.sum()*1.0; wb=np.array([min(rec['bgc'][k],3000) for k in BG],float); wb*=f/wb.sum()
        cnt=np.vstack([cnt,cb]); cw=np.concatenate([cw,wb]); nz+=list(range(nt,nt+nb))
    fea=(cnt@(pf[:512]*np.sqrt(W)))/np.maximum(1,cnt.sum(1))[:,None]
    def repdist(reps): 
        q=np.array([[0,0,0] if r<0 else pf[r] for r in reps]); return ((pf[:512,None]-q[None])**2*W).sum(-1)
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
                w=(cnt*cw[:,None])[lab==j].sum(0); c=[int(x) for x in np.nonzero(w)[0]]
                B.append(reduce_cols(c,w[c]/w.sum(),15)[0] if c else [0])
            dm=[repdist(b).min(1) for b in B]; e=np.stack([cnt@d for d in dm],1); nl=np.argmin(e,1)
            if (nl==lab).all(): break
            lab=nl
        err=(e.min(1)*cw).sum()
        if bestall is None or err<bestall[0]: bestall=(err,B,)
    B=bestall[1]; LN=[L[0],L[1],B[0],B[1]]
    ds=[repdist(l) for l in LN]; e=np.stack([cnt@d.min(1) for d in ds],1); lab=np.argmin(e,1)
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
            u=cnt[nt:]*cw[nt:,None]; u=u[:,256+c*16:272+c*16].sum(0)
            if not u.any(): u=np.ones(16); u[0]=0
            l=int(np.argmin([(d.min(1)[256+c*16:272+c*16]*u).sum() for d in ds])); m=near[l][256+c*16:272+c*16].copy(); m[0]=0; linb[c]=l
            for v in range(256): lutb[c,v]=m[v>>4]<<4|m[v&15]
    # LUT sprites
    lut=np.zeros((16,256),np.uint8); lin=np.zeros(16,np.uint8)
    for c in range(16):
        l=0 if c in g[0] else 1; q=np.array([[0,0,0] if r<0 else pf[r] for r in L[l]]); m=np.zeros(16,int)
        for i in range(1,16): 
            dd_=((pf[256+c*16+i]-q)**2*W).sum(-1); m[i]=int(dd_.argmin())+1
        if c==1: l=1; m=np.arange(16)
        for v in range(256): lut[c,v]=m[v>>4]<<4|m[v&15]
        lin[c]=l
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
    # permitir -1 como negro
    ref=np.full(64,-1,int)
    for l in range(4):
        for i,r in enumerate(LN[l]): ref[l*16+1+i]=r
    rms=np.sqrt((e.min(1)*cw).sum()/max(1,(cnt.sum(1)*cw).sum()))
    return dict(sec=sec,txt=txt,tab=tab,tiles=b''.join(tiles),lut=lut,lin=lin,lutb=lutb,linb=linb,nb=nb,ref=ref,mres=mres,mout=mout,pal=p,rms=rms,sprcost=best)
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
    rec=pickle.load(open(R+'rec.pkl','rb'))
    with Pool() as p: r=p.map(go,rec,1)
    pickle.dump(r,open(R+'conv.pkl','wb')); tot=0;mk={}
    for q in r:
        print(q['sec'],'bgch',q['nb'],'tiles',len(q['tiles'])//32,'mapas',[(k[2],k[4],hex(d)) for k,d in q['mres']][-3:],'rms %.2f spr %.4f'%(q['rms'],q['sprcost'])); tot+=len(q['tiles']); mk.update(q['mout'])
    print('tiles KB',tot//1024,'mapas',len(mk),sum(len(v)*2 for v in mk.values())//1024,'KB')
