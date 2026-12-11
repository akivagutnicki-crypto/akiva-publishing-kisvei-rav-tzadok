# print a siman: English of text + notes split into labelled segments (first N words)
import zipfile,re,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
src,sim=sys.argv[1],int(sys.argv[2]); N=int(sys.argv[3]) if len(sys.argv)>3 else 70
z=zipfile.ZipFile(src); d=etree.fromstring(z.read('word/document.xml'))
FN={f.get(q('id')):f for f in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
s=0;n=0
for i,p in enumerate(P):
    t=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: s=int(m.group(1))
    if s==sim and not m:
        out=''
        for el in p.iter(q('t'),q('footnoteReference')):
            if el.tag==q('t'): out+=el.text or ''
            else: n+=1; out+=f'[{n}|id{el.get(q("id"))}]'
        if '[' in out or len(out)>200: print(f'P{i}:',out,'\n')
    elif s<sim: n+=sum(1 for _ in p.iter(q('footnoteReference')))
    if s>sim: break
