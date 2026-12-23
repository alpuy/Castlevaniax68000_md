import sys,pickle,struct,collections;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
from multiprocessing import Pool
FN=['TITLE_V','TITLE_S']+[f'BLK{i}_{c}' for i in range(1,9) for c in 'VS']+['MAP','ENDING','CI_0','BLK0_V','BLK0_S','SAVEDATA','DRA','DEMODAT0']
def go(sec,frames=2600,seed=0):
    intro=sec==24
    if intro: sec=0
    mapa=sec==26
    if mapa: sec=20 if seed else 2
    x=X(0);x.run(560); b=x.arr('bpt',0x28000)
    for a in (0x3d632,0x31f4,0x3954,0x239da,0x3850,0x3890): b[a//2]=1
    C.c_uint32.in_dll(x.l,'nblog').value=0
    x.arr('acc',0x28000,C.c_uint32)[:]=0; prof=(C.c_uint32*0x100000)(); C.c_void_p.in_dll(x.l,'prof').value=C.addressof(prof)
    C.c_int.in_dll(x.l,'track').value=2
    v0=x.ram[x.BSS:x.BSS+0x43b92].copy(); x.pw(0xd06,sec);x.pw(0xca6,0);x.pw(0xca4,6); L=0x20000;B=x.BSS
    n0=C.c_uint32.in_dll(x.l,'nblog'); bl=x.arr('blog',65536*10,C.c_uint32).reshape(-1,10)
    rnd=np.random.RandomState(sec+seed*100); lz=[];mp=[];cur=-1;pals=[];spr=collections.Counter();bgc=collections.Counter();shots=[];st9=0;bgm={}
    LX=set();mon=0;lnt=None
    for f in range(frames//3):
        j=0
        if mapa and x.w(0xca4)==9 and not mon: x.run(60); x.pw(0x1968,x.w(0x1968)|1); mon=1
        if mapa and x.w(0xca4)==11 and x.w(0xca6)==1 and mon==1: x.pw(0xdd2,0)
        if x.w(0xca4)==9:
            st9+=1; j=8 if rnd.rand()<.75 else (4 if rnd.rand()<.3 else 0)
            if rnd.rand()<.3: j|=0x20
            if rnd.rand()<.2: j|=0x40
            x.pw(0xcf8,0)
        x.run(3,0xff&~j)
        for q in bl[:n0.value]:
            q=[int(v) for v in q]
            if q[0]==0x31f4: cur=(q[4]-L-0x3562)//0x18
            elif q[0]==0x3d632:
                a=q[8]; k=('T',a-L) if a<B else (FN[cur],a-B-0x2c72); 
                if (k,q[9]) not in LX: LX.add((k,q[9])); 
                lz.append((k,q[9]-B if B<=q[9]<B+0x43b92 else q[9]))
            elif q[0]==0x239da: mp.append((q[8]-B,q[7]-B,q[9],q[3]&0xffff,len(lz)))
        n0.value=0
        if mapa and (x.w(0xca4),x.w(0xca6)) in((11,0),(11,1)): lz.clear();mp.clear()
        if mapa and mon and x.w(0xca4)==8: break
        if intro and x.w(0xca4)>=8: break
        if (x.w(0xca4)==7 and x.w(0xca6)>=2 and f%4==0) if intro else (x.w(0xca4)==11 and x.w(0xca6) in(4,5) and f%4==0) if mapa else (x.w(0xca4)==9 and x.w(0xd06)==sec and st9>10 and f%4==0):
            vc=x.arr('io_vc',0x700); s=x.arr('spr',0x10000)
            if len(pals)<60: pals.append(vc[:0x400].copy())
            sp=s[:1024].reshape(-1,8)
            for e in sp:
                if e[7]&3: spr[(int(e[4]&15),bytes(s[0x8000+int(e[5])*128:0x8080+int(e[5])*128]))]+=1
            if sec in(2,3,4,5,12,14,17):
                for t in ((0xc000,) if sec in(3,4) else (0xe000,)):
                    for e,n in zip(*np.unique(np.frombuffer(s[t:t+0x2000].tobytes(),'>u2')&0xfff,return_counts=True)): e=int(e); bgc[(e>>8&15,bytes(s[0x8000+(e&255)*32:0x8020+(e&255)*32]))]+=int(n)
            if (mapa or st9>10 or (intro and x.w(0xca6)>=4)) and not shots: shots=[x.arr('tv',0x80000).copy(),s.copy(),x.arr('crtc',64).copy(),vc.copy()]; lnt=x.arr('lnt',256*20,C.c_uint16).reshape(256,20).copy()
    pc=np.frombuffer(prof,np.uint32)[0x10000:0x10000+0x28000]>0
    return dict(sec=24 if intro else 26 if mapa else sec,lz=lz,mp=mp,pals=pals,spr=spr,bgc=bgc,shots=shots,pc=pc.copy(),acc=x.arr('acc',0x28000,C.c_uint32).copy(),img=x.img(),lnt=lnt,textw=x.arr('textw',0x48000).copy(),vars=v0)
def esfera():
    """paleta de la esfera que sale al vencer a un jefe: se llama a la rutina que la crea desde el hueco de un evento"""
    x=X(0); x.run(560); a=0x20000+0xd1e; x.pw(0xd06,2);x.pw(0xca6,0);x.pw(0xca4,6)
    while x.w(0xca4)!=9: x.run(1)
    x.run(60); x.ram[a:a+12]=np.frombuffer(struct.pack('>HIHI',0x4eb9,0x20000+0x3fd0,0x4ef9,0x20000+0xe10),np.uint8); x.pw(0xcd4,0x18); x.run(4)
    return x.arr('io_vc',0x700)[0x340:0x360].reshape(-1,2).astype(int)@np.array([256,1])
def go26():
    with Pool(2) as p: a,b=p.starmap(go,[(26,3000,0),(26,3000,1)])
    a['spr']+=b['spr']; return a
if __name__=='__main__' and sys.argv[1:]==['26']:
    r=[q for q in pickle.load(open(R+'rec.pkl','rb')) if q['sec']!=26]+[go26()]; pickle.dump(r,open(R+'rec.pkl','wb')); q=r[-1]
    print(q['sec'],q['lz'],q['mp'],len(q['pals']),len(q['spr']),len(q['shots'])); sys.exit()
if __name__=='__main__':
    with Pool() as p: r=p.map(go,range(25),1)
    r.append(go26()); r[0]['orbe']=esfera(); pickle.dump(r,open(R+'rec.pkl','wb'))
    for q in r: print(q['sec'],len(q['lz']),len(q['mp']),len(q['pals']),len(q['spr']),len(q['shots']),q['mp'][:3])
