import sys,os,struct
d=open(sys.argv[1],'rb').read(); out=sys.argv[2]
print('type',d[0],'track map set:',sum(1 for b in d[1:0xab] if b),'len',len(d)-256)
d=d[256:]
S=1024; print('boot',d[:32].hex())
fat=d[S:3*S]
def nxt(c):
    v=fat[c*3//2]|fat[c*3//2+1]<<8
    return v>>4 if c&1 else v&0xfff
def rd(c):
    o=b''
    while 2<=c<0xff0:
        a=(11+c-2)*S; o+=d[a:a+S]; c=nxt(c)
    return o
def walk(b,p):
    for i in range(0,len(b),32):
        e=b[i:i+32]
        if e[0]==0: break
        dele=e[0]==0xe5
        n=(e[:8]+e[12:22]).split(b'\0')[0].decode('latin1').strip(); x=e[8:11].decode('latin1').strip()
        c,s=struct.unpack('<HI',e[26:32]); nm=n+('.'+x if x else '')
        print('DEL' if dele else '   ',p+nm,hex(e[11]),'clu',c,s)
        if dele or n in('.','..') or e[11]&8: continue
        q=os.path.join(out,(p+nm).replace('/','_'))
        if e[11]&0x10: walk(rd(c),p+nm+'/')
        else: open(q,'wb').write(rd(c)[:s])
walk(d[5*S:11*S],'')
