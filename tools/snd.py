# genera md/snd.s: KMDRV reubicado (codigo en ROM, estado en RAM), tablas OPM->OPN/PSG, muestras PCM y Z80
import sys,struct,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
import kd,adp
R=(__import__('os').environ['DRA_ROOT']+'/')
KB=0xFFEC00-0x7e4-0x140       # B_7e4+0x140 -> FFEC00
KV=0xFFF620-0x16f4
def ram(v): return KB+v if 0x7e4<=v<0x1342 else KV+v if 0x16f4<=v<0x1776 else None
def gen():
    b=bytearray(kd.img[:0x58d6]); y=open(adp.R+'YUSEN_TB.DAT','rb').read(); b[0x1c14:0x1c14+len(y)]=y
    W=lambda a,*w:struct.pack_into('>%dH'%len(w),b,a,*w); sub={}   # offset -> expresion .long
    for a in kd.R:
        if a+4>len(b): continue
        v=struct.unpack_from('>I',b,a)[0]; r=ram(v); sub[a]='0x%X'%r if r else 'KMD+0x%x'%v
    # referencias (pc) al estado -> absoluta corta
    n=0
    for l in open(R+'kmdrv.lst'):
        a=int(l[:5],16); s=l[7:]
        if '(pc)' in s and 0x1950<=a<0x5702:
            t=int(s.split('$')[1].split('(')[0],16); w=struct.unpack_from('>Hh',b,a)
            if ram(t) and a+2+w[1]==t: W(a,(w[0]&~0x3f)|0x38,ram(t)&0xffff); n+=1
    # constantes de hardware -> espacio ROM (escrituras inocuas)
    hw=0
    for a in range(0x1950,0x5702,2):
        v=struct.unpack_from('>I',b,a)[0]
        if a not in sub and (v>>16 in(0xe8,0xe9,0xea,0xe0,0xe2) and v>>8 in(0xe840,0xe920,0xe9a0,0xe880,0xe0ff,0xeafa,0xe900,0xe280)): 
            struct.pack_into('>I',b,a,0x38000000//256|v&0xffff); hw+=1
    for a in range(0x1950,0x5702,2):
        if a not in sub and struct.unpack_from('>HI',b,a)==(0x4a39,0xcbc): sub[a+2]='K_ZERO'   # $cbc: tipo de CPU del IOCS
    def J(a,sym,op=0x4ef9,pad=0):
        W(a,op); sub[a+2]=sym
        for x in range(a+2,a+6): 
            if x!=a+2: sub.pop(x,None)
        for i in range(pad): W(a+6+2*i,0x4e71)
    for a in(0x5354,0x5376,0x53e0): J(a,'h_fm')
    for a in(0x539a,0x53bc): J(a,'h_fm2')
    W(0x2d46,0x4e75); W(0x240a,0x6000,0x25ec-0x240c); 
    W(0x290c,0x23c9); sub[0x290e]='0x%X'%ram(0x1764)
    for x in range(0x2911,0x2922): sub.pop(x,None)
    W(0x2912,0x13fc,1); sub[0x2916]='0x%X'%ram(0x16f6); W(0x291a,0x6000,0x29f8-0x291c)
    assert b[0x25f8:0x25fe].hex()=='41ea06e07e02'; W(0x25fa,0x960,0x7e06); W(0x2842,0x4e75)   # pistas SE sin uso y bucle vacio
    J(0x1f14,'h_song',0x4eb9,1); J(0x29fe,'h_trk')
    for a in(0x2c7e,0x2c82,0x2226,0x2292,0x228e): W(a,0x4e71,0x4e71)
    W(0x2220,0x4e71,0x4e71,0x4e71) if b[0x2220:0x2226]==kd.img[0x2220:0x2226] else 0
    W(0x2226,0x4e71,0x4e71,0x4e71)
    W(0x22d8,0x6000,0x22e2-0x22da)   # sin IOCS
    o=[' .section .data2,"a"',' .balign 4',' .global KMD',' .equ KB2,0x%X'%(KB+0x7e4),' .global KB2','K_ZERO: .long 0','KMD:']; p=0
    for a in sorted(sub):
        if a>=len(b): continue
        o.append(' .byte '+','.join(map(str,b[p:a]))) if a>p else 0; o.append(' .long '+sub[a]); p=a+4
    o.append(' .byte '+','.join(map(str,b[p:])))
    # muestras
    pcm=bytearray(); 
    def smp(d): 
        off=len(pcm); pcm.extend(d); pcm.extend(bytes([128])*(len(d)&1)); return off,len(d)
    def bank(name,sel):
        d,t=adp.table(name+'.DAT'); c={}; o.append(' .balign 4\nAD_%s:'%name); 
        for i,v in enumerate(t): o.append(' .long L_%s_%d-AD_%s'%(name,i,name))
        for i,v in enumerate(t):
            o.append('L_%s_%d:'%(name,i))
            for rate,k in((15625,'A'),(7812.5,'B')):
                if k in sel(i):
                    q=c.get((v,k)) or smp(adp.pcm(d,v,rate)); c[(v,k)]=q; o.append(' .long PCM+%d,%d'%q)
                else: o.append(' .long 0,0')
    bank('ADPCM_BG',lambda i:'A'); bank('ADPCM_SE',lambda i:'AB' if i==2 else 'B')
    for n in('01','04','05','06','08'): bank('ADPCM_'+n,lambda i:'A')
    for n in('SOUND_BG','SOUND_SE','TABLE_BG','VOICE_SE','VOICE_BG'): o.append(' .balign 4\n%s: .incbin "%sfiles1/%s.DAT"'%(n,R,n))
    o.append(' .balign 4\n .global KINIT\nKINIT:')
    ini=[(0x171c,'AD_ADPCM_BG'),(0x1720,'AD_ADPCM_SE'),(0x1724,'AD_ADPCM_01'),(0x1728,'SOUND_BG'),(0x172c,'SOUND_SE'),(0x1730,'TABLE_BG'),(0x1738,'VOICE_SE'),(0x175c,'VOICE_BG')]
    for i,n in enumerate(('01','01','01','04','05','06','06','08')): ini.append((0x173c+4*i,'AD_ADPCM_'+n))
    for v,s in ini: o.append(' .long 0x%X,%s'%(ram(v),s))
    o.append(' .long 0')
    # tablas de tono
    fn=[]; pt=[]
    for i in range(768):
        f=440*2**((i/64-8)/12)*4e6/3579545; x=f*144*2**20/7670453/8; fn.append(round(x)); pt.append(min(65535,round(3579545/32/f*16)))
    for n,t in(('T_FN',fn),('T_PT',pt)): o.append(' .balign 2\n .global %s\n%s: .word '%(n,n)+','.join(map(str,t)))
    m=pickle.load(open(R+'snd/kmap.pkl','rb')); o.append(' .global T_CHM\nT_CHM: .byte '+','.join(str(v) for q in m for v in q)+'\n .balign 2')
    z=open(R+'snd/z80.bin','rb').read(); o.append(' .global T_Z80,T_Z80E\nT_Z80: .incbin "%ssnd/z80.bin"\nT_Z80E: .balign 4'%R)
    open(R+'snd/pcm.bin','wb').write(pcm); o.append(' .global PCM\nPCM: .incbin "%ssnd/pcm.bin"\n .balign 4'%R)
    eq=dict(K_NOTE=0x1964); 
    for k,v in dict(KT_LOCK=0x176e,KT_ADP=0x1764,KT_R=0x16f6,KT_8=0x16f8).items(): o.insert(1,' .global %s\n .equ %s,0x%X'%(k,k,ram(v)))
    for k,v in dict(K_TRAP=0x1952,K_TRAP3=0x2152,K_INIT=0x2210,K_TICK=0x23ec,K_207A=0x207a).items(): o.append(' .global %s\n .equ %s,KMD+0x%x'%(k,k,v))
    open(R+'md/snd.s','w').write('\n'.join(o)+'\n'); print('snd: pc->ram',n,'hw',hw,'pcm KB',len(pcm)//1024)
if __name__=='__main__': gen()
