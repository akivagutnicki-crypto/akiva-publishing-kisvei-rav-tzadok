import zipfile,sys,re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def paras(path):
    z=zipfile.ZipFile(path); d=etree.fromstring(z.read('word/document.xml'))
    out=[]
    for i,p in enumerate(d.iter(W+'p')):
        s=p.find('.//'+W+'pStyle'); st=s.get(W+'val') if s is not None else ''
        parts=[]
        for r in p.iter(W+'r'):
            f=r.find(W+'footnoteReference')
            if f is not None: parts.append('[%s]'%f.get(W+'id')); continue
            parts.append(''.join(t.text or '' for t in r.iter(W+'t')))
        out.append((i,st,''.join(parts)))
    return out
if __name__=='__main__':
    mode=sys.argv[2] if len(sys.argv)>2 else 'all'
    for i,st,t in paras(sys.argv[1]):
        if not t.strip(): continue
        if mode=='en': t=re.sub(r'[֑-ׇ]','',t)
        print(i,st,'|',t)
