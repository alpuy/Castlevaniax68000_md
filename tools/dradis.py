# Carga DRA.X (formato HU), aplica relocs a base 0 y traza codigo recursivamente
import struct,sys,collections,pickle
from capstone import *
d=open((__import__('os').environ['DRA_ROOT']+'/files1/DRA.X'),'rb').read()
base,entry,text,data,bss,rel=struct.unpack('>6I',d[4:28])
img=bytearray(d[64:64+text+data]); r=d[64+text+data:64+text+data+rel]
relocs=[];p=0;a=0
while p<len(r):
    v=struct.unpack_from('>H',r,p)[0];p+=2
    if v==1: v=struct.unpack_from('>I',r,p)[0];p+=4
    a+=v; relocs.append(a)
print('base %x entry %x text %x data %x bss %x relocs %d'%(base,entry,text,data,bss,len(relocs)))
END=text+data
md=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_000)
relv={a:struct.unpack_from('>I',img,a)[0] for a in relocs}
ins={}
def trace(q):
    q=list(q)
    while q:
        a=q.pop()
        while 0<=a<text and a not in ins and not a&1:
            w=struct.unpack_from('>H',img,a)[0]
            if w>>8==0xff: ins[a]=(2,'dos','%02x'%(w&255)); a+=2
            else:
                i=next(md.disasm(bytes(img[a:a+10]),a,1),None)
                if i is None or i.mnemonic.startswith('dc'): ins[a]=(2,'BAD','%04x'%w); break
                m=i.mnemonic;o=i.op_str; ins[a]=(i.size,m,o); n=a+i.size
                b=m.split('.')[0]
                t=None
                if (w&0xf000)==0x6000 or (w&0xf0f8)==0x50c8: 
                    t=int(o.split('$')[-1],16)
                elif w in(0x4eb9,0x4ef9): t=struct.unpack_from('>I',img,a+2)[0]
                elif w in(0x4eba,0x4efa): t=a+2+struct.unpack_from('>h',img,a+2)[0]
                if t is not None: q.append(t)
                if (w>>8)==0x60 or w in(0x4e75,0x4e73,0x4e77) or (w&0xffc0)==0x4ec0: break
                a=n
if __name__=='__main__':
    trace([entry-base])
    print('traced from entry',len(ins),sum(v[0] for v in ins.values()))
    # semillas: relocs a texto cargadas por lea/move.l #/pea dentro de datos
    print('reloc target: text %d bss %d'%(sum(v<text for v in relv.values()),sum(v>=END for v in relv.values())))
    c=collections.Counter()
    for a,v in relv.items():
        c[(v-END)//0x1000 if v>=END else -1]+=1
    print(sorted(c.items()))
    # hardware
    h=collections.Counter()
    for a,(s,m,o) in ins.items():
        import re
        for x in re.findall(r'\$([0-9a-f]{5,8})',o):
            v=int(x,16)
            if 0xc00000<=v<0x1000000: h[v&0xfffff0]+=1
    print(sorted((hex(k),v) for k,v in h.items()))
    print(collections.Counter(o for s,m,o in ins.values() if m=='dos'), 'trap',collections.Counter(o for s,m,o in ins.values() if m=='trap'))
    pickle.dump((bytes(img),ins,relv,text,data,bss),open((__import__('os').environ['DRA_ROOT']+'/dra.pkl'),'wb'))
