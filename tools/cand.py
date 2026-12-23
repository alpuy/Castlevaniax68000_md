import sys,struct,pickle,re
sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
import dradis as D
I=pickle.load(open((__import__('os').environ['DRA_ROOT']+'/ins.pkl'),'rb'))
def isaddr(v): return 0xc00000<=v<0xe83000 or 0xe88000<=v<0xe8c000 or 0xeb0000<=v<0xec0000
def cands():
    """offsets de longs con direcciones de hardware: (off,valor,fiable,texto)"""
    own={}
    for a,(s,m,o) in I.items():
        for k in range(a+2,a+s-2,2): own.setdefault(k,(a,s,m,o))
    out=[]
    for i in range(0,D.END-3,2):
        v=struct.unpack_from('>I',D.img,i)[0]
        if not isaddr(v) or any(k in D.relv for k in (i-2,i,i+2)): continue
        if i in own:
            a,s,m,o=own[i]
            ok='$%x'%v in o; imm='#$%x'%v in o
            out.append((i,v,ok,'%x %s %s'%(a,m,o)))
        elif i in I or i+2 in I: continue
        else:
            w=[struct.unpack_from('>H',D.img,i-k)[0] if i>=k else 0 for k in (2,4,6)]
            i0=None
            for back in (2,4,6):
                q=next(D.md.disasm(bytes(D.img[i-back:i+10]),i-back,1),None) if i>=back else None
                if q and '$%x'%v in q.op_str and not q.mnemonic.startswith('dc'): i0=q
            out.append((i,v,i0 is not None,'?? '+('%x %s %s'%(i0.address,i0.mnemonic,i0.op_str) if i0 else '')))
    return out
if __name__=='__main__':
    c=cands(); print(len(c),sum(x[2] for x in c))
    for i,v,ok,t in c:
        m=t.split(' ')
        if not ok or (('#$' in t) and not re.search(r'(lea|movea|cmpa|adda|suba)',t) and '#$%x'%v in t): print('%x:%x %s %s'%(i,v,'ok' if ok else 'NO',t))
