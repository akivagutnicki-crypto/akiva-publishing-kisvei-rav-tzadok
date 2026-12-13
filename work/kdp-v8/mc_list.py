import zipfile,sys,re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='/tmp/claude-0/final/mc_in.docx'
z=zipfile.ZipFile(src); d=etree.fromstring(z.read('word/document.xml')); f=etree.fromstring(z.read('word/footnotes.xml'))
NB={}
for n in f.findall(W+'footnote'):
    i=int(n.get(W+'id'))
    if i<1: continue
    lab=''.join(''.join(t.text or '' for t in r.iter(W+'t')) for r in n.iter(W+'r') if r.find('.//'+W+'b') is not None and r.find('.//'+W+'b').get(W+'val') not in ('0','false'))
    allt=' '.join(''.join(t.text or '' for t in p.iter(W+'t')).strip() for p in n.findall(W+'p'))
    NB[i]=(lab.strip(), allt[len(lab.strip()):].strip() if allt.strip().startswith(lab.strip()) else allt)
out=[]
for p in d.iter(W+'p'):
    rs=list(p.iter(W+'r')); T=[''.join(t.text or '' for t in r.iter(W+'t')) for r in rs]
    for i,r in enumerate(rs):
        fr=r.find(W+'footnoteReference')
        if fr is None: continue
        k=int(fr.get(W+'id'))
        pre=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(T[max(0,i-3):i])); pre=re.sub(r'\s+',' ',pre)[-70:]
        lab,b=NB[k]
        out.append('%d|%s|%s|%s'%(k,pre.strip(),lab,re.sub(r'\s+',' ',b)[:int(sys.argv[3]) if len(sys.argv)>3 else 170]))
a,b=int(sys.argv[1]),int(sys.argv[2]); print('\n'.join(out[a:b]))
