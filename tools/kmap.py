# elige por cancion que 3 canales OPM (de 0..5) van a PSG
import sys;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from ksim import *
from multiprocessing import Pool
CAR={0:[3],1:[3],2:[3],3:[3],4:[2,3],5:[1,2,3],6:[1,2,3],7:[0,1,2,3]}
IDX=[0,1,2,3,3,4,5,6,6,7,8,9,9,10,11,12]
def go(s):
    k=K(); k.call(0x1976,s); sh=np.zeros(256,int); on=[0]*8; age=[0]*8; E=np.zeros(8);T=np.zeros(8);N=np.zeros(8);LO=np.zeros(8);FBN=np.zeros(8); dt2=0
    for t in range(244*50):
        for a,v in k.call(0x23ec):
            sh[a]=v
            if a==8:
                c=v&7; n=bool(v&0x78)
                if n and not on[c]: age[c]=0
                on[c]=n
            if a>=0xc0 and a<0xe0 and v>>6: dt2+=1
        if t%8: continue
        P=[];L=[]
        for c in range(8):
            cc=sh[0x28+c]; P.append((cc>>4)*12+IDX[cc&15]+sh[0x30+c]/256.)
            con=sh[0x20+c]&7; att=min(sh[0x60+c+8*o] for o in CAR[con])*.75; d2=sh[0xc0+c+24]&31; age[c]+=1
            att+=min(60,age[c]*8/244*.44*2**(d2/2)) if d2 else 0
            L.append(10**(-att/20) if on[c] and (sh[0x20+c]>>6) else 0)
        for c in range(8):
            if not L[c]: continue
            red=0
            for o in range(8):
                if o!=c and L[o]: 
                    d=abs(P[o]-P[c]); 
                    if d<.4: red=max(red,.85)
                    elif abs(d-12)<.4: red=max(red,.5)
            E[c]+=L[c]*(1-red); T[c]+=1; LO[c]+=P[c]<33; N[c]+=1
    cost=E*(1+3*LO/np.maximum(N,1)); o=sorted(range(6),key=lambda c:cost[c]); psg=sorted(o[:3]); m=[0]*8; f=0;p=0
    for c in range(8):
        if c in psg: m[c]=8+p;p+=1
        else: m[c]=f;f+=1
    return s,m,cost.astype(int).tolist(),dt2
if __name__=='__main__':
    with Pool(4) as p: r=p.map(go,range(0xb0,0xc7),1)
    for s,m,c,d in r: print(hex(s),m,c,'dt2',d)
    pickle_=__import__('pickle'); pickle_.dump([m for s,m,c,d in r],open(R+'snd/kmap.pkl','wb'))
