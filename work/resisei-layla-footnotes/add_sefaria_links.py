# Add Sefaria hyperlinks to the footnotes of a Resisei Layla docx (for the digital docx only; the KDP PDFs stay link-free).
# usage: add_sefaria_links.py in.docx out.docx
import sys, zipfile, copy, re
from lxml import etree
sys.path.insert(0, '/home/claude/rl')
import sefaria_links as S

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PR = 'http://schemas.openxmlformats.org/package/2006/relationships'
HL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink'
q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'

def text_runs(p):
    return [r for r in p if r.tag == q('r') and r.find(q('t')) is not None and r.find(q('footnoteRef')) is None]

def rtext(r): return ''.join(t.text or '' for t in r.findall(q('t')))

def split(r, k):
    """split run r at char k; returns (left, right) runs (both in tree)."""
    t = rtext(r)
    if k <= 0 or k >= len(t): return None
    r2 = copy.deepcopy(r)
    for x in r.findall(q('t'))[1:]: r.remove(x)
    for x in r2.findall(q('t'))[1:]: r2.remove(x)
    a = r.find(q('t')); a.text = t[:k]; a.set(XS, 'preserve')
    b = r2.find(q('t')); b.text = t[k:]; b.set(XS, 'preserve')
    r.addnext(r2); return r, r2

def style(r):
    rp = r.find(q('rPr'))
    if rp is None:
        rp = etree.Element(q('rPr')); r.insert(0, rp)
    for tag in ('color', 'u'):
        for x in rp.findall(q(tag)): rp.remove(x)
    # schema order: ... b, i, ..., color, ..., sz, szCs, ..., u, ... ; append is accepted by Word, but keep it tidy
    c = etree.Element(q('color')); c.set(q('val'), '0563C1')
    u = etree.Element(q('u')); u.set(q('val'), 'single')
    after = None
    for tag in ('rStyle', 'rFonts', 'b', 'bCs', 'i', 'iCs', 'caps', 'smallCaps', 'strike', 'dstrike', 'outline', 'shadow', 'emboss', 'imprint', 'noProof', 'snapToGrid', 'vanish', 'webHidden'):
        x = rp.find(q(tag))
        if x is not None: after = x
    if after is None: rp.insert(0, c)
    else: after.addnext(c)
    after = c
    for tag in ('spacing', 'w', 'kern', 'position', 'sz', 'szCs', 'highlight'):
        x = rp.find(q(tag))
        if x is not None: after = x
    after.addnext(u)

def link_paragraph(p, hits, add_rel):
    n = 0
    for a, b, ref in sorted(hits, key=lambda h: -h[0]):   # right to left keeps earlier offsets valid
        runs = text_runs(p); pos = 0; spans = []
        for r in runs:
            t = rtext(r); spans.append((r, pos, pos + len(t))); pos += len(t)
        # split at b then at a
        for cut in (b, a):
            for r, s0, s1 in spans:
                if s0 < cut < s1:
                    split(r, cut - s0); break
            runs = text_runs(p); pos = 0; spans = []
            for r in runs:
                t = rtext(r); spans.append((r, pos, pos + len(t))); pos += len(t)
        inside = [r for r, s0, s1 in spans if s0 >= a and s1 <= b and s1 > s0]
        if not inside or ''.join(rtext(r) for r in inside) == '' : continue
        # the runs must be contiguous siblings directly under p
        if any(r.getparent() is not p for r in inside): continue
        idx = [list(p).index(r) for r in inside]
        if idx != list(range(idx[0], idx[0] + len(idx))): continue
        h = etree.Element(q('hyperlink')); h.set('{%s}id' % R, add_rel(S.url(ref))); h.set(q('history'), '1')
        inside[0].addprevious(h)
        for r in inside: h.append(r); style(r)
        n += 1
    return n

def run(src, dst):
    z = zipfile.ZipFile(src)
    fx = etree.fromstring(z.read('word/footnotes.xml'))
    relname = 'word/_rels/footnotes.xml.rels'
    if relname in z.namelist(): rels = etree.fromstring(z.read(relname))
    else: rels = etree.Element('{%s}Relationships' % PR, nsmap={None: PR})
    existing = {r.get('Id') for r in rels}
    cache = {}
    def add_rel(url):
        if url in cache: return cache[url]
        i = len(cache) + 1
        while 'rIdSef%d' % i in existing: i += 1
        rid = 'rIdSef%d' % i; existing.add(rid)
        e = etree.SubElement(rels, '{%s}Relationship' % PR); e.set('Id', rid); e.set('Type', HL); e.set('Target', url); e.set('TargetMode', 'External')
        cache[url] = rid; return rid
    total = 0; found = 0
    for fn in fx.findall(q('footnote')):
        if int(fn.get(q('id'))) < 1: continue
        for p in fn.findall(q('p')):
            t = ''.join(rtext(r) for r in text_runs(p))
            hits = S.find_checked(t); found += len(hits)
            if hits: total += link_paragraph(p, hits, add_rel)
    out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for it in z.infolist():
        if it.filename == 'word/footnotes.xml': out.writestr(it, etree.tostring(fx, xml_declaration=True, encoding='UTF-8', standalone=True))
        elif it.filename == relname: continue
        else: out.writestr(it, z.read(it.filename))
    out.writestr(relname, etree.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True))
    out.close()
    print(dst, 'citations found', found, 'linked', total, 'distinct urls', len(cache))

if __name__ == '__main__':
    run(sys.argv[1], sys.argv[2])
