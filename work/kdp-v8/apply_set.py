"""Apply a hand-written note spec to a Word edition before the KDP pass.
spec module: NOTES = {note_id: None | [(label, body), ...]}   None drops the note and its marker.
             ADD = [(after_text_in_body_paragraph, (label, body)), ...] optional new notes placed after an exact Hebrew phrase.
usage: apply_set.py in.docx spec.py out.docx"""
import sys, zipfile, importlib.util, re
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'
src, specf, dst = sys.argv[1:4]
sp = importlib.util.spec_from_file_location('s', specf); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
z = zipfile.ZipFile(src); doc = etree.fromstring(z.read('word/document.xml')); fns = etree.fromstring(z.read('word/footnotes.xml'))
N = {f.get(q('id')): f for f in fns.findall(q('footnote'))}
refs = {r.get(q('id')): r.getparent() for r in doc.iter(q('footnoteReference'))}
def run(t, b):
    r = etree.SubElement(etree.Element('x'), q('r')); rp = etree.SubElement(r, q('rPr'))
    if b: etree.SubElement(rp, q('b'))
    tt = etree.SubElement(r, q('t')); tt.text = t; tt.set(XS, 'preserve'); return r
def fill(f, paras):
    for p in f.findall(q('p')): f.remove(p)
    for k, (lab, body) in enumerate(paras):
        p = etree.SubElement(f, q('p'))
        if k == 0:
            r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
            etree.SubElement(r, q('footnoteRef'))
        p.append(run(' ', 0))
        if lab: p.append(run(lab, 1))
        if body: p.append(run((' ' if lab else '') + body, 0))
done = 0
for fid, v in m.NOTES.items():
    fid = str(fid); assert fid in N, fid
    if v is None:
        fns.remove(N[fid])
        if fid in refs: r = refs[fid]; r.getparent().remove(r)   # a dropped note whose marker paragraph is gone
    else: fill(N[fid], v)
    done += 1
nxt = max(int(k) for k in N) + 1
for anchor, note in getattr(m, 'ADD', []):
    def strip_map(s):
        out, idx = [], []
        for k, ch in enumerate(s):
            if '\u0591' <= ch <= '\u05C7' and ch not in '\u05BE\u05C0\u05C3\u05C6': continue
            out.append(ch); idx.append(k)
        return ''.join(out), idx
    hits = []
    for t in doc.iter(q('t')):
        if not t.text: continue
        st, idx = strip_map(t.text)
        if anchor in st: hits.append((t, idx[st.index(anchor) + len(anchor) - 1] + 1))
    assert len(hits) == 1, (anchor, len(hits))
    t, i = hits[0]; r = t.getparent(); s = t.text
    while i < len(s) and '\u0591' <= s[i] <= '\u05C7': i += 1
    if i < len(s):   # split the run after the anchor
        r2 = etree.fromstring(etree.tostring(r)); r.addnext(r2)
        t.text = s[:i]; t.set(XS, 'preserve'); t2 = r2.find(q('t')); t2.text = s[i:]; t2.set(XS, 'preserve')
    nr = etree.Element(q('r')); rp = etree.SubElement(nr, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
    etree.SubElement(rp, q('vertAlign')).set(q('val'), 'superscript'); etree.SubElement(nr, q('footnoteReference')).set(q('id'), str(nxt))
    pos = r
    while pos.getnext() is not None and pos.getnext().find('.//' + q('footnoteReference')) is not None: pos = pos.getnext()   # after any note already there
    pos.addnext(nr)
    f = etree.SubElement(fns, q('footnote')); f.set(q('id'), str(nxt)); fill(f, [note]); nxt += 1; done += 1
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    d = z.read(it.filename)
    if it.filename == 'word/document.xml': d = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': d = etree.tostring(fns, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close(); print('applied', done)
