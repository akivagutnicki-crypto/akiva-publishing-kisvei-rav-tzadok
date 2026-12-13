# -*- coding: utf-8 -*-
"""Apply per-siman footnote specs to the Resisei Layla manuscript.
spec entries:
  ('move', pi, note_id, phrase, occ)       move an existing note's reference to after phrase
  ('replace', note_id, segs)               replace a note's text (segs = [(text,bold),...])
  ('add', pi, phrase, occ, segs)           new note after phrase
  ('append', note_id, segs)                append text to the end of an existing note
"""
import zipfile, copy, re, sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q=lambda t:'{%s}%s'%(W,t)
XS='{http://www.w3.org/XML/1998/namespace}space'
class Doc:
    def __init__(s, src):
        z=zipfile.ZipFile(src); s.FILES=[(i.filename,z.read(i.filename)) for i in z.infolist()]
        s.doc=etree.fromstring(z.read('word/document.xml')); s.fns=etree.fromstring(z.read('word/footnotes.xml'))
        s.P=[p for p in s.doc.find(q('body')).iter(q('p')) if p.getparent().tag==q('body')]
        s.nid=max(int(f.get(q('id'))) for f in s.fns.findall(q('footnote')))+1
    def note(s,fid): return [f for f in s.fns.findall(q('footnote')) if f.get(q('id'))==str(fid)][0]
    def fill(s,f,segs):
        for p in f.findall(q('p'))[1:]: f.remove(p)
        p=f.find(q('p'))
        for r in list(p.findall(q('r'))):
            if r.find(q('footnoteRef')) is None: p.remove(r)
        r=etree.SubElement(p,q('r')); t=etree.SubElement(r,q('t')); t.text=' '; t.set(XS,'preserve')
        for text,bold in segs:
            r=etree.SubElement(p,q('r')); rp=etree.SubElement(r,q('rPr')); fo=etree.SubElement(rp,q('rFonts'))
            for a in ('ascii','hAnsi','eastAsia','cs'): fo.set(q(a),'Times New Roman')
            if bold: etree.SubElement(rp,q('b')); etree.SubElement(rp,q('bCs'))
            etree.SubElement(rp,q('sz')).set(q('val'),'17'); etree.SubElement(rp,q('szCs')).set(q('val'),'17')
            etree.SubElement(rp,q('rtl')).set(q('val'),'0'); etree.SubElement(rp,q('lang')).set(q('val'),'en-US')
            t=etree.SubElement(r,q('t')); t.text=text; t.set(XS,'preserve')
    def append(s,fid,segs):
        p=s.note(fid).findall(q('p'))[-1]
        r=etree.SubElement(p,q('r')); t=etree.SubElement(r,q('t')); t.text=' '; t.set(XS,'preserve')
        for text,bold in segs:
            r=etree.SubElement(p,q('r')); rp=etree.SubElement(r,q('rPr')); fo=etree.SubElement(rp,q('rFonts'))
            for a in ('ascii','hAnsi','eastAsia','cs'): fo.set(q(a),'Times New Roman')
            if bold: etree.SubElement(rp,q('b')); etree.SubElement(rp,q('bCs'))
            etree.SubElement(rp,q('sz')).set(q('val'),'17'); etree.SubElement(rp,q('szCs')).set(q('val'),'17')
            etree.SubElement(rp,q('rtl')).set(q('val'),'0'); etree.SubElement(rp,q('lang')).set(q('val'),'en-US')
            t=etree.SubElement(r,q('t')); t.text=text; t.set(XS,'preserve')
    def new_note(s,segs):
        tmpl=s.note(1); f=copy.deepcopy(tmpl); f.set(q('id'),str(s.nid)); s.fns.append(f)
        s.fill(f,segs); s.nid+=1; return s.nid-1
    def ref_run(s,fid):
        r=etree.Element(q('r')); rp=etree.SubElement(r,q('rPr')); etree.SubElement(rp,q('rStyle')).set(q('val'),'FootnoteReference')
        fo=etree.SubElement(rp,q('rFonts'))
        for a in ('ascii','hAnsi','eastAsia','cs'): fo.set(q(a),'Times New Roman')
        etree.SubElement(rp,q('sz')).set(q('val'),'19'); etree.SubElement(rp,q('szCs')).set(q('val'),'19'); etree.SubElement(rp,q('rtl'))
        etree.SubElement(r,q('footnoteReference')).set(q('id'),str(fid)); return r
    def insert_after(s,p,phrase,occ,fid):
        runs=[r for r in p.iter(q('r')) if r.find(q('t')) is not None and r.find(q('footnoteReference')) is None]
        rt=lambda r:''.join(t.text or '' for t in r.findall(q('t')))
        full=''.join(rt(r) for r in runs); pos=-1
        for _ in range(occ+1):
            pos=full.find(phrase,pos+1)
            if pos<0: raise SystemExit('anchor not found: '+phrase)
        end=pos+len(phrase)
        while end<len(full) and '֑'<=full[end]<='ׇ': end+=1
        acc=0
        for r in runs:
            t=rt(r)
            if acc<end<=acc+len(t):
                k=end-acc; ts=r.findall(q('t'))
                for x in ts[1:]: r.remove(x)
                ts[0].text=t[:k]; ts[0].set(XS,'preserve'); nr=s.ref_run(fid); r.addnext(nr)
                if t[k:]: r2=copy.deepcopy(r); r2.find(q('t')).text=t[k:]; nr.addnext(r2)
                return
            acc+=len(t)
    def detach(s,fid):
        for fr in s.doc.iter(q('footnoteReference')):
            if fr.get(q('id'))==str(fid):
                r=fr.getparent(); r.getparent().remove(r); return
        raise SystemExit('ref not found %s'%fid)
    def apply(s,spec):
        for e in spec:
            if e[0]=='move': _,pi,fid,ph,occ=e; s.detach(fid); s.insert_after(s.P[pi],ph,occ,fid)
            elif e[0]=='append': s.append(e[1],e[2])
            elif e[0]=='replace': s.fill(s.note(e[1]),e[2])
            elif e[0]=='add': _,pi,ph,occ,segs=e; fid=s.new_note(segs); s.insert_after(s.P[pi],ph,occ,fid)
    def save(s,dst):
        zo=zipfile.ZipFile(dst,'w',zipfile.ZIP_DEFLATED)
        for n,d in s.FILES:
            if n=='word/document.xml': d=etree.tostring(s.doc,xml_declaration=True,encoding='UTF-8',standalone=True)
            if n=='word/footnotes.xml': d=etree.tostring(s.fns,xml_declaration=True,encoding='UTF-8',standalone=True)
            zo.writestr(n,d)
        zo.close()
if __name__=='__main__':
    import importlib.util
    src,dst=sys.argv[1:3]; d=Doc(src)
    for f in sys.argv[3:]:
        sp=importlib.util.spec_from_file_location('s',f); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); d.apply(m.SPEC); print('applied',f)
    d.save(dst)
