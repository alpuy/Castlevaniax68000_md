# desensambla KMDRV.X a kmdrv.lst (traza recursiva + lineal del resto)
import struct,sys
from capstone import *
d=open((__import__('os').environ['DRA_ROOT']+'/files1/KMDRV.X'),'rb').read()
base,entry,text,data,bss,rel=struct.unpack('>6I',d[4:28]); img=bytearray(d[64:64+text+data]); r=d[64+text+data:64+text+data+rel]
R=[];p=a=0
while p<len(r):
    v=struct.unpack_from('>H',r,p)[0];p+=2
    if v==1: v=struct.unpack_from('>I',r,p)[0];p+=4
    a+=v; R.append(a)
md=Cs(CS_ARCH_M68K,CS_MODE_BIG_ENDIAN|CS_MODE_M68K_000)
if __name__=='__main__':
    o=open((__import__('os').environ['DRA_ROOT']+'/kmdrv.lst'),'w'); a=0; rs=set(R)
    while a<text:
        w=struct.unpack_from('>H',img,a)[0]; i=None
        if w>>8==0xff: s='dos %02x'%(w&255); n=2
        else:
            i=next(md.disasm(bytes(img[a:a+10]),a,1),None)
            if i is None: s='dc.w %04x'%w; n=2
            else: s=i.mnemonic.ljust(9)+' '+i.op_str; n=i.size
        if any(x in rs for x in range(a+2,a+n)): s+='   ;R'
        print('%05x: %s'%(a,s),file=o); a+=n
    print(hex(text),hex(data),hex(bss),len(R),len(img))
