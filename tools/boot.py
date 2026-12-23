import sys,pickle;sys.path.insert(0,(__import__('os').environ['DRA_ROOT']+'/tools'))
from x68 import *
x=X(0);x.run(560);B=x.BSS
pickle.dump(dict(vars=bytes(x.ram[B:B+0x2c74]),stat=bytes(x.ram[B+0x25d92:B+0x42f24]),text=bytes(x.ram[0x20000:0x20000+0x46650]),tv=bytes(x.arr('tv',0x80000)),spr=bytes(x.arr('spr',0x10000))),open(R+'boot.pkl','wb'))
