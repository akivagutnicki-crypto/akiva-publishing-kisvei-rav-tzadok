import sys, re, zipfile, shutil
from lxml import etree
sys.path.insert(0, '/tmp/claude-0/rl/w'); from en30 import EN30
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q=lambda t:'{%s}%s'%(W,t)
src, dst = sys.argv[1:3]
z=zipfile.ZipFile(src); FILES=[(i.filename,z.read(i.filename)) for i in z.infolist()]
doc=etree.fromstring(z.read('word/document.xml')); fns=etree.fromstring(z.read('word/footnotes.xml'))
paras=[p for p in doc.find(q('body')) if p.tag==q('p')]
allp=[p for p in doc.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
before=sum(1 for p in allp[:876] for _ in p.iter(q('footnoteReference')))
ids=[int(fr.get(q('id'))) for p in allp[876:903] for fr in p.iter(q('footnoteReference'))]
assert len(ids)==len(EN30)==33, (len(ids), len(EN30))
byid={int(f.get(q('id'))):f for f in fns.findall(q('footnote'))}
def run(text,bold):
    r=etree.Element(q('r')); rp=etree.SubElement(r,q('rPr')); fo=etree.SubElement(rp,q('rFonts'))
    for a in ('ascii','hAnsi','cs'): fo.set(q(a),'Times New Roman')
    etree.SubElement(rp,q('b')).set(q('val'),'1' if bold else '0')
    etree.SubElement(rp,q('sz')).set(q('val'),'17'); etree.SubElement(rp,q('szCs')).set(q('val'),'17'); etree.SubElement(rp,q('rtl')).set(q('val'),'0')
    t=etree.SubElement(r,q('t')); t.text=text; t.set('{http://www.w3.org/XML/1998/namespace}space','preserve'); return r
for fid,(label,text) in zip(ids,EN30):
    f=byid[fid]
    for c in list(f): f.remove(c)
    p=etree.SubElement(f,q('p')); pp=etree.SubElement(p,q('pPr'))
    etree.SubElement(pp,q('pStyle')).set(q('val'),'FootnoteText'); etree.SubElement(pp,q('bidi')).set(q('val'),'0'); etree.SubElement(pp,q('jc')).set(q('val'),'left')
    r=etree.SubElement(p,q('r')); rp=etree.SubElement(r,q('rPr')); etree.SubElement(rp,q('rStyle')).set(q('val'),'FootnoteReference')
    etree.SubElement(rp,q('rtl')).set(q('val'),'0'); etree.SubElement(rp,q('vertAlign')).set(q('val'),'superscript'); etree.SubElement(r,q('footnoteRef'))
    p.append(run(' '+label,True)); p.append(run(' '+text.replace('{first}',str(before+1)),False))
zo=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
for n,d in FILES:
    if n=='word/footnotes.xml': d=etree.tostring(fns,xml_declaration=True,encoding='UTF-8',standalone=True)
    zo.writestr(n,d)
zo.close(); print('notes',before+1,'-',before+33)
