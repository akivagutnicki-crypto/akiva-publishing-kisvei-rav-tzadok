import zipfile,sys,re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def notes(path):
    z=zipfile.ZipFile(path); f=etree.fromstring(z.read('word/footnotes.xml'))
    out={}
    for n in f.findall(W+'footnote'):
        i=int(n.get(W+'id'))
        if i<1: continue
        out[i]=' ¶ '.join(''.join(t.text or '' for t in p.iter(W+'t')).strip() for p in n.findall(W+'p'))
    return out
if __name__=='__main__':
    N=notes(sys.argv[1]); ks=sorted(N)
    a=int(sys.argv[2]); b=int(sys.argv[3])
    for k in ks[a:b]: print(k,'|',N[k]); print()
