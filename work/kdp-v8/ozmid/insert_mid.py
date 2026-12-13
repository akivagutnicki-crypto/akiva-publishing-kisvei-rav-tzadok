"""Place the hand-written middle-section notes (ozmid/*.py) into oz_full.docx after the Hebrew of each (item, phrase).
usage: insert_mid.py in.docx out.docx"""
import sys, json, zipfile, re, copy
from lxml import etree
sys.path.insert(0, '/tmp/claude-0/v8/ozmid')
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'
B = '/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
J = {s['key']: s for s in json.load(open(B + 'Ohr_Zarua_LaTzadik.json'))['sections']}
def load(f):
    g = {}; exec(open('/tmp/claude-0/v8/ozmid/' + f).read(), g); return g
SPECS = []
g = load('ee4.py'); SPECS.append((g['S'], g['N']))
g = load('ee56.py'); SPECS += [('The Egyptian Exile 5', g['E5']), ('The Egyptian Exile 6', g['E6'])]
g = load('ee7.py'); SPECS.append(('The Egyptian Exile 7', g['E7']))
for f in ('al.py', 'be.py', 'fl.py', 'sl.py'):
    g = load(f); SPECS.append((g['S'], g['N']))
src, dst = sys.argv[1:3]
z = zipfile.ZipFile(src); doc = etree.fromstring(z.read('word/document.xml')); fns = etree.fromstring(z.read('word/footnotes.xml'))
nxt = max(int(f.get(q('id'))) for f in fns.findall(q('footnote'))) + 1
strip = lambda s: re.sub(r'[֑-ֽֿ-ׇׂׅׄ]', '', s)
norm = lambda s: re.sub(r'\s+', ' ', strip(s)).strip()
paras = list(doc.iter(q('p')))
def ptext(p):
    rs = [r for r in p.findall(q('r'))]
    return rs, [''.join(t.text or '' for t in r.findall(q('t'))) for r in rs]
def fill(f, lab, body):
    p = etree.SubElement(f, q('p'))
    r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference'); etree.SubElement(r, q('footnoteRef'))
    for t, b in ((' ', 0), (lab, 1), (' ' + body, 0)):
        rr = etree.SubElement(p, q('r')); rp = etree.SubElement(rr, q('rPr'))
        if b: etree.SubElement(rp, q('b'))
        tt = etree.SubElement(rr, q('t')); tt.text = t; tt.set(XS, 'preserve')
start = 100; total = 0; missing = []
for sec, N in SPECS:
    items = {x['n']: x for x in J[sec]['items'] if 'n' in x}
    for it in sorted({k[0] for k in N}):
        ph = items[it]['p']
        head = norm(ph[0][0])[:40]
        pi_ = next((i for i in range(start, len(paras)) if norm(''.join(ptext(paras[i])[1])).startswith(head)), None)
        if pi_ is None: missing.append((sec, it)); continue
        start = pi_
        p = paras[pi_]; rs, txt = ptext(p)
        # cumulative stripped text with run ends
        cum = ''; ends = []
        for s in txt: cum += strip(s); ends.append(len(cum))
        pos = 0; anchors = {}
        for k, (heb, eng) in enumerate(ph):
            h = strip(heb).strip()
            j = cum.find(h, pos)
            assert j >= 0, (sec, it, k, h[:30])
            e = j + len(h); anchors[k] = e
            pos = e
        for k in sorted({k[1] for k in N if k[0] == it}, reverse=True):
            e = anchors[k]
            ri = next(i for i, x in enumerate(ends) if x >= e)
            r = rs[ri]
            assert ends[ri] == e or True
            if ends[ri] > e:   # split the run
                t = r.find(q('t')); s = t.text; cut = len(strip(s)) - (ends[ri] - e)
                # map stripped offset back
                c = 0; idx = len(s)
                for m, ch in enumerate(s):
                    if strip(ch): 
                        if c == cut: idx = m; break
                        c += 1
                r2 = copy.deepcopy(r); r.addnext(r2); t.text = s[:idx]; t.set(XS, 'preserve'); r2.find(q('t')).text = s[idx:]; r2.find(q('t')).set(XS, 'preserve')
            notes = N[(it, k)]
            label = '; '.join(l.rstrip('.') for l, b in notes) + '.' if len(notes) > 1 else notes[0][0]
            body = ' '.join(b for l, b in notes) if len(notes) > 1 else notes[0][1]
            if len(notes) > 1:   # merge bunched refs into one note: label each part inside the body
                body = ' '.join('%s %s' % (l, b) for l, b in notes); label = ''
            nr = etree.Element(q('r')); rp = etree.SubElement(nr, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
            etree.SubElement(rp, q('vertAlign')).set(q('val'), 'superscript'); etree.SubElement(nr, q('footnoteReference')).set(q('id'), str(nxt))
            r.addnext(nr)
            f = etree.SubElement(fns, q('footnote')); f.set(q('id'), str(nxt))
            if label: fill(f, label, body)
            else:
                # several sources: bold each label, plain each body
                p2 = etree.SubElement(f, q('p'))
                rr = etree.SubElement(p2, q('r')); rp = etree.SubElement(rr, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference'); etree.SubElement(rr, q('footnoteRef'))
                for n_, (l, b) in enumerate(notes):
                    for t_, bb in ((' ', 0), (l, 1), (' ' + b, 0)):
                        x = etree.SubElement(p2, q('r')); xp = etree.SubElement(x, q('rPr'))
                        if bb: etree.SubElement(xp, q('b'))
                        tt = etree.SubElement(x, q('t')); tt.text = t_; tt.set(XS, 'preserve')
            nxt += 1; total += 1
print('inserted', total, 'missing paragraphs', missing)
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    d = z.read(it.filename)
    if it.filename == 'word/document.xml': d = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': d = etree.tostring(fns, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close()
