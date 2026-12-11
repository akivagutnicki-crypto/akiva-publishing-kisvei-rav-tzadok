import zipfile,re,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
src,sim=sys.argv[1],int(sys.argv[2]); N=int(sys.argv[3]) if len(sys.argv)>3 else 60
z=zipfile.ZipFile(src); d=etree.fromstring(z.read('word/document.xml'))
FN={f.get(q('id')):f for f in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
s=0;n=0
for p in P:
    t=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: s=int(m.group(1))
    if s>sim: break
    for fr in p.iter(q('footnoteReference')):
        n+=1
        if s!=sim: continue
        f=FN[fr.get(q('id'))]; segs=[]; cur=None
        for r in f.iter(q('r')):
            tx=''.join(x.text or '' for x in r.findall(q('t')))
            if not tx: continue
            b=r.find(q('rPr')+'/'+q('b')) is not None
            if b: segs.append([tx.strip(),''])
            elif segs: segs[-1][1]+=tx
            else: segs.append(['',tx])
        print(f'N{n} id{fr.get(q("id"))}:')
        for lab,tx in segs:
            w=tx.split(); print('   ',lab,' '.join(w[:N])+(' …[%d w]'%len(w) if len(w)>N else ''))
