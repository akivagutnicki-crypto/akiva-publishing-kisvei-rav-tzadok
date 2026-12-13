# usage: ctx.py src.docx id [id...]  -> Hebrew/English text around each note marker
import zipfile,sys,re
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
src=sys.argv[1]; want=set(sys.argv[2:])
d=etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
for p in d.iter(W+'p'):
    parts=[]
    for r in p.iter(W+'r'):
        f=r.find(W+'footnoteReference')
        parts.append('[%s]'%f.get(W+'id') if f is not None else ''.join(t.text or '' for t in r.iter(W+'t')))
    s=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(parts))
    for k in list(want):
        j=s.find('[%s]'%k)
        if j>=0:
            print(k,'::',re.sub(r'\[\d+\]','',s[max(0,j-120):j]),'@@',re.sub(r'\[\d+\]','',s[j:j+260]).replace('\n',' '));print()
