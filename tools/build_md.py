"""Construye la ROM de Mega Drive a partir de los datos extraidos de los dos discos."""
import sys,struct,pickle,re,os,subprocess
sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
import numpy as np, dradis as D
from cand import cands,I
import conv
from rec import FN
R=(__import__('os').environ['DRA_ROOT']+'/'); O=R+'out/'; os.makedirs(O,exist_ok=True)
START=int(os.environ.get('SEC','0')); TEXT=0x10000; END=D.END
rec=pickle.load(open(R+'rec.pkl','rb'))+pickle.load(open(R+'salas.pkl','rb'))
E78=0xe78000-0x20000-0x4664a-0x2c72; TORRE=[]   # la torre de la 24 descomprime sus tiles desde VRAM ($e78000), donde esta BLK8_V sin tocar
for r in rec:
    TORRE+=[('BLK8_V',k[1]-E78) for k,d in r['lz'] if k[1]>=E78]; r['lz']=[(k,d) for k,d in r['lz'] if k[1]<E78]
cv=pickle.load(open(R+'conv.pkl','rb')); LOR=[2,5,8,11,14,17,20,23,27,28,30]; snap=pickle.load(open(R+'boot.pkl','rb'))
img=bytearray(D.img)
# ---- variables dentro del texto que pasan a RAM
TV=[(0x2610,0x2800),(0x354c,0x355a),(0x8690,0x8692),(0x909a,0x909c),(0x9142,0x914a),(0x91d0,0x91d4),(0x2a0a2,0x2a0a4),(0x2dfde,0x2dfe2),(0x30d0a,0x30d0c),(0x30d6e,0x30d72),
 (0x31426,0x31428),(0x333b8,0x333ba),(0x356e2,0x356e8),(0x375ca,0x375e4),(0x380aa,0x380c4),(0x387c2,0x387e4),(0x38e1e,0x38e3c),(0x3a7a6,0x3a7a8),(0x3a7e0,0x3a7e2),(0x3b0d2,0x3b0d4),
 (0x3d5c0,0x3d5c4),(0x3d630,0x3d632),(0x3d83a,0x3d850),(0x463fe,0x46404)]
tvmap={};tvb=bytearray();a=0xFF4C00
for lo,hi in TV:
    tvmap[(lo,hi)]=a; tvb+=(b'\1'+snap['text'][lo+1:hi] if lo==0x354c else snap['text'][lo:hi]); a+=hi-lo
    for q in D.relv:
        if lo<=q<hi: v=struct.unpack('>I',snap['text'][q:q+4])[0]-0x20000; print('puntero en var',hex(q),hex(v)); struct.pack_into('>I',tvb,len(tvb)-(hi-q),tvmap[(lo,hi)]+4)
assert a<0xFF5000
STAT=None
def reloc(v,site):
    if v>>24: return v&0xff000000|reloc(v&0xffffff,site)&0xffffff
    if v<END:
        for (lo,hi),b in tvmap.items():
            if lo<=v<hi: return b+v-lo
        return TEXT+v
    o=v-END
    if o<0x2c72: return 0xFF0000+o
    if 0x15000<=o<=0x16192: return 0xFF5000+o-0x15000   # hasta el final (incluido) de la lista de fragmentos 15592..16192
    if 0x19592<=o<0x1ad90: return 0xFF6592+o-0x19592
    if 0x25d92<=o<0x42f24: return SYM['T_STAT']+o-0x25d92
    return 0x700000+(o&0x7ffff)
SH=dict(crtc=0xFF2C80,spc=0xFF2CC0,vc=0xFF2D00,dum=0xFF2D40,pal=0xFF3000)
def hw(v):
    if 0xc00000<=v<0xe80000: return v-0x800000
    if 0xe80000<=v<0xe80030: return SH['crtc']+v-0xe80000
    if 0xe82000<=v<0xe82400: return SH['pal']+v-0xe82000
    if 0xe82400<=v<0xe82402: return SH['vc']+v-0xe82400
    if 0xe82500<=v<0xe82502: return SH['vc']+0x10+v-0xe82500
    if 0xe82600<=v<0xe82602: return SH['vc']+0x20+v-0xe82600
    if 0xeb0800<=v<0xeb0812: return SH['spc']+v-0xeb0800
    if 0xeb0000<=v<0xec0000: return v-0x800000
    return SH['dum']+(v&0x3f)
XIMM=re.compile(r'\$(473f[48]\.l|47f96\.l|8\(a0\)|4\(a0\))$')
def patchhw():
    n=0
    for i,v,ok,t in cands():
        tab=(0xb60e<=i<0xb6a0 and 0xe38000<=v<0xe39800) or (0xb6c0<=i<0xb950 and 0xc00000<=v<0xc40000 and v&0x3f==1) or (0x4432a<=i<0x444b4 and (i-0x4432a)%12 in(0,4))
        if not tab:
            if not ok: continue
            if t.startswith('??') and 'ori.' in t: continue
            if i in(0xdec4,0xdf94,0x32eca,0x34434): continue
            if '#$%x'%v in t and XIMM.search(t): continue
        struct.pack_into('>I',img,i,0x680000 if i==0x23b86 else hw(v)); n+=1
        # esperas de sincronismo -> estado del VDP
        if v==0xe88001 and struct.unpack_from('>H',img,i-4)[0]==0x0839:
            b=img[i-1]; 
            if b in(4,7): img[i-1]=3 if b==4 else 2; struct.pack_into('>I',img,i,0xC00005)
    return n
# ---- datos
asm=[];blob={};nblob=0
def binf(sym,b):
    b=bytes(b); b+=bytes(-len(b)%4)
    if b in blob: asm.append(' .global %s\n .equ %s,%s'%(sym,sym,blob[b])); return
    blob[b]=sym; f=O+'d_%s.bin'%sym; open(f,'wb').write(b); asm.append(' .balign 4\n .global %s\n%s: .incbin "%s"'%(sym,sym,f))
w=lambda a:np.asarray(a).astype('>u2').tobytes()
binf('T_STAT',snap['stat']); binf('T_ZERO',bytes(4096)); binf('T_TVINIT',tvb)
bv=bytearray(snap['vars'][:0x2c74]); struct.pack_into('>I',bv,0xcb2,0xFF1C72); binf('T_BOOTV',bv)
from conv import TRGBS as _QS,TABSEC as _TS
_us=sorted(set(_TS)); binf('T_TABS',bytes(_us.index(t) for t in _TS)+b'\0')
binf('T_RGB',b''.join(w(_QS[t][:,1]<<5|_QS[t][:,0]<<1|_QS[t][:,2]<<9) for t in _us)); binf('T_FMAP',bytes(4))
fp=conv.FONT; ft=[]
for i in range(96): ft.append(bytes((int(fp[i][y,x])<<4)|int(fp[i][y,x+1]) for y in range(8) for x in range(0,8,2)) if i<len(fp) else bytes(32))
binf('T_TV48',snap['tv'][0x48000:0x50000]); binf('T_TV68',snap['tv'][0x68000:0x70000]); assert not np.frombuffer(bytes(snap['spr'][0x8000:0xA000]+snap['spr'][0xA080:0x10000]) if isinstance(snap['spr'],bytes) else np.concatenate([snap['spr'][0x8000:0xA000],snap['spr'][0xA080:0x10000]]).tobytes(),np.uint8).any(); binf('T_PCG0',snap['spr'][0xA000:0xA080])
binf('T_FONT',b''.join(ft))
dst={}
for r in rec:
    for k,d in r['lz']: dst.setdefault(conv.ALIAS.get(k,k),set()).add(d)
# los juegos de tiles de fondo ya van convertidos: no hacen falta en crudo
SKIP={k for k,d in dst.items() if all(0xe10000<=x<0xe3c000 for x in d)}
# estos otros solo se copian al juego de tiles o son origen de texturas de giros: el motor no los lee nunca
SKIP|={(f,o) for f,l in(('BLK1_S',(37522,42504,45744)),('BLK3_V',(48676,54934,61032)),('BLK4_V',(42286,)),('BLK7_V',(49392,50884,54650)),('BLK8_V',(76368,))) for o in l}
keys={};lz=['T_LZE:'];an={}
# tiles del jefe de la fase 6: un solo bloque contiguo en ROM (los 6 recursos sueltos apuntan dentro)
_dk=[('BLK2_V',x) for x in(46920,51714,57198,62540,68102,73634)]; _t=b''.join(conv.asset(k) for k in _dk); binf('T_DRT',_t); _o=0
for k in _dk: b=conv.asset(k); b+=bytes(-len(b)%4); blob[b]='T_DRT+%d'%_o; _o+=len(b)
# recursos que solo se cargan en peleas con jefes y no salen en las grabaciones de rec.py
def lzcod():
    """busca en el codigo cada 'lea origen,a5 ... jsr descompresor' y el fichero de fase al que pertenece"""
    o=[]; pcs=range(0,END-6,2); last=None
    for pc in pcs:
        q=struct.unpack_from('>H',D.img,pc)[0]
        if q==0x4bf9 and pc+2 in D.relv: last=(pc,D.relv.get(pc+2,1<<31))
        if q in(0x4eb9,0x4ef9) and D.relv.get(pc+2)==0x3d632 and last and pc-last[0]<40:
            v=last[1]
            if not v<END+0x100000 or v<0: continue
            if v<END: o.append(('T',v)); continue
            f=v-END-0x2c72; k=[]
            for n in ['BLK%d_%s'%(i,c) for i in range(1,9) for c in 'VS']:
                try: l=conv.unlze(conv.fdata(n),f)[0]
                except Exception: continue
                if 64<=len(l)<=0x8000: k.append(n)
            if len(k)==1: o.append((k[0],f))
            elif len(k)<16 and k: print('origen dudoso',hex(pc),hex(f),k)
    return o
_h={k for r in rec for k,d in r['lz']}; _n=[k for k in dict.fromkeys(lzcod()) if k not in _h and k[0]!='T']; print('graficos solo en el codigo',len(_n),sum(len(conv.asset(k)) for k in _n)//1024,'KB'); rec[0]['lz']+=[(k,0) for k in _n]
rec[0]['lz']+=[((f,o),0) for f,o in(('BLK2_S',10534),('BLK2_S',14672),('BLK2_S',44234),('BLK5_S',10384),('BLK8_S',31540),('T',0x44936)) if (f,o) not in _n]
def asym(k):
    k=conv.ALIAS.get(k,k)
    if k not in an: an[k]='A_%d'%len(an); binf(an[k],conv.asset(k))
    return an[k]
for r in rec:
    for k,d in r['lz']:
        kk=(0xff if k[0]=='T' else FN.index(k[0]))<<24|k[1]
        if kk in keys: continue
        keys[kk]=1; lz.append(' .long 0x%x,%s,%d'%(kk,'T_ZERO' if conv.ALIAS.get(k,k) in SKIP else asym(k),len(conv.asset(k))))
assert FN[16]=='BLK8_V' and 0x10000000 not in keys; binf('T_RAW21',conv.fdata('BLK8_V')[:0x8000]); lz.append(' .long 0x10000000,T_RAW21,0x8000'); lz+=[' .long 0x%x,T_ZERO,%d'%(0x20000000|k[1],len(conv.asset(k))) for k in dict.fromkeys(TORRE)] # bloque sin comprimir de la fase 22
_map=conv.fdata('MAP'); binf('T_MAPP',_map[0x6056-0x2c72:0x6056-0x2c72+2+0x200]); binf('T_B6P',conv.fdata('BLK6_S')[0xcf58-0x2c72:0xcf58-0x2c72+32])
lz.append(' .long -1,0,0'); asm+=[' .balign 4\n .global T_LZE,T_MAP,T_SEC']+lz
ms={}; chk={}; mt0=[]; mt=['T_MAP:']; pad={}
for q in cv:
    for k,d in q['mres']: pad.setdefault(k,set()).add(d&0x7ff)
assert all(len(v)==1 for v in pad.values())
for q in cv:
    for k,o in q['mout'].items():
        if k in ms: continue
        ms[k]='M_%d'%len(ms); _b=bytes(next(iter(pad[k])))+w(o); _b+=bytes(-len(_b)%2048); _l=[]
        for _i in range(0,len(_b),2048):
            _q=_b[_i:_i+2048]
            if _q not in chk: chk[_q]='C_%d'%len(chk); binf(chk[_q],_q)
            _l.append(chk[_q])
        mt0.append('%s: .long %s'%(ms[k],','.join(_l)));   # destino a mitad de bloque de 2 KB: relleno delante
        k5,o5,k4,o4,nb=k; mt.append(' .long %s+%d,%s+%d,%d,%s'%(asym(k5),o5,asym(k4),o4,nb,ms[k]))
asm+=[' .balign 4']+mt0+mt+[' .long 0,0,0,0']; st=['T_SEC:']; gid={}; lrow={}
def filas(sym,l):   # las tablas de 256 bytes iguales se comparten
    o=[]
    for r in l:
        r=r.tobytes()
        if r not in lrow: lrow[r]='L_%d'%len(lrow); binf(lrow[r],r)
        o.append(lrow[r])
    asm.append(' .balign 4\n%s: .long %s'%(sym,','.join(o)))
for q in cv:
    s=q['sec']; binf('S%d_tab'%s,w(q['tab'])); binf('S%d_til'%s,w([gid.setdefault(q['tiles'][_i:_i+32],len(gid)) for _i in range(0,len(q['tiles']),32)])); binf('S%d_ref'%s,w(np.where(q['ref']<0,-1,q['ref']*2))); filas('S%d_lut'%s,q['lut']); binf('S%d_lin'%s,q['lin'].tobytes()); filas('S%d_lutb'%s,q['lutb']); binf('S%d_linb'%s,(q['linb']|(4 if s==17 else 0)).tobytes())
    st.append(' .long '+','.join('S%d_%s'%(s,x) for x in('tab','til','ref','lut','lin','lutb','linb'))+',0')
assert len(gid)<65536; binf('T_TLS',b''.join(gid))
yt=lambda box:w([(-1&0xffff) if y>271 or (not box and 41<y<72) else y+112 if box else y+112|0x8000 if y<=41 else y+112-32 for y in range(1024)])   # bit 15: zona del marcador, solo pasa el objeto del recuadro
binf('T_YT0',yt(0)); binf('T_YT1',yt(1))
_lb={q['sec']:q['linb'] for q in cv}; _lb[25]=_lb[2]; binf('T_LNW',b''.join(w([(int(_lb[s][c])<<13)+1152 for c in range(16)]) for s in range(31)))
_ln={q['sec']:q['lin'] for q in cv}; _ln[25]=_ln[2]; binf('T_ATR',b''.join(w([0x8000|int(_ln[s][h&15])<<13|(h&0xc0)<<5 for h in range(256)]) for s in range(31)))
tx=cv[0]['txt']; assert len(tx[0])<=8192; binf('T_TXTT',tx[0]); binf('T_TXTM',w(tx[1])); asm.append(' .global T_TXTN\nT_TXTN: .long %d'%(len(tx[0])//2))
_c={q['sec']:q['comp'] for q in cv}
_a=[]   # colores translucidos: posicion*2 en CRAM, origen*2 en la paleta X68, color del fondo; fin con -1
for _s in(3,4,5):
    q=next(q for q in cv if q['sec']==_s); L_=[x for r,p in q['ag'][0] for x in(p*2,r*2,int(q['ag'][1]))]; assert len(q['ag'][0])<=10,q['ag']; _a+=(L_+[0xffff]*32)[:32]
binf('T_AGU',w(_a))
for q in cv: binf('T_LO%d'%q['sec'],q['lorb'].tobytes()) if q['sec'] in LOR else 0
_al=[' .balign 4\n .global T_ALT\nT_ALT: .long '+','.join('AL%d'%s for s in range(31))]
_aq={q['sec']:q['alt'] for q in cv}; _aq[25]=_aq[2]
for s in range(31):
    _al.append('AL%d:'%s)
    for _i,(c,k,l) in enumerate(_aq[s]): binf('AT%d_%d'%(s,_i),l.tobytes()) if s!=25 else 0; _al.append(' .long %d,0x%x,AT%d_%d'%(c,k,2 if s==25 else s,_i))
    _al.append(' .long -1')
asm.append('\n'.join(_al))
_ch=[]
for _s,_tg in((28,((23,2,0),(12,0,0))),(30,((23,2,0),(12,0,0))),(6,((22,26,31),(14,18,26))),(8,((31,31,31),(24,26,31)))):   # colores de las chispas: los dos rojos mas parecidos de la linea de sprites que mejor los tenga
    _q=next(q for q in cv if q['sec']==_s); _pl=_q['pal']; _pl=np.array([[int(v)>>6&31,int(v)>>11&31,int(v)>>1&31] for v in (_pl if _pl.max()>255 else _pl.astype(int))]); _b=[]
    for _l in(0,1):
        _d2=[[((_pl[r]-np.array(t))**2*np.array([1,2,1])).sum() if i and r>=0 else 1e9 for i,r in enumerate(_q['ref'][_l*16:_l*16+16])] for t in _tg]; _b.append((sum(min(d) for d in _d2),_l,[int(np.argmin(d)) for d in _d2]))
    _b=min(_b); print('chispas',_s,_b,[_pl[_q['ref'][_b[1]*16+i]] for i in _b[2]]); _ch+=[_b[1]]+[i<<12|i<<8 for i in _b[2]]
binf('T_CHI',w(_ch))
_q=next(q for q in cv if q['sec']==29); _rr=next(r for r in rec if r['sec']==29); _sp=_rr['shots'][1]; _d={}; _tb=np.zeros(4096,int)   # salon en llamas (22): todos los caracteres del fondo, fijos en VRAM
for e in _rr['bgn']:
    _p=_q['lutb'][e>>8][_sp[0x8000+(e&255)*32:][:32]].astype(np.uint8).tobytes()
    if any(_p): _tb[e]=_d.setdefault(_p,len(_d))+1|int(_q['linb'][e>>8])<<13
_lt,_lm=_q['comp']; assert 481+len(_lt)//32<=1408-len(_d),(len(_lt)//32,len(_d)); binf('T_LLT',_lt); asm.append(' .balign 8192'); binf('T_LLM',w(np.tile(_lm.reshape(3,12,16),(1,1,4)))); asm.append(' .global T_LLN\nT_LLN: .long %d'%(len(_lt)//32))
_n=len(_d); print('salon en llamas: caracteres',_n); _tb=np.where(_tb,_tb+(1408-_n-1),0); binf('T_B29',w(_tb)); binf('T_B29T',b''.join(_d)); asm.append(' .global T_B29N\nT_B29N: .long %d'%_n)
asm.append(' .balign 4\n .global T_LOR\nT_LOR: .long '+','.join('T_LO%d'%s for s in LOR))
for _s in(3,4): binf('T_CT%d'%_s,_c[_s][0].ljust(12288,b'\0')); binf('T_CM%d'%_s,w(_c[_s][1]))
binf('T_LUT',_c[15][0].ljust(2560,b'\0')); binf('T_LUS',b''.join(w([128+_c[15][2][1]-32+y*8,(0xF if y<8 else 0xD)<<8,(1328+y*8+x*(4 if y<8 else 2))|_c[15][1]<<13,128+_c[15][2][0]+x*8]) for y in(0,4,8) for x in(0,4)))
# jefe de la fase 6 (dragon de huesos): 9 poses de 32x32 tiles que el original guarda en 3 paginas de 16 colores
_m=next(np.asarray(o).astype(int)&0x7ff for q in cv if q['sec']==5 for k,o in q['mout'].items() if k[2]==('BLK2_S',49986)); _dp=[]
for _p in range(3):
    _f=_m[_p*4096:_p*4096+4096].reshape(16,16,4,4).transpose(0,2,1,3).reshape(64,64)
    for _y,_x in((0,32),(32,0),(32,32)):
        _q=_f[_y:_y+32,_x:_x+32]; _u=[int(i) for i in np.unique(_q) if any(_t[i*32:i*32+32])]; assert len(_u)<300; _n={v:i+1|3<<13 for i,v in enumerate(_u)}; _i=len(_dp)
        binf('T_DL%d'%_i,w(np.array(_u)*32)); binf('T_DM%d'%_i,w([_n.get(int(v),0) for v in _q.ravel()])); _dp.append(' .long T_DL%d,T_DM%d,%d'%(_i,_i,len(_u)))
asm.append(' .balign 4\n .global T_DRP\nT_DRP:\n'+'\n'.join(_dp)); print('dragon KB',len(_t)/1024)
_r=next(q['refj'] for q in cv if q['sec']==5)*2; binf('T_DRR',w(np.where(_r<0,-1,_r)))
# objetos girados por software: por postura, tiles, sprites y tramos de tiles que cambian respecto a lo que hay cargado
for _s,_n in((0,'arbol'),(3,'acido'),(13,'engg'),(13,'engp'),(15,'pue'),(19,'gui')):
    _P=next(q for q in cv if q['sec']==_s)['xob'][_n]; _o=[]; _mx=0; _un=None
    if _n=='engg': _a=[np.frombuffer(t,np.uint8).reshape(-1,32) for _,t in _P]; _un=(np.stack(_a)!=_a[0]).any((0,2))
    for _i,(_sp,_tl) in enumerate(_P):
        _nt=len(_tl)//32; _mx=max(_mx,_nt); _r=[_nt,0]
        if _un is not None:
            _k=np.nonzero(_un)[0]; _g=np.split(_k,np.nonzero(np.diff(_k)>1)[0]+1); _r=[v for g in _g for v in(len(g),int(g[0]))]; _b=b''.join(_tl[j*32:j*32+32] for j in _k)
            if _i==0: asm.append(' .balign 32'); binf('X_engb',_tl); print('corona: tiles',len(_k),'tramos',len(_g))
            _tl=_b
        asm.append(' .balign 32'); binf('X_%s%dt'%(_n,_i),_tl); binf('X_%s%dr'%(_n,_i),w(_r+[0,0])); binf('X_%s%ds'%(_n,_i),b''.join(w([y&0xffff,((sw-1)<<2|(sh_-1))<<8,l<<13|t,x&0xffff]) for x,y,sw,sh_,l,t in _sp))
        _o.append(' .long X_%s%dt,X_%s%dr,X_%s%ds,%d'%(_n,_i,_n,_i,_n,_i,len(_sp)))
    asm.append(' .balign 4\n .global X_%s,X_engb\nX_%s:\n%s'%(_n,_n,'\n'.join(_o))); assert _mx<={'arbol':120,'acido':60,'engg':188,'engp':64,'pue':64,'gui':67}[_n],(_n,_mx)
st.insert(26,st[3])
_im,_pa,_s0,_s1=pickle.load(open(R+'intro.pkl','rb')); _o=[]
for _n in('logo','velas','columnas','grupo','altar','rayo','castillo','title','end'): _q=_im[_n]; binf('I_%s_t'%_n,_q[1]); binf('I_%s_m'%_n,_q[2]); binf('I_%s_p'%_n,_q[3]); _o.append(' .long I_%s_t,I_%s_m,I_%s_p,%d'%(_n,_n,_n,_q[0]))
asm.append(' .balign 4\n .global T_IMG\nT_IMG:\n'+'\n'.join(_o)); binf('T_CAST',b''.join(w([(k-560)*60//55,len(c)]+[v for t,m_ in c for v in(t,m_)]) for k,c in _pa)+w([0xffff]))
binf('T_SEL',b''.join(w([v for t in q for v in t]) for q in(_s0,_s1)))
_x=open(R+'files1/DRA.X','rb').read(); _i=_x.find(b'MUSIC STOP')-1; assert _i>0 and _x[_i]==0xf0; binf('T_SND',_x[_i:_i+16*32])
_e=pickle.load(open(R+'end.pkl','rb')); binf('T_ENL',_e[3])
binf('T_ENG',b''.join(w([max(0,(k-700)*60//55)]+t) for k,t in _e[4])+w([5300]+[0]*416)); asm.append(' .global T_ENN\nT_ENN: .long %d'%(len(_e[4])))
asm+=[' .balign 4']+st
io={0x3b:'io_joy',0x4e:'io_two'}
vec=['0x1000000','_start']+['t_err']*62
vec[11]='t_line_f'; vec[30]='v_blank'; vec[28]='v_hbl'; vec[26]='v_rte'
for t,h in enumerate(['t_snd','t_zero','t_zero','t_snd3','t_zero','t_or','t_and','t_mov','t_8','t_9']): vec[32+t]=h
hdr='''SEGA MEGA DRIVE (C)HOMEB 2026.DEC'''
head=[' .section .vec,"ax"',' .include "engs.inc"',' .long '+','.join(vec)]
head+=[' .ascii "SEGA MEGA DRIVE "',' .ascii "(C)PORT 2026.DEC"',' .ascii "%-48s"'%'AKUMAJOU DRACULA X68K-MD',' .ascii "%-48s"'%'AKUMAJOU DRACULA X68K-MD',' .ascii "GM 00000000-00"',' .word 0',' .ascii "J               "',' .long 0,0x3FFFFF,0xFF0000,0xFFFFFF',' .byte 0x52,0x41,0xF8,0x20',' .long 0x200001,0x2001FF',' .ascii "%-52s"'%'',' .ascii "JUE             "',' .org 0x400',' .long '+','.join(io.get(i,'io_ret0') for i in range(256))]
open(R+'md/head.s','w').write('\n'.join(head)+'\n'); open(R+'md/data.s','w').write(' .section .data2,"a"\n'+'\n'.join(asm)+'\n')
open(R+'md/engs.inc','w').write(''.join(l.replace('#define ',' .equ ').replace(' ',' ',1).rstrip()+'\n' if 0 else ' .equ %s,%s\n'%tuple(l.split()[1:3]) for l in open(R+'md/eng.h') if l.startswith('#define'))+' .equ TEXT,0x10000\n .equ TVLEN,%d\n .global startsec\n'%len(tvb))
open(R+'md/start.s','w').write(' .text\n .global startsec\nstartsec: .word %d\n'%START)
open(R+'md/md.ld','w').write('SECTIONS{ .vec 0:{*(.vec)} .text 0x800:{*(.text*) *(.rodata*)} .dra 0x10000:{ . += 0x%x; } .data2 ALIGN(16):{*(.data2)} }\n ASSERT(SIZEOF(.text)<0xF800,"motor grande")\n'%((END+15)&~15))
def sh(c): 
    r=subprocess.run(c,shell=True,cwd=R+'md',capture_output=True,text=True)
    if r.returncode or r.stderr.strip(): print(r.stderr[-3000:]); 
    if r.returncode: sys.exit(1)
    return r.stdout
P='m68k-linux-gnu-'
sh(f'{P}gcc -m68000 -O2 -ffreestanding -fno-pic -fno-builtin -fomit-frame-pointer -fno-tree-loop-distribute-patterns -Wall -Wno-array-bounds -c eng.c -o eng.o')
import snd; snd.gen()
sh(f'{P}gcc -m68000 -O2 -ffreestanding -fno-pic -fno-builtin -fomit-frame-pointer -fno-store-merging -Wall -Wno-array-bounds -c sndc.c -o sndc.o')
for f in('eng','head','data','start','snd'): sh(f'{P}as -m68000 --register-prefix-optional {f}.s -o {f}_s.o')
sh(f'{P}ld -T md.ld -o eng.elf head_s.o start_s.o eng_s.o eng.o sndc.o data_s.o snd_s.o `{P}gcc -m68000 -print-libgcc-file-name`')
sh(f'{P}objcopy -O binary eng.elf eng.bin')
SYM={l.split()[2]:int(l.split()[0],16) for l in sh(f'{P}nm eng.elf').splitlines()}
rom=bytearray(open(R+'md/eng.bin','rb').read())
nh=patchhw()
for a,v in D.relv.items(): struct.pack_into('>I',img,a,reloc(v,a)&0xffffffff)
# neutraliza escrituras a vectores ($13c)
for a in (0x1b66,0x1a8e,0x1966): pass
def J(a,h,k='jmp'): struct.pack_into('>HI',img,a,0x4ef9 if k=='jmp' else 0x4eb9,SYM[h])
def W(a,*ws): struct.pack_into('>%dH'%len(ws),img,a,*ws)
def L(a,v): struct.pack_into('>I',img,a,v)
# lecturas directas del fichero cargado: paletas del mapa, trozo de mapa de la fase 16 y graficos de la 22
J(0xd1e,'h_dra'); L(0x1099e,SYM['T_MAPP']); L(0x109ce,SYM['T_MAPP']); L(0x109ae,SYM['T_MAPP']+2); L(0x109dc,SYM['T_MAPP']+2); L(0x12696,SYM['T_B6P'])
W(0x1fe7a,0x4bf9); W(0x1fe80,0x4df9); L(0x1fe88,0x10000+0x3d632); W(0x1fe8c,0x6000,0x28)
W(0x16370,10,10,10,10,10)   # la galeria de la fase 21 cambia de colores con el mes del reloj del X68000; aqui no hay reloj: siempre invierno
for a_,o_ in((0xd810,0),(0x1d604,0),(0x1d6de,0),(0x1d6f8,0x400),(0x1d71a,0xc00)): L(a_+2,0xFF9592+o_)   # dibujos que se copian del segundo bufer (19592): direccion propia, para no confundirla con la cola del primero
for a,h in ((0x3d632,'h_lze'),(0x39ba,'h_3850'),(0x31f4,'h_file'),(0x32ee,'h_save'),(0x239da,'h_map'),(0x3954,'h_3954'),(0x3850,'h_3850'),(0x3890,'h_3890'),(0x38b0,'h_38b0'),(0x38d2,'h_38d2'),(0x4376a,'h_clr2'),(0x43788,'h_clr0'),(0x437a6,'h_clr1'),
            (0x43694,'h_txt0'),(0x436d8,'h_txt4'),(0x2548,'h_char'),(0x25608,'h_build'),(0x224c,'h_rts'),(0x1e6cc,'h_rts'),(0x2860e,'h_cell'),(0x2852e,'h_blk'),(0x28ea2,'h_bgm'),(0x23b84,'h_clm7'),(0x23b8c,'h_clm5')): J(a,h)
for a in(0x3e808,0x3e86e,0x3eb88,0x3ec22,0x3ec88): W(a,0x4e75)
W(0x1a8dc,0x602c); W(0x1a910,0x33fc,3,0xff,0x2d34,0x4e75); W(0x1a6d8,0x604a)   # gotas de la fuente (fase 7): puntos sueltos en la GVRAM, con una lista de 16 KB que pisaba la RAM del motor y colgaba el juego; ahora sprites (c_xobj)
J(0x6018,'h_nieve'); W(0x6056,0x4e75)   # nieve de la jefa de la fase 9: lo mismo
J(0x175fe,'h_sala'); J(0x146ce,'h_fin1'); J(0x14746,'h_fin2'); J(0x14b6c,'h_fin3')   # puertas
J(0x130,'h_lat','jsr'); W(0x136,0x4e71)   # latido del bucle principal
W(0xdfa0,0x33fc,3,0xff,0x2d34,0x6000,0x56)   # chispas de la Muerte y de Dracula: las pintaba punto a punto en la GVRAM (puerto del VDP en la consola); ahora son sprites (c_xobj)
W(0x1a260,0x4e75)   # acido de la fase 4: lo dibujaba punto a punto en la GVRAM; ahora son sprites (c_xobj). Escribia fuera del cartucho y bloqueaba el juego
for a in(0x2822c,0x28352): J(a,'h_xl1','jsr'); W(a+6,0x4e71,0x4e71)
for a,h in((0x25722,'h_colA'),(0x257ae,'h_colA'),(0x25954,'h_colB'),(0x259b8,'h_colB')): J(a,h,'jsr'); W(a+6,0x4e71)
W(0x28e7a,0x4e48); W(0x28e18,0x4e48)
for a in(0x290f2,0x291c4,0x291da): assert struct.unpack_from('>H',img,a)[0]==0x3031; W(a,0x4e49)
W(0x183c,0x4e71,0x4e71,0x4e71); W(0x18ba,0x4e71,0x4e71,0x4e71) # los llama h_build
J(0x18c0,'h_post','jsr')
J(0x12f0a,'h_objs'); J(0x23f96,'h_col1'); W(0x24072,0x4e75); J(0x23d08,'h_col0'); W(0x23e88,0x4e75); J(0x1800e,'h_clr16')
W(0x21e72,0,0) # tabla de destinos en VRAM de texto (E0xxxx = espejo de la RAM en MD)
for a in(0x1862,0x1888): J(a,'h_pause','jsr'); W(a+6,0x4e71)
for a,h in((0x204ac,'vsA'),(0x2057a,'vsA'),(0xf6e,'vsA'),(0x50ee,'vsB'),(0x1a6a8,'vsB'),(0x43456,'vsC'),(0x41e52,'vsD'),(0x43e94,'vsD'),(0x185ac,'vcA'),(0x18616,'vcA'),(0x1864e,'vcA'),(0x18672,'vcA'),(0x19db0,'vcB')): J(a,'h_'+h,'jsr')
nr=0
for a in [x for x in I if 0x17600<=x<0x17900 or 0x1aa00<=x<0x1aa80]:
    q=struct.unpack_from('>HH',img,a)
    t={0x8376:5,0xc376:6,0x3d81:7}.get(q[0])
    if t and q[1]>>8==0x08: W(a,0x4e40+t); nr+=1
rom[TEXT:TEXT+END]=img
print('usado KB',len(rom)/1024)
rom+=bytes(-len(rom)%0x20000)
struct.pack_into('>I',rom,0x1a4,len(rom)-1)
s=int(np.frombuffer(bytes(rom[0x200:]),'>u2').astype(np.uint64).sum())&0xffff; struct.pack_into('>H',rom,0x18e,s)
open(O+'dracula_md.bin','wb').write(rom); pickle.dump(SYM,open(R+'sym.pkl','wb'))
print('hw',nh,'rmw',nr,'ROM KB',len(rom)//1024,'lze',len(keys),'mapas',len(ms))
