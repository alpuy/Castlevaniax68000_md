import ctypes as C,numpy as np,os
from PIL import Image
R=(__import__('os').environ['DRA_ROOT']+'/')
class X:
    LOAD=0x20000; BSS=0x20000+0x4664a
    def __init__(s,log=1):
        import shutil,tempfile
        t=tempfile.mktemp('.so'); shutil.copy(R+'emu/x68.so',t); s.l=C.CDLL(t); os.unlink(t)
        C.c_int.in_dll(s.l,'logl').value=log
        s.l.x68_init((R+'files1/DRA.X').encode(),(R+'files1').encode(),(R+'files').encode())
        s.ram=np.ctypeslib.as_array((C.c_uint8*0x200000).in_dll(s.l,'ram')); s.fb=np.ctypeslib.as_array((C.c_uint32*65536).in_dll(s.l,'fb'))
        s.joy=C.c_uint16.in_dll(s.l,'joy'); s.keys=np.ctypeslib.as_array((C.c_uint8*16).in_dll(s.l,'keyb')); s.n=0
    def arr(s,name,n,t=C.c_uint8): return np.ctypeslib.as_array((t*n).in_dll(s.l,name))
    def run(s,n=1,joy=0xff):
        s.joy.value=joy
        for _ in range(n): s.l.x68_frame(); s.n+=1
    def img(s):
        f=s.fb.reshape(256,256); return np.stack([f>>16&255,f>>8&255,f&255],2).astype(np.uint8)
    def w(s,a): a+=s.BSS; return int(s.ram[a])<<8|int(s.ram[a+1])
    def pw(s,a,v): a+=s.BSS; s.ram[a]=v>>8&255; s.ram[a+1]=v&255
def sheet(ims,cols,out):
    h,w=ims[0].shape[:2]; r=(len(ims)+cols-1)//cols; o=np.zeros((r*h,cols*w,3),np.uint8)
    for i,m in enumerate(ims): o[i//cols*h:i//cols*h+h,i%cols*w:i%cols*w+w]=m
    Image.fromarray(o).save(out)
def tap(x,b,n=6,w=12): x.run(n,0xff&~b); x.run(w)
def tomenu(x):
    x.run(900)
    for k in range(4): tap(x,0x20,8,52)
    x.run(120)
def tostage(x):
    tomenu(x); tap(x,0x20); tap(x,0x20,w=40)
    for k in range(10): tap(x,0x20,w=20)
    x.run(30)
    for k in range(3): tap(x,1,w=20)
def start(x):
    tostage(x); tap(x,0x20,w=60); tap(x,0x20,w=30)
