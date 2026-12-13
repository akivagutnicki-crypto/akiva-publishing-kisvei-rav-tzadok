# Adds hand-written parallel paragraphs (from a SPEC of ('append', note_id, segs)) as new paragraphs at the end of the given notes.
import sys,zipfile,copy,shutil,importlib.util
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
XS='{http://www.w3.org/XML/1998/namespace}space'
path,spec=sys.argv[1],sys.argv[2]
sp=importlib.util.spec_from_file_location('s',spec);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
z=zipfile.ZipFile(path); files=[(i.filename,z.read(i.filename)) for i in z.infolist()]
fns=etree.fromstring(z.read('word/footnotes.xml')); N={f.get(q('id')):f for f in fns.findall(q('footnote'))}
def mkrun(text,bold):
    r=etree.Element(q('r')); rp=etree.SubElement(r,q('rPr')); fo=etree.SubElement(rp,q('rFonts'))
    for a in ('ascii','hAnsi','eastAsia','cs'): fo.set(q(a),'Times New Roman')
    etree.SubElement(rp,q('b')).set(q('val'),'1' if bold else '0'); etree.SubElement(rp,q('bCs')).set(q('val'),'1' if bold else '0')
    etree.SubElement(rp,q('color')).set(q('val'),'000000')
    etree.SubElement(rp,q('sz')).set(q('val'),'17'); etree.SubElement(rp,q('szCs')).set(q('val'),'17')
    etree.SubElement(rp,q('rtl')).set(q('val'),'0')
    t=etree.SubElement(r,q('t')); t.text=text; t.set(XS,'preserve'); return r
n=0
for e in m.SPEC:
    assert e[0]=='append'; f=N[str(e[1])]
    last=f.findall(q('p'))[-1]; p=etree.Element(q('p'))
    if last.find(q('pPr')) is not None: p.append(copy.deepcopy(last.find(q('pPr'))))
    for text,bold in e[2]: p.append(mkrun(text,bold))
    last.addnext(p); n+=1
zo=zipfile.ZipFile(path+'.tmp','w',zipfile.ZIP_DEFLATED)
for nm,d in files:
    if nm=='word/footnotes.xml': d=etree.tostring(fns,xml_declaration=True,encoding='UTF-8',standalone=True)
    zo.writestr(nm,d)
zo.close(); shutil.move(path+'.tmp',path); print('added',n)
