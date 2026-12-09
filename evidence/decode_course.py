import os, sys, json
COURSES = '/Users/schala/Downloads/MacSki/MacSki Courses'
class R:
    def __init__(self, data): self.d=data; self.i=0; self.acc=0x7011
    def c(self):
        if self.i >= len(self.d): raise EOFError
        b=self.d[self.i]; self.i+=1; return b
    def int(self):
        hi=self.c(); lo=self.c(); hi^=0xba; lo^=0xba
        v=(hi<<8)|lo
        if v>=0x8000: v-=0x10000
        self.acc ^= (hi<<8)|lo
        return v
    def uint(self): return self.int() & 0xffff
    def check(self): return (self.c()<<8)|self.c()
    def chars(self):
        out=bytearray()
        while True:
            b=self.c()^0x5b
            if b==0 or len(out)>254: break
            self.acc ^= (b | 0xFF00) & 0xFFFF if b >= 0x80 else b
            out.append(b)
        return out.decode('mac_roman')

def decode(path, verbose=True):
    data = open(path,'rb').read()
    r = R(data)
    out = {}
    out['magic'] = r.int()
    out['fields'] = []
    for k in range(4):
        out['fields'].append(r.chars())
    out['ints5'] = [r.int() for _ in range(5)]
    out['long'] = (r.uint()<<16)|r.uint()
    out['six'] = [r.int() for _ in range(6)]
    cnt = r.int()
    out['count'] = cnt
    objs=[]
    if 0 <= cnt < 2000:
        for k in range(cnt):
            a=r.int(); b=r.int(); y=(r.uint()<<16)|r.uint()
            objs.append((a,b,y))
    out['objects'] = objs
    out['trailing_bytes'] = len(data)-r.i
    out['filechk'] = None; out['acc']=None
    if r.i+2 <= len(data):
        out['filechk'] = '%04x' % r.check(); out['acc'] = '%04x' % (r.acc & 0xffff)
    return out

if __name__ == '__main__':
    name = sys.argv[1] if len(sys.argv)>1 else ' Easy First Course'
    d = decode(os.path.join(COURSES, name))
    print(json.dumps({k:v for k,v in d.items() if k!='objects'}, indent=1))
    print('objects:', len(d['objects']))
    for o in d['objects'][:15]: print(o)
