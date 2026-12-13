import zipfile,sys,re
from lxml import etree
sys.path.insert(0,'/tmp/claude-0/v8'); from fn import notes
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src='src/ohr-zarua-latzaddik-novellae.docx'; N=notes(src)
d=etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
out=[]
for p in d.iter(W+'p'):
    rs=list(p.iter(W+'r')); T=[''.join(t.text or '' for t in r.iter(W+'t')) for r in rs]
    for i,r in enumerate(rs):
        f=r.find(W+'footnoteReference')
        if f is None: continue
        k=int(f.get(W+'id'))
        pre=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(T[max(0,i-2):i]))
        pre=re.sub(r'\s+',' ',pre)[-330:]
        n=N[k]
        if n.startswith('Parallels') or n.startswith('Compare'):
            mf=re.search(r'Rav Tzadok elsewhere \(HaMafteach HaShalem\): (.*)',n)
            out.append('%d P %s'%(k, ('MAFTEACH: '+re.sub(r' — “[^”]*”','',mf.group(1))[:200]) if mf else '-'))
            continue
        ref=re.match(r'(Source of the quoted words|Source): ([^—“]*)',n)
        out.append('%d S [%s] << %s'%(k, ref.group(2).strip() if ref else n[:60], pre.strip()))
a,b=int(sys.argv[1]),int(sys.argv[2])
print('\n'.join(out[a:b]))
