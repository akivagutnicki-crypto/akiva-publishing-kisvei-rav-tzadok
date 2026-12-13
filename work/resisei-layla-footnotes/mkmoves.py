# detection helper: for reviewed before-citation markers, compute anchor (end of the citation's closing paren) and occurrence
import json,re,sys,zipfile
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
v,f=sys.argv[1],sys.argv[2]; skip=set(sys.argv[3].split(',')) if len(sys.argv)>3 else set()
z=zipfile.ZipFile(f); d=etree.fromstring(z.read('word/document.xml'))
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
L=json.load(open(f'/tmp/claude-0/vp{v}.json'))
for x in L:
    if x['id'] in skip or not re.match(r'\s*\((?=[^)]*[א-ת])',x['post']): continue
    p=P[x['P']]; full=''; mark=None
    for r in p.iter(q('r')):
        fr=r.find(q('footnoteReference'))
        if fr is not None:
            if fr.get(q('id'))==x['id']: mark=len(full)
            continue
        full+=''.join(t.text or '' for t in r.findall(q('t')))
    close=full.index(')',mark)+1
    ph=full[max(mark,close-14):close].lstrip()
    occ=full[:close-len(ph)].count(ph) if False else 0
    # occurrence index of ph ending at close
    i=-1;k=-1
    while True:
        i=full.find(ph,i+1)
        if i<0: break
        k+=1
        if i+len(ph)==close: break
    print(f"  ('move',{x['P']},{x['id']},{ph!r},{k}),")
