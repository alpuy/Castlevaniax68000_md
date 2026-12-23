# titulo: captura del original -> 4 paletas x 15 colores + tiles -> title.pkl
import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
def quant(im,black=False):
    q=(im.astype(int)*7+127)//255; T=q.reshape(28,8,32,8,3).transpose(0,2,1,3,4).reshape(896,64,3)
    W=np.array([3,6,1.5]); rng=np.random.RandomState(1)
    from collections import Counter
    NC=14 if black else 15
    def pal(ts):
        c=Counter(map(tuple,T[ts].reshape(-1,3))); c.pop((0,0,0),None); k=np.array(list(c.keys()) or [(0,0,0)]); n=np.array(list(c.values()) or [1.]).astype(float); P=[k[n.argmax()]]
        while len(P)<NC:
            d=(((k[:,None]-np.array(P)[None])**2)*W).sum(2).min(1)*n**.6
            if d.max()==0: break
            P.append(k[d.argmax()])
        P=np.array(P,float)
        for _ in range(6):
            a=(((k[:,None]-P[None])**2)*W).sum(2).argmin(1)
            for i in range(len(P)):
                m=a==i
                if m.any(): P[i]=np.round((k[m]*n[m,None]).sum(0)/n[m].sum())
        P=np.vstack([[0,0,0],P,np.zeros((15-len(P),3))]); return P
    def err(P): d=(((T[:,:,None]-P[None,None])**2)*W).sum(3); return d.min(2).sum(1),d.argmin(2)
    best=None
    for seed in range(4):
        f=T.reshape(896,-1,3).mean(1); lab=np.zeros(896,int); c=f[rng.choice(896,4,False)]
        for _ in range(12): lab=((f[:,None]-c[None])**2).sum(2).argmin(1); c=np.array([f[lab==i].mean(0) if (lab==i).any() else f[rng.randint(896)] for i in range(4)])
        for _ in range(10):
            Ps=[pal(np.nonzero(lab==i)[0]) if (lab==i).any() else pal([rng.randint(896)]) for i in range(4)]; E=np.array([err(P)[0] for P in Ps]); lab=E.argmin(0)
        e=E.min(0).sum()
        if best is None or e<best[0]: best=(e,[p.copy() for p in Ps],lab.copy())
    e,Ps,lab=best; ix=np.zeros((896,64),int)
    for i in range(4): ix[lab==i]=err(Ps[i])[1][lab==i]
    tiles={bytes(32):0}; m=np.zeros(896,np.uint16)
    for t in range(896):
        b=((ix[t][0::2]<<4)|ix[t][1::2]).astype(np.uint8).tobytes(); m[t]=tiles.setdefault(b,len(tiles))|lab[t]<<13
    P=np.array(Ps).astype(int); cram=(P[:,:,2]<<9|P[:,:,1]<<5|P[:,:,0]<<1).ravel()
    out=np.array([[Ps[lab[t]][ix[t]]] for t in range(896)]).reshape(28,32,8,8,3).transpose(0,2,1,3,4).reshape(224,256,3)*255//7
    print('tiles',len(tiles),'err',e); return (b''.join(tiles),m.astype('>u2').tobytes(),cram.astype('>u2').tobytes()),out.astype(np.uint8)
if __name__=='__main__':
    x=X(0)
    for k in range(1500): x.run(1,0xff&~(0x20 if k>900 and (k%60)<8 and k<1200 else 0))
    im=x.img().copy(); C.c_int.in_dll(x.l,'nospr').value=1; x.run(1); ns=x.img().copy(); im2=ns.copy(); im2[156:173]=im[156:173]
    im=im2[20:244]; Image.fromarray(np.hstack([x_ for x_ in (ns[20:244],im)])).save(R+'png/q.png')
    d,o=quant(im); Image.fromarray(np.hstack([im,o])).save(R+'png/title.png'); pickle.dump(d,open(R+'title.pkl','wb'))
