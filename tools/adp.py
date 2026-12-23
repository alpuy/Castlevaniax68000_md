# MSM6258 -> PCM 8 bits a 10653 Hz
import numpy as np,struct
R=(__import__('os').environ['DRA_ROOT']+'/files1/'); RATE=3579545/336
ST=[int(16*(1.1**i)) for i in range(49)]; IDX=[-1,-1,-1,-1,2,4,6,8]
def dec(b):
    s=0;i=0;o=np.empty(len(b)*2)
    for k,c in enumerate(b):
        for j,n in enumerate((c&15,c>>4)):
            t=ST[i]; d=t>>3
            if n&1:d+=t>>2
            if n&2:d+=t>>1
            if n&4:d+=t
            s=max(-2048,min(2047,s-d if n&8 else s+d)); i=max(0,min(48,i+IDX[n&7])); o[k*2+j]=s
    return o
def table(name):
    d=open(R+name,'rb').read(); n=struct.unpack_from('>I',d,0)[0]//4; return d,[struct.unpack_from('>I',d,i*4)[0] for i in range(n)]
def pcm(d,off,rate):
    ln=struct.unpack_from('>I',d,off)[0] if off+4<=len(d) else 0; ln=min(ln,65535,len(d)-off-4)
    if ln<16: return b'\x80'*32
    x=dec(d[off+4:off+4+ln]); m=int(len(x)*RATE/rate); 
    if rate>RATE:
        k=np.array([.25,.5,.25]); x=np.convolve(x,k,'same')
    y=np.interp(np.arange(m)*rate/RATE,np.arange(len(x)),x); y-=np.linspace(y[:8].mean(),y[-8:].mean(),m)*0
    f=min(200,m); y[-f:]*=np.linspace(1,0,f)
    v=np.clip(np.round(y/2048*127*.9),-127,127); return (v+128).astype(np.uint8).tobytes()
