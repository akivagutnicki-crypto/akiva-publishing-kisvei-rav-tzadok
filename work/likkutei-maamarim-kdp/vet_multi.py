# detection only: in multi-paragraph notes, flag Talmud paragraphs whose tractate/daf is not cited anywhere near the marker
import zipfile,re,sys,json
from lxml import etree
sys.path.insert(0,'.')
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
exec(open('vet_cite2.py').read().split('L=json.load')[0])
EN={v:k for k,v in BAVLI.items()}
alias={}
for e,al in ALIAS.items():
    for a in al: alias[a]=e
f=sys.argv[1]; z=zipfile.ZipFile(f)
d=etree.fromstring(z.read('word/document.xml'))
F={x.get(q('id')):[''.join(t.text or '' for t in p.iter(q('t'))).strip() for p in x.findall(q('p'))] for x in etree.fromstring(z.read('word/footnotes.xml')).findall(q('footnote'))}
P=[p for p in d.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
names=sorted(set(BAVLI.values())|set(alias),key=len,reverse=True)
RX=re.compile(r'(?:Source: )?(?:Talmud Bavli, )?('+'|'.join(map(re.escape,names))+r')\s+(\d+)([ab])?')
n=0
for pi,p in enumerate(P):
    full='';marks=[]
    for r in p.iter(q('r')):
        fr=r.find(q('footnoteReference'))
        if fr is not None: marks.append((len(full),fr.get(q('id')))); continue
        full+=''.join(t.text or '' for t in r.findall(q('t')))
    for pos,fid in marks:
        n+=1
        paras=[x for x in F.get(fid,[]) if x]
        if len(paras)<2: continue
        ctx=strip(full[max(0,pos-400):pos+150])
        cites=set()
        for h,e in BAVLI.items():
            for m in re.finditer(h+r'\s+(?:דף\s+)?([א-ת]{1,4})',ctx): cites.add((e,gem(m.group(1))))
        hasany=bool(re.search(r'\([^)]*[א-ת][^)]*\)',ctx))
        for k,para in enumerate(paras):
            m=RX.match(para)
            if not m: continue
            e=alias.get(m.group(1),m.group(1)); daf=int(m.group(2))
            if not any(c[0]==e and abs(c[1]-daf)<=1 for c in cites) and cites:
                print(f'{sys.argv[2]}-N{n} id{fid} P{pi} ¶{k+1}/{len(paras)} {para[:70]!r} | ctx cites {sorted(cites)}')
