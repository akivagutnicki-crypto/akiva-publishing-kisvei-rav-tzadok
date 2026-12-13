"""Apply hand-written text edits to notes after the KDP pass: spec.EDITS = [(note_id, old, new), ...] (old must occur once in one run)."""
import sys, zipfile, importlib.util
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
src, specf, dst = sys.argv[1:4]
sp = importlib.util.spec_from_file_location('s', specf); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
z = zipfile.ZipFile(src); fns = etree.fromstring(z.read('word/footnotes.xml'))
N = {f.get(q('id')): f for f in fns.findall(q('footnote'))}
for fid, start in getattr(m, 'DROP_PARA', []):
    f = N[str(fid)]; ps = [p for p in f.findall(q('p')) if ''.join(t.text or '' for t in p.iter(q('t'))).strip().startswith(start)]
    assert len(ps) == 1, (fid, start, len(ps)); p = ps[0]
    ref = [r for r in p.findall(q('r')) if r.find(q('footnoteRef')) is not None]
    if ref:
        nxt = p.getnext(); assert nxt is not None, fid
        pPr = nxt.find(q('pPr')); nxt.insert(1 if pPr is not None else 0, ref[0])
    f.remove(p)
for fid, old, new in getattr(m, 'EDITS', []):
    hits = [t for t in N[str(fid)].iter(q('t')) if t.text and old in t.text]
    assert hits, (fid, old)
    for h in hits: h.text = h.text.replace(old, new)
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    d = z.read(it.filename)
    if it.filename == 'word/footnotes.xml': d = etree.tostring(fns, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close(); print('edits', len(getattr(m, 'EDITS', [])))
