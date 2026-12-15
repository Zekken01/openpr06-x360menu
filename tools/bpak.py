import sys, struct
def parse(path):
    d = open(path,'rb').read()
    assert d[:15]==b'VENOMBINPAK1.0\n'
    a,n,h = struct.unpack('>III', d[15:27])
    p = 27; ents=[]
    for i in range(n):
        fields=[]
        for k in range(4):
            e = d.index(b'\n',p); fields.append(d[p:e].decode('latin1')); p=e+1
        ents.append((fields[0],int(fields[1]),int(fields[2]),int(fields[3])))
    return d,a,n,h,p,ents
if __name__=='__main__':
    d,a,n,h,p,ents = parse(sys.argv[1])
    print('len',len(d),'a',hex(a),a,'n',n,'h',hex(h),'hdrend',p)
    for e in ents[:int(sys.argv[2]) if len(sys.argv)>2 else 20]: print(e)
    print('sum sizes', sum(e[1] for e in ents), 'last end', ents[-1][1]+ents[-1][2])

def extract(path, outdir):
    import os
    d,a,n,h,p,ents = parse(path)
    base = a
    for name,size,off,flag in ents:
        rel = name.split(':\\',1)[-1].replace('\\','/')
        rel = rel.split('/',1)[1] if rel.lower().startswith('base/') else rel
        o = os.path.join(outdir, rel)
        os.makedirs(os.path.dirname(o), exist_ok=True)
        open(o,'wb').write(d[base+off:base+off+size])
    return len(ents)
