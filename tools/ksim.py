# ejecuta KMDRV aislado en Musashi (tick a tick) y registra las escrituras OPM
import sys,struct,re;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
import kd
BASE=0x100000; SND=0x120000
def build():
    b=bytearray(kd.img)
    for a in kd.R: struct.pack_into('>I',b,a,struct.unpack_from('>I',b,a)[0]+BASE)
    # escrituras FM: jmp a rutina que registra en 0xE90001/3 via emu -> buffer en RAM
    LOGP=0x180000 # puntero en 0x180000, datos desde 0x180010
    r1=[0x48e7,0x0040,0x2279,0x0018,0x0000,0x12c1,0x12c2,0x23c9,0x0018,0x0000,0x4cdf,0x0200,0x4e75]  # d1,d2
    r2=[0x3f02,0x1419,0x4eb9,(BASE+0x5a000)>>16,(BASE+0x5a000)&0xffff,0x341f,0x4e75]
    p=lambda a,w:struct.pack_into('>%dH'%len(w),b,a,*w)
    b+=bytes(0x5b000-len(b)); p(0x5a000,r1); p(0x5a100,r2)
    for a in(0x5354,0x5376,0x53e0): p(a,[0x4ef9,(BASE+0x5a000)>>16,(BASE+0x5a000)&0xffff])
    for a in(0x539a,0x53bc): p(a,[0x4ef9,(BASE+0x5a100)>>16,(BASE+0x5a100)&0xffff])
    p(0x2d46,[0x4e75]); p(0x240a,[0x6000,0x25ec-0x240c]); p(0x290c,[0x23c9,(BASE+0x1764)>>16,(BASE+0x1764)&0xffff,0x6000,0x29f8-0x2914])
    f=bytearray(); o={}
    for n,v in(('ADPCM_BG',0x171c),('ADPCM_SE',0x1720),('SOUND_BG',0x1728),('SOUND_SE',0x172c),('TABLE_BG',0x1730),('VOICE_SE',0x1738),('VOICE_BG',0x175c)):
        o[n]=len(f); struct.pack_into('>I',b,v,SND+len(f)); f+=open(R+'files1/%s.DAT'%n,'rb').read(); f+=bytes(-len(f)%4)
    y=open(R+'files1/YUSEN_TB.DAT','rb').read(); b[0x1c14:0x1c14+len(y)]=y
    b[0x16f8]=1; b[0x16fa]=0
    return b,f
class K:
    def __init__(s):
        s.x=X(0); C.c_int.in_dll(s.x.l,'unk').value=1000; b,f=build(); r=s.x.ram; r[BASE:BASE+len(b)]=np.frombuffer(bytes(b),np.uint8); r[SND:SND+len(f)]=np.frombuffer(bytes(f),np.uint8)
        s.r=r; s.l=s.x.l
        for i in range(4): r[0x1fff00+i]=0
        s.call(0x2210)
    def call(s,a,d0=0):
        r=s.r; pc=0x170000; w=[0x203c,0,d0,0x4eb9,(BASE+a)>>16,(BASE+a)&0xffff,0x60fe]
        for i,v in enumerate(w): r[pc+i*2]=v>>8; r[pc+i*2+1]=v&255
        r[0x180000:0x180004]=[0,0x18,0,0x10]
        l=s.l; l.m68k_set_reg(17,0x2700); l.m68k_set_reg(15,0x17ff00); l.m68k_set_reg(16,pc)
        for _ in range(400):
            l.m68k_execute(2000)
            if l.m68k_get_reg(0,16)==pc+12: break
        else: raise Exception('no vuelve %x'%l.m68k_get_reg(0,16))
        e=int.from_bytes(bytes(r[0x180000:0x180004]),'big'); d=bytes(r[0x180010:e]); return [(d[i],d[i+1]) for i in range(0,len(d),2)]
if __name__=='__main__':
    k=K(); r0=k.r[BASE:BASE+0x5956].copy(); wr=np.zeros(0x5956,bool)
    for s in ([int(v,16) for v in sys.argv[1:]] or range(0xb0,0xc7)):
        k.call(0x1976,0xf0); k.call(0x23ec); k.call(0x1976,s); on=[0]*8; ks=set(); act=np.zeros(8); mx=0; seq=0; regs={}; hist=np.zeros(9); ad=0; nw=0
        for t in range(244*25):
            for a,v in k.call(0x23ec):
                nw+=1; regs[a]=v
                if a==8:
                    c=v&7
                    if v&0x78: on[c]=1; act[c]+=1
                    else: on[c]=0
            hist[sum(on)]+=1
            q=k.r[BASE+0x1764:BASE+0x1768]
            if q.any(): ad+=1; q[:]=0
        wr|=k.r[BASE:BASE+0x5956]!=r0
        print(hex(s),'notas/canal',act.astype(int).tolist(),'simult',(hist/hist.sum()*100).astype(int).tolist(),'adpcm',ad,'esc/s',nw//25,'lfo',{hex(a):hex(regs[a]) for a in(1,0xf,0x18,0x19,0x1b) if a in regs})
    i=np.nonzero(wr)[0]; print('ram',hex(i[0]),hex(i[-1]),[hex(int(v)) for v in i if not(0x7e4<=v<0x1342 or 0x16f4<=v<0x1776)][:20])
