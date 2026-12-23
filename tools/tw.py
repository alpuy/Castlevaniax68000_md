import sys,pickle,re,struct,numpy as np;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
import dradis as D
rec=pickle.load(open((__import__('os').environ['DRA_ROOT']+'/rec.pkl'),'rb'))
w=np.stack([q['textw'] for q in rec]).any(0); a=np.nonzero(w)[0]; print('runtime',[hex(x) for x in a])
pc=np.stack([q['pc'] for q in rec]).any(0); seeds=[int(x)*2 for x in np.nonzero(pc)[0] if x*2<D.text]
D.trace(seeds); print('traced',len(D.ins),'bytes',sum(v[0] for v in D.ins.values()))
# tablas de saltos y punteros
def looks(a,n=14):
    q=a;k=0
    while k<n:
        if q in D.ins and D.ins[q][1]!='BAD': return True
        if q>=D.text: return False
        W=struct.unpack_from('>H',D.img,q)[0]
        i=next(D.md.disasm(bytes(D.img[q:q+10]),q,1),None)
        if i is None or i.mnemonic.startswith('dc') or W==0 or W in(0xffff,) or W>>12 in(10,15): return False
        if i.mnemonic.startswith('ori.b') : return False
        q+=i.size;k+=1
        if W in(0x4e75,0x4e73) or W>>8==0x60 or (W&0xffc0)==0x4ec0: return k>1
    return True
for _ in range(4):
    n=len(D.ins); D.trace([v for v in D.relv.values() if v<D.text and not v&1 and v not in D.ins and looks(v)]); print(len(D.ins))
    if len(D.ins)==n: break
st={}
for a,(s,m,o) in D.ins.items():
    b=m.split('.')[0]; parts=o.split(', ')
    if not parts: continue
    last=parts[-1]; r=re.fullmatch(r'\$([0-9a-f]+)\.l',last)
    if r and b not in('jsr','jmp','lea','pea','tst','cmp','cmpi','btst','cmpa','adda','suba','movea','add','sub') or (r and b in('add','sub') and parts[0].startswith('d')):
        v=int(r.group(1),16)
        if v<D.END and any(x in D.relv for x in range(a,a+s,2)): 
            if last.startswith('$') and not (b in('move',) and len(parts)==1): st.setdefault(v,[]).append(a)
print('static',{hex(k):[hex(x) for x in v[:3]] for k,v in sorted(st.items())})
pickle.dump(D.ins,open((__import__('os').environ['DRA_ROOT']+'/ins.pkl'),'wb'))
