"""Salas que estan detras de una puerta y cambian de decorado dentro de la misma fase: reloj (15), galeria de los retratos (21), salon en
llamas (22), torre y trono (24). Un piloto automatico llega hasta ellas en el original y anota lo mismo que rec.py y vuelos.py.
Salida: salas.pkl = lista de registros con sec 27..30"""
import sys,os,pickle,struct,collections;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
from multiprocessing import Pool
from rec import FN
from vuelos import cambian,sv
SALAS={27:(14,0xf,None),28:(20,0x14,None),29:(21,0x1d,0xe000),30:(23,0x23,None)}   # la torre y el trono comparten decorado   # sec: (fase-1, puerta, tabla BG visible)
OBJ=range(0xe06,0xe06+48*56,48)
def abre(n):
    x=X(0); x.run(560); a=0x20000+0x14624; assert bytes(x.ram[a:a+2])==b'\x60\x3a'; x.ram[a:a+2]=(0x4e,0x71)   # la puerta acepta al personaje aunque este en el aire
    return x
espera=[False]
def viaja(m,n,N,ver):
    """vuela invencible a derecha e izquierda y entra por cada puerta que aparece; ver(m,i) devuelve True para acabar"""
    q=0;last=None;t=m.w(0xcaa);usadas=set();d='L' if sv(m.w(0xdaa))>150 else 'R';yi=0;Y=(150,200,90,40)
    for i in range(N):
        if m.w(0xca4)!=9 or m.w(0xd06)!=n or ver(m,i): return
        m.pw(0xcf8,0);m.pw(0x191a,16);nt=m.w(0xcaa)
        if nt!=t:
            dt=min(4,(nt-t)&0xffff);t=nt;cam=(sv(m.w(0xaa4)),sv(m.w(0xaa8)));q=0 if cam!=last else q+dt;last=cam; p=None
            for a in OBJ:
                if m.w(a)==0xc:
                    x,y,s=sv(m.w(a+4)),sv(m.w(a+8)),m.w(a+0x22)
                    if m.w(a+0x1c)!=0:
                        if m.w(0xdc2): p='pasa'; break
                        continue
                    if s not in usadas and not espera[0] and m.w(a+0x20)!=3 and 4<=x<=250 and 0<y<230: p=(a,x,y,s,m.w(a+0x20))
            if p=='pasa': m.run(1); q=0; continue
            if p:
                a,x,y,s,lado=p; v=0x8000 if lado==1 else 0
                for k in(0,1):
                    m.pw(0xdaa,x);m.pw(0xdae,y); m.pw(0xdbe,v); m.pw(0xdc2,0)
                    if k==0: m.run(1,0xff&~(4 if lado==1 else 8))
                m.run(2)
                if m.w(a+0x1c): usadas.add(s); d='L' if d=='R' else 'R'
                continue
            if q>60: q=0; d={'R':'L','L':'R'}[d]; yi+=d=='R'
            m.pw(0xdaa,128+4*dt if d=='R' else 128-4*dt); m.pw(0xdae,Y[yi%4]); m.pw(0xdac,0);m.pw(0xdb0,0)
        m.run(1)
def go(q):
    num,sem=q; sec,pta,bgt=SALAS[num]; x=abre(sec); b=x.arr('bpt',0x28000)
    for a in(0x3d632,0x31f4,0x3954,0x239da,0x3850,0x3890): b[a//2]=1
    n0=C.c_uint32.in_dll(x.l,'nblog'); n0.value=0; x.arr('acc',0x28000,C.c_uint32)[:]=0; prof=(C.c_uint32*0x100000)(); C.c_void_p.in_dll(x.l,'prof').value=C.addressof(prof); C.c_int.in_dll(x.l,'track').value=2
    v0=x.ram[x.BSS:x.BSS+0x43b92].copy(); x.pw(0xd06,sec);x.pw(0xca6,0);x.pw(0xca4,6); L=0x20000;B=x.BSS
    bl=x.arr('blog',65536*10,C.c_uint32).reshape(-1,10); tvR=x.arr('tvR',0x30000)
    lz=[];mp=[];cur=[-1];LX=set();pals=[];spr=collections.Counter();bgc=collections.Counter();shots=[];W=collections.Counter();G=[];BN=set();P=collections.Counter();lnt=[];st=dict(f=0,dentro=-1,ult=None)
    rnd=np.random.RandomState(sem)
    def reg():
        for q in bl[:n0.value]:
            q=[int(v) for v in q]
            if q[0]==0x31f4: cur[0]=(q[4]-L-0x3562)//0x18
            elif q[0]==0x3d632:
                a=q[8]; k=('T',a-L) if a<B else (FN[cur[0]],a-B-0x2c72); lz.append((k,q[9]-B if B<=q[9]<B+0x43b92 else q[9]))
            elif q[0]==0x239da: mp.append((q[8]-B,q[7]-B,q[9],q[3]&0xffff,len(lz)))
        n0.value=0
    def mira(m,i):
        reg(); s_=st
        for a in OBJ:
            if m.w(a)==0xc and m.w(a+0x1c)==pta and m.w(0xdc2): s_['ult']='cruza'; s_['obj']=a
        if s_['dentro']<0:
            if s_['ult']=='cruza':
                if s_.get('t'): s_['t']+=1
                elif m.w(s_['obj']+0x1c)==pta and m.w(s_['obj']+0x1e)>=0x3e or m.w(s_['obj'])!=0xc: s_['t']=1; tvR[:]=0
                if s_.get('t',0)>75: s_['dentro']=i   # ya en la sala nueva, con el fundido acabado
            return False
        if num==28 and 'pelea' not in s_:   # la Muerte: quedarse a la izquierda para que salga y use todos sus ataques (sus colores se cargan al empezar)
            s_['pelea']=1; r_=np.random.RandomState(5)
            for z in range(1500):
                m.pw(0x191a,16); m.pw(0xcf8,0)
                if z%60==0: px,py=int(r_.randint(20,110)),int(r_.choice([60,100,150,180]))
                m.pw(0xdaa,px); m.pw(0xdae,py); m.pw(0xdac,0); m.pw(0xdb0,0); m.run(1); mira(m,s_['dentro']+250+z%1200)
            s_['dentro']=i
        if num==30 and 'pelea' not in s_ and m.w(0x1974) not in(0,0x77) and sv(m.w(0xaa4))<170:   # Dracula: un rato de pelea y, con el siguiente golpe, su segunda forma
            s_['pelea']=1
            for z in range(3400):
                m.pw(0x191a,16); m.pw(0xcf8,0); m.pw(0x1918,0x300); m.pw(0xdaa,60 if z<900 else 40+z//40%8*24); m.run(1); mira(m,s_['dentro']+250+z%1200)
                if z==700: assert m.ram[0x2eb26]==0x64; s_['ant']=m.ram[0x2eb26:0x2eb2a].copy(); m.ram[0x2eb26:0x2eb2a]=(0x4e,0x71,0x60,0)
                if z==1700: m.ram[0x2eb26:0x2eb2a]=s_['ant']
            return True
        k=i-s_['dentro']; espera[0]=k<240
        if num!=30 and any(m.w(a)==0xc and m.w(a+0x1c) and m.w(a+0x1c)!=pta and m.w(0xdc2) for a in OBJ): return True   # se va por otra puerta
        if k%6==0:
            o=np.nonzero(tvR)[0]//2; tvR[:]=0; tv=m.arr('tv',0x80000)
            if len(o): 
                c=np.unique((o[:,None]+np.array([0,-4,4,-1,1,-16,16,-256,256]))&0x17fff); w=np.frombuffer(tv[0x50000:0x80000].tobytes(),'>u2')[c]&0x7ff; W.update(w.tolist())
        if num==29 and 'll' not in st and m.w(0xcd4)==21: g=m.arr('gv',0x80000).reshape(512,512,2)[:,:128]; st['ll']=np.stack([g[352:448,:,1],g[32:128,:,0],g[224:320,:,0],g[416:512,:,0]]).copy()   # los 4 cuadros de las llamas
        if k%8==0:
            vc=m.arr('io_vc',0x700); s=m.arr('spr',0x10000); pals.append(vc[:0x400].copy()) if len(pals)<(700 if num==30 else 200) else 0
            G.append(vc[:0x200].copy()); P[vc[0x200:0x400].tobytes()]+=1
            for e in s[:1024].reshape(-1,8):
                if e[7]&3: spr[(int(e[4]&15),bytes(s[0x8000+int(e[5])*128:0x8080+int(e[5])*128]))]+=1
            if bgt:
                for e,n in zip(*np.unique(np.frombuffer(s[bgt:bgt+0x2000].tobytes(),'>u2')&0xfff,return_counts=True)): e=int(e); BN.add(e); bgc[(e>>8&15,bytes(s[0x8000+(e&255)*32:0x8020+(e&255)*32]))]+=int(n)
            if not shots: shots.extend([m.arr('tv',0x80000).copy(),s.copy(),m.arr('crtc',64).copy(),vc.copy()]); lnt.append(m.arr('lnt',256*20,C.c_uint16).reshape(256,20).copy()); st['img']=m.img()
        return k>(1500 if num!=30 else 4000)
    espera[0]=False; n=0
    while x.w(0xca4)!=9 and n<2000: x.run(1); n+=1; reg()
    x.pw(0x1974,0x77) if num==30 else 0; x.run(30); viaja(x,sec,5500,mira)
    return dict(sec=num,llamas=st.get('ll'),bgn=sorted(BN),lz=lz,mp=mp,pals=pals,spr=spr,bgc=bgc,shots=shots,pc=np.frombuffer(prof,np.uint32)[0x10000:0x10000+0x28000]>0,acc=x.arr('acc',0x28000,C.c_uint32).copy(),img=st.get('img'),lnt=lnt[0] if lnt else None,textw=x.arr('textw',0x48000).copy(),vars=v0,words=W,vu=([(np.frombuffer(k,'>u2').astype('>u2'),n) for k,n in P.most_common()],spr,cambian(G)) if G else None)
if __name__=='__main__':
    os.dup2(os.open('/dev/null',os.O_WRONLY),2)
    with Pool(4) as p: r=p.map(go,[(s,0) for s in SALAS],1)
    pickle.dump(r,open(R+'salas.pkl','wb'))
    for q in r: print(q['sec'],'lz',len(q['lz']),'mapas',len(q['mp']),'paletas',len(q['pals']),'sprites',len(q['spr']),'bg',len(q['bgc']),'palabras',len(q['words']),'versiones',[n for _,n in q['vu'][0]][:8] if q['vu'] else None)
    from PIL import Image
    Image.fromarray(np.hstack([q['img'] if q['img'] is not None else np.zeros((256,256,3),np.uint8) for q in r])).save(R+'png/salas.png')
