import sys,os,glob
def unlze(d,p=0):
    o=bytearray(); fl=0;n=0
    def bit():
        nonlocal fl,n,p
        if n==0: fl=d[p];p+=1;n=8
        n-=1; return fl>>n&1
    while True:
        if not bit(): o.append(d[p]);p+=1;continue
        if bit():
            l=(bit()<<1|bit())+2; off=d[p]-256;p+=1
        else:
            w=d[p]<<8|d[p+1];p+=2; off=(w>>3)-8192; l=w&7
            if l: l+=2
            else:
                l=d[p];p+=1
                if l==0: return bytes(o),p
                l+=1
        if len(o)+off<0: raise ValueError('bad offset at %x out %x'%(p,len(o)))
        for _ in range(l): o.append(o[off])
if __name__=='__main__':
    for f in sorted(glob.glob(sys.argv[1]+'/*.DAT')):
        d=open(f,'rb').read(); p=0;k=0;r=[]
        while p<len(d):
            try: o,q=unlze(d,p)
            except Exception as e: r.append('ERR@%x %s'%(p,e));break
            open('%s/%s_%02d.bin'%(sys.argv[2],os.path.basename(f)[:-4],k),'wb').write(o)
            r.append('%x->%x'%(p,len(o))); k+=1;p=q+(q&1)
        print(os.path.basename(f),hex(len(d)),r)
