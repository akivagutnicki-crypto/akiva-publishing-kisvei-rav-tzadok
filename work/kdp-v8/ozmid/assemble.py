"""Assemble the full Ohr Zarua: opening (word edition, paras 0..143) + middle sections built from the reader JSON
with the hand notes of ozmid/*.py + novellae (word edition).  usage: assemble.py opening.docx novellae.docx out.docx"""
import sys, json, zipfile, re, copy
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'
B = '/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
J = {s['key']: s for s in json.load(open(B + 'Ohr_Zarua_LaTzadik.json'))['sections']}
def load(f):
    g = {}; exec(open('/tmp/claude-0/v8/ozmid/' + f).read(), g); return g
SECS = []
g = load('ee4.py'); SECS.append((g['S'], g['N']))
g = load('ee56.py'); SECS += [('The Egyptian Exile 5', g['E5']), ('The Egyptian Exile 6', g['E6'])]
g = load('ee7.py'); SECS.append(('The Egyptian Exile 7', g['E7']))
for f in ('al.py', 'be.py', 'fl.py', 'sl.py'):
    g = load(f); SECS.append((g['S'], g['N']))
opf, nvf, dst = sys.argv[1:4]
zo = zipfile.ZipFile(opf); doc = etree.fromstring(zo.read('word/document.xml')); fns = etree.fromstring(zo.read('word/footnotes.xml'))
body = doc.find(q('body')); sect = body.find(q('sectPr'))
paras = [c for c in body if c.tag == q('p')]
CUT = 144   # "Continuation begins with The Egyptian Exile §4 …" and the editorial lines after it
assert 'Continuation begins' in ''.join(t.text or '' for t in paras[CUT].iter(q('t')))
for p in paras[CUT:]: body.remove(p)
nxt = max(int(f.get(q('id'))) for f in fns.findall(q('footnote'))) + 1
def rpr(rtl, bold=False, ital=False, sz=19):
    rp = etree.Element(q('rPr'))
    f = etree.SubElement(rp, q('rFonts'))
    for a in ('ascii', 'hAnsi', 'cs', 'eastAsia'): f.set(q(a), 'Times New Roman')
    f.set(q('hint'), 'cs' if rtl else 'default')
    etree.SubElement(rp, q('b')).set(q('val'), '1' if bold else '0')
    if ital: etree.SubElement(rp, q('i'))
    etree.SubElement(rp, q('sz')).set(q('val'), str(sz)); etree.SubElement(rp, q('szCs')).set(q('val'), str(sz))
    etree.SubElement(rp, q('rtl')).set(q('val'), '1' if rtl else '0')
    etree.SubElement(rp, q('bCs')).set(q('val'), '1' if bold else '0')
    l = etree.SubElement(rp, q('lang')); l.set(q('val'), 'en-US'); l.set(q('bidi'), 'he-IL')
    return rp
def run(p, text, rtl=False, bold=False, ital=False, sz=19):
    r = etree.SubElement(p, q('r')); r.append(rpr(rtl, bold, ital, sz))
    t = etree.SubElement(r, q('t')); t.text = text; t.set(XS, 'preserve'); return r
def para(style=None, center=False, keep=False, both=False):
    p = etree.Element(q('p')); pp = etree.SubElement(p, q('pPr'))
    if style: etree.SubElement(pp, q('pStyle')).set(q('val'), style)
    if keep: etree.SubElement(pp, q('keepNext'))
    if both: etree.SubElement(pp, q('bidi')).set(q('val'), '0')
    etree.SubElement(pp, q('jc')).set(q('val'), 'center' if center else 'both')
    sect.addprevious(p); return p
def fnote(notes):
    global nxt
    f = etree.SubElement(fns, q('footnote')); f.set(q('id'), str(nxt))
    p = etree.SubElement(f, q('p'))
    r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference'); etree.SubElement(r, q('footnoteRef'))
    for lab, bod in notes:
        for t_, b in ((' ', 0), (lab, 1), (' ' + bod, 0)):
            x = etree.SubElement(p, q('r')); xp = etree.SubElement(x, q('rPr'))
            if b: etree.SubElement(xp, q('b'))
            tt = etree.SubElement(x, q('t')); tt.text = t_; tt.set(XS, 'preserve')
    nxt += 1; return nxt - 1
def fref(p, fid):
    r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
    etree.SubElement(rp, q('vertAlign')).set(q('val'), 'superscript'); etree.SubElement(r, q('footnoteReference')).set(q('id'), str(fid))
def eng(p, s):
    s = re.sub(r'\s+', ' ', s).strip()
    run(p, ' ‪', bold=True)
    for k, part in enumerate(re.split(r'</?i>', s)):
        if part: run(p, part, bold=True, ital=(k % 2 == 1))
    run(p, '‬‎', bold=True)
HEBNUM = 'א ב ג ד ה ו ז ח ט י יא יב יג יד טו טז יז יח יט כ כא כב כג כד כה כו כז כח'.split()
def gersh(s): return s[:-1] + '״' + s[-1] if len(s) > 1 else s + '׳'
used = 0
for sec, N in SECS:
    S = J[sec]
    he, en = S.get('he', ''), S.get('en', sec)
    m = re.match(r'The Egyptian Exile (\d+)', sec)
    hp = para('Heading2', center=True, keep=True)
    run(hp, ('אות ' + HEBNUM[int(m.group(1)) - 1]) if m else he.split('\n')[0], rtl=True, sz=21)
    ep = para(center=True, keep=True); run(ep, ('The Egyptian Exile, Section %s' % m.group(1)) if m else en)
    for x in S['items']:
        if 'h' in x:
            hh, _, ee = x['h'].partition('\n')
            p = para('Heading3', center=True, keep=True); run(p, hh, rtl=True, sz=20)
            if ee: p2 = para(center=True, keep=True); run(p2, ee)
            continue
        n = x['n']
        hp = para('Heading2', center=True, keep=True); run(hp, gersh(HEBNUM[n - 1]) if len(HEBNUM[n-1]) > 1 else HEBNUM[n - 1], rtl=True, sz=21)
        np_ = para(center=True, keep=True); run(np_, str(n))
        p = para(both=True); run(p, '‎')
        for k, (hb, en_) in enumerate(x['p']):
            run(p, re.sub(r'\s+', ' ', hb).strip(), rtl=True)
            if (n, k) in N: fref(p, fnote(N[(n, k)])); used += 1
            eng(p, en_)
            run(p, ' —'); run(p, '  ')
    # check every note key was used
    bad = [k for k in N if not any('n' in x and x['n'] == k[0] and k[1] < len(x['p']) for x in S['items'])]
    assert not bad, (sec, bad)
print('middle notes placed', used)
# ---- novellae
zn = zipfile.ZipFile(nvf); nd = etree.fromstring(zn.read('word/document.xml')); nf = etree.fromstring(zn.read('word/footnotes.xml'))
remap = {}
for f in nf.findall(q('footnote')):
    i = int(f.get(q('id')))
    if i <= 0: continue
    remap[str(i)] = str(nxt); f.set(q('id'), str(nxt)); fns.append(f); nxt += 1
for r in nd.iter(q('footnoteReference')): r.set(q('id'), remap[r.get(q('id'))])
for h in list(nd.iter(q('hyperlink'))):
    par = h.getparent(); i = par.index(h)
    for c in list(h): par.insert(i, c); i += 1
    par.remove(h)
for c in list(nd.find(q('body'))):
    if c.tag == q('p') or c.tag == q('tbl'): sect.addprevious(c)
print('novellae notes', len(remap))
live = {r.get(q('id')) for r in doc.iter(q('footnoteReference'))}
for f in fns.findall(q('footnote')):
    if int(f.get(q('id'))) > 0 and f.get(q('id')) not in live: fns.remove(f)
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in zo.infolist():
    d = zo.read(it.filename)
    if it.filename == 'word/document.xml': d = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': d = etree.tostring(fns, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close()
