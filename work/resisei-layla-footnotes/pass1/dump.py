import zipfile,re,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
src=sys.argv[1];lo,hi=int(sys.argv[2]),int(sys.argv[3])
z=zipfile.ZipFile(src)
d=etree.fromstring(z.read('word/document.xml'));b=d.find(q('body'))
F={f.get(q('id')):''.join(f.itertext()).strip() for f in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
P=[p for p in b.iter(q('p')) if p.getparent().tag==q('body')]
n=sum(1 for p in P[:lo] for _ in p.iter(q('footnoteReference')))
for i in range(lo,hi):
    out=''
    for el in P[i].iter(q('t'),q('footnoteReference')):
        if el.tag==q('t'): out+=el.text or ''
        else: n+=1; out+=f'[[{n}|id{el.get(q("id"))}]]'
    if out.strip(): print(f'## P{i}: {out}\n')
if len(sys.argv)>4:
  # print notes
  m=sum(1 for p in P[:lo] for _ in p.iter(q('footnoteReference')))
  for i in range(lo,hi):
    for fr in P[i].iter(q('footnoteReference')):
      m+=1; print(f'NOTE {m} (id{fr.get(q("id"))}): {F[fr.get(q("id"))]}\n')
