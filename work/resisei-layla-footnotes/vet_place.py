# detection only: list each footnote reference with context
import zipfile,re,sys,json
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
z=zipfile.ZipFile(sys.argv[1]); d=etree.fromstring(z.read('word/document.xml'))
F={f.get(q('id')):''.join(x.text or '' for x in f.iter(q('t'))).strip() for f in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
out=[];n=0;sim=0
for i,p in enumerate(P):
    toks=[]
    for el in p.iter():
        if el.tag==q('t') and el.text: toks.append(('t',el.text))
        elif el.tag==q('footnoteReference'): toks.append(('n',el.get(q('id'))))
    t=''.join(x[1] if x[0]=='t' else '\x00' for x in toks)
    m=re.match(r'RESISEI LAYLASIMAN (\d+)',''.join(p.itertext()))
    if m: sim=int(m.group(1))
    ids=[x[1] for x in toks if x[0]=='n']; k=0
    for j,c in enumerate(t):
        if c=='\x00':
            n+=1; fid=ids[k]; k+=1
            out.append(dict(n=n,id=fid,P=i,sim=sim,pre=t[max(0,j-70):j].replace('\x00','‹·›'),post=t[j+1:j+25].replace('\x00','‹·›'),note=F.get(fid,'')[:160]))
json.dump(out,open(sys.argv[2],'w'),ensure_ascii=False,indent=0)
print(len(out))
