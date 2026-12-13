"""Cut a paragraph range out of a docx (keeps styles, notes referenced in the range). usage: extract.py in.docx a b out.docx"""
import sys, zipfile, copy
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
src, a, b, dst = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
z = zipfile.ZipFile(src); d = etree.fromstring(z.read('word/document.xml')); fn = etree.fromstring(z.read('word/footnotes.xml'))
body = d.find(q('body')); kids = list(body); ps = [k for k in kids if k.tag == q('p')]
keep = set(ps[a:b]); sect = body.find(q('sectPr'))
for k in kids:
    if k not in keep and k is not sect: body.remove(k)
for p in keep:
    for s in p.iter(q('sectPr')): s.getparent().remove(s)
ids = {r.get(q('id')) for r in d.iter(q('footnoteReference'))}
for f in fn.findall(q('footnote')):
    if int(f.get(q('id'))) > 0 and f.get(q('id')) not in ids: fn.remove(f)
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    dd = z.read(it.filename)
    if it.filename == 'word/document.xml': dd = etree.tostring(d, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': dd = etree.tostring(fn, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, dd)
out.close(); print(len(keep), 'paragraphs', len(ids), 'refs')
