# -*- coding: utf-8 -*-
"""Build the corrected Resisei Layla Vol I KDP docx (siman 30) and a Hebrew-only siman 30 docx with Hebrew notes.
usage: build30.py <src.docx> <out_en.docx> <out_he.docx>"""
import sys, re, copy, zipfile, shutil
from lxml import etree
sys.path.insert(0, '/tmp/claude-0/rl/w')
from notes30 import NEW, HE_OLD
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
q = lambda t: '{%s}%s' % (W, t)
src, out_en, out_he = sys.argv[1:4]
z = zipfile.ZipFile(src)
FILES = [(it.filename, z.read(it.filename)) for it in z.infolist()]
doc = etree.fromstring(z.read('word/document.xml'))
fns = etree.fromstring(z.read('word/footnotes.xml'))
body = doc.find(q('body'))
paras = [p for p in body.iter(q('p')) if p.getparent().tag == q('body')]
# map python-docx paragraph index (body-level paragraphs, tables excluded) -> element
pidx = {i: p for i, p in enumerate(paras)}

def rtext(r): return ''.join(t.text or '' for t in r.findall(q('t')))
def fn_xml(fid, segs, rtl=False):
    f = etree.SubElement(fns, q('footnote')); f.set(q('id'), str(fid))
    p = etree.SubElement(f, q('p')); pp = etree.SubElement(p, q('pPr'))
    etree.SubElement(pp, q('pStyle')).set(q('val'), 'FootnoteText')
    if rtl: etree.SubElement(pp, q('bidi'))
    else: etree.SubElement(pp, q('bidi')).set(q('val'), '0')
    r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr')); etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
    etree.SubElement(r, q('footnoteRef'))
    r = etree.SubElement(p, q('r')); t = etree.SubElement(r, q('t')); t.text = ' '; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    for text, bold in segs:
        r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr'))
        fo = etree.SubElement(rp, q('rFonts'))
        for a in ('ascii', 'hAnsi', 'eastAsia', 'cs'): fo.set(q(a), 'Times New Roman')
        if bold: etree.SubElement(rp, q('b')); etree.SubElement(rp, q('bCs'))
        sz = '19' if rtl else '17'
        etree.SubElement(rp, q('sz')).set(q('val'), sz); etree.SubElement(rp, q('szCs')).set(q('val'), sz)
        if rtl: etree.SubElement(rp, q('rtl')); etree.SubElement(rp, q('lang')).set(q('bidi'), 'he-IL')
        else: etree.SubElement(rp, q('rtl')).set(q('val'), '0'); etree.SubElement(rp, q('lang')).set(q('val'), 'en-US')
        t = etree.SubElement(r, q('t')); t.text = text; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    return f

def ref_run(fid, like):
    r = etree.Element(q('r')); rp = etree.SubElement(r, q('rPr'))
    etree.SubElement(rp, q('rStyle')).set(q('val'), 'FootnoteReference')
    fo = etree.SubElement(rp, q('rFonts'))
    for a in ('ascii', 'hAnsi', 'eastAsia', 'cs'): fo.set(q(a), 'Times New Roman')
    etree.SubElement(rp, q('sz')).set(q('val'), '19'); etree.SubElement(rp, q('szCs')).set(q('val'), '19'); etree.SubElement(rp, q('rtl'))
    etree.SubElement(r, q('footnoteReference')).set(q('id'), str(fid))
    return r

def insert_after(p, phrase, occ, fid):
    """split the run holding the end of the occurrence of phrase and put a footnote reference after it"""
    runs = [r for r in p.iter(q('r')) if r.find(q('t')) is not None]
    full = ''.join(rtext(r) for r in runs)
    pos = -1
    for _ in range(occ + 1):
        pos = full.find(phrase, pos + 1)
        if pos < 0: raise SystemExit('anchor not found: ' + phrase)
    end = pos + len(phrase)
    # keep a combining mark that follows (nikkud split across runs)
    acc = 0
    for r in runs:
        t = rtext(r);
        if acc < end <= acc + len(t):
            k = end - acc
            head, tail = t[:k], t[k:]
            ts = r.findall(q('t'))
            for x in ts[1:]: r.remove(x)
            ts[0].text = head; ts[0].set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
            nr = ref_run(fid, r); r.addnext(nr)
            if tail:
                r2 = copy.deepcopy(r); r2.find(q('t')).text = tail; nr.addnext(r2)
            return
        acc += len(t)
    raise SystemExit('run not found: ' + phrase)

# 1. paragraph 900: bring the bracketed translation into the edition's " – " style
p900 = pidx[900]
fix = {'– ': '', 'וְנֶאֱמַר עַל זֶה: "וְהָיָה בְּהָנִיחַ וְגוֹמֵר': '[וְנֶאֱמַר עַל זֶה: "וְהָיָה בְּהָנִיחַ וְגוֹמֵר',
       '", [[And concerning this Scripture states: "And it shall be when Hashem has given you rest, etc." (Deuteronomy 25:19),] ': '", – And concerning this Scripture states: "And it shall be when Hashem has given you rest, etc." (Deuteronomy 25:19), ',
       'ֹ, [': 'ֹ, – ', 'for beforehand a person must strive to eradicate the seven corrupt emotional traits manifest in his conscious heart,] ': 'for beforehand a person must strive to eradicate the seven corrupt emotional traits manifest in his conscious heart, ',
       ' [so that he never comes, Heaven forbid, to any actual sin in deed,] ': ' – so that he never comes, Heaven forbid, to any actual sin in deed, ',
       'ֹ; [': 'ֹ; – ', 'nor unto conscious sinful fantasies within his heart;] ': 'nor unto conscious sinful fantasies within his heart; ',
       ']. [and once pure of that, he may then exert himself to blot out from the depths of his soul the root fantasies of vanity].': ']. – and once pure of that, he may then exert himself to blot out from the depths of his soul the root fantasies of vanity.'}
for r in p900.iter(q('r')):
    t = r.find(q('t'))
    if t is not None and t.text in fix: t.text = fix[t.text]

# 2. new notes
_old = [int(fr.get(q('id'))) for i in range(876, 903) for fr in pidx[i].iter(q('footnoteReference'))]
_before = sum(1 for i in range(0, 876) for _ in pidx[i].iter(q('footnoteReference')))
HE_OLD = {_old[k]: v for k, v in zip(range(12), [HE_OLD[x] for x in sorted(HE_OLD)])}
for e in NEW:
    for seg in e[3]:
        pass
NEW = [(a, b, c, [(t.replace('See note 411.', 'See note %d.' % (_before + 1)), bo) for t, bo in en], he) for a, b, c, en, he in NEW]
nid = max(int(f.get(q('id'))) for f in fns.findall(q('footnote'))) + 1
he_notes = {}
for (pi, phrase, occ, en, he) in NEW:
    fn_xml(nid, en); insert_after(pidx[pi], phrase, occ, nid); he_notes[nid] = he; nid += 1

def write(dst, d, f):
    zo = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for name, data in FILES:
        if name == 'word/document.xml': data = etree.tostring(d, xml_declaration=True, encoding='UTF-8', standalone=True)
        if name == 'word/footnotes.xml': data = etree.tostring(f, xml_declaration=True, encoding='UTF-8', standalone=True)
        zo.writestr(name, data)
    zo.close()
write(out_en, doc, fns)

# display numbers of siman 30 notes in order (for the report)
order = []
for i in range(876, 903):
    for fr in pidx[i].iter(q('footnoteReference')): order.append(int(fr.get(q('id'))))
print('siman 30 notes now', len(order), 'displayed', _before + 1, '-', _before + len(order))

# 3. Hebrew-only siman 30: keep the siman's heading and Hebrew runs, drop English runs, Hebrew notes
hdoc = copy.deepcopy(doc); hfns = copy.deepcopy(fns)
hbody = hdoc.find(q('body')); hparas = [p for p in hbody if p.tag == q('p')]
allp = [p for p in hbody.iter(q('p')) if p.getparent().tag == q('body')]
keep = set(range(870, 903))
sect = hbody.find(q('sectPr'))
for i, p in enumerate(allp):
    if i not in keep: hbody.remove(p)
for tbl in hbody.findall(q('tbl')): hbody.remove(tbl)
# heading paragraphs before 876: keep only those mentioning SIMAN 30
for p in [p for p in hbody if p.tag == q('p')][:6]:
    t = ''.join(p.itertext())
    if t.strip() and 'SIMAN 30' not in t.upper() and 'Amalek' not in t and 'ל' not in t: hbody.remove(p)
heb = re.compile('[֐-׿]')
for p in hbody.iter(q('p')):
    pp = p.find(q('pPr'))
    if pp is not None and pp.find(q('bidi')) is not None: pp.find(q('bidi')).set(q('val'), '1')
    elif pp is not None: etree.SubElement(pp, q('bidi'))
    for r in list(p.iter(q('r'))):
        if r.find(q('footnoteReference')) is not None: continue
        t = rtext(r)
        if not t: continue
        if not heb.search(t):
            # English run: keep only Hebrew punctuation it opens with (quote/comma) and drop the translation
            lead = re.match(r'^[",.:;\]\)\s]*', t).group(0)
            lead = lead.replace('–', '').rstrip()
            if lead and lead.strip(): r.find(q('t')).text = lead + ' '; [r.remove(x) for x in r.findall(q('t'))[1:]]
            else: r.getparent().remove(r)
        elif re.search('[A-Za-z]', t):
            r.find(q('t')).text = ''.join(ch for ch in t.split(' – ')[0])
# Hebrew notes
for f in list(hfns.findall(q('footnote'))):
    fid = int(f.get(q('id')))
    if fid in HE_OLD or fid in he_notes: hfns.remove(f)
for fid, segs in list(HE_OLD.items()) + list(he_notes.items()):
    f = fn_xml(fid, segs, rtl=True); fns.remove(f); hfns.append(f)
write(out_he, hdoc, hfns)
print('ok')

# 4. cleaner Hebrew-only siman 30: rebuild each paragraph from its Hebrew runs and note references
hdoc = etree.fromstring(zipfile.ZipFile(out_he).read('word/document.xml'))
src_doc = etree.fromstring(zipfile.ZipFile(out_en).read('word/document.xml'))
sb = src_doc.find(q('body')); sp = [p for p in sb if p.tag == q('p')]
hb = hdoc.find(q('body'))
for el in list(hb):
    if el.tag != q('sectPr'): hb.remove(el)
sect = hb.find(q('sectPr'))
def heb_par(text_runs, bold=False, size='26', center=False):
    p = etree.Element(q('p')); pp = etree.SubElement(p, q('pPr')); etree.SubElement(pp, q('bidi'))
    etree.SubElement(pp, q('spacing')).set(q('after'), '160')
    etree.SubElement(pp, q('jc')).set(q('val'), 'center' if center else 'both')
    for kind, val in text_runs:
        if kind == 'ref': p.append(ref_run(val, None)); continue
        r = etree.SubElement(p, q('r')); rp = etree.SubElement(r, q('rPr'))
        fo = etree.SubElement(rp, q('rFonts'))
        for a in ('ascii', 'hAnsi', 'eastAsia', 'cs'): fo.set(q(a), 'Times New Roman')
        if bold: etree.SubElement(rp, q('b')); etree.SubElement(rp, q('bCs'))
        etree.SubElement(rp, q('sz')).set(q('val'), size); etree.SubElement(rp, q('szCs')).set(q('val'), size)
        etree.SubElement(rp, q('rtl')); etree.SubElement(rp, q('lang')).set(q('bidi'), 'he-IL')
        t = etree.SubElement(r, q('t')); t.text = val; t.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    return p
hb.insert(0, heb_par([('t', 'רְסִיסֵי לַיְלָה — סִימָן ל׳')], bold=True, size='36', center=True))
hb.insert(1, heb_par([('t', 'זְכִירַת עֲמָלֵק וּמְחִיָּתוֹ')], bold=True, size='28', center=True))
k = 2
for i in range(876, 901):
    p = sp[i]
    toks = []
    for r in p.iter(q('r')):
        fr = r.find(q('footnoteReference'))
        if fr is not None: toks.append(('ref', int(fr.get(q('id'))))); continue
        t = rtext(r)
        if heb.search(t):
            t = t.split(' – ')[0] if re.search('[A-Za-z]', t) else t
            toks.append(('t', t))
        else:
            m = re.match(r'^\s*([",.:;\)\]]+)', t)          # closing punctuation that belongs to the Hebrew
            if m: toks.append(('t', m.group(1)))
            toks.append(('sep', None))
            if re.search(r'\s"$', t): toks.append(('t', '"'))   # opening quote of the next Hebrew phrase
    if not any(x[0] == 't' for x in toks): continue
    out = []; buf = ''
    for kind, val in toks:
        if kind == 't':
            if out and out[-1][0] == 'ref' and not buf and re.match('[\u05D0-\u05EA(\\[]', val): buf = ' '
            buf += val
        elif kind == 'sep':
            if not buf.endswith(' '): buf += ' '
        else:
            out.append(('t', buf.rstrip())); out.append(('ref', val)); buf = ''
    out.append(('t', buf.rstrip()))
    cleaned = []
    for kind, val in out:
        if kind == 't':
            lead = val.startswith(' ')
            val = re.sub(r'\s*–\s*', ' ', val); val = re.sub(r' {2,}', ' ', val)
            val = re.sub(r'\(\s+', '(', val); val = re.sub(r'\s+\)', ')', val); val = re.sub(r'\s+([,.;:])', r'\1', val)
            val = re.sub(r'"\s+"', '" "', val); val = re.sub(r'^\s+(["\],.;:)])', r'\1', val)
            if lead and val and not val.startswith(' ') and re.match('[\u05D0-\u05EA(\\[]', val): val = ' ' + val
        cleaned.append((kind, val))
    hb.insert(k, heb_par(cleaned)); k += 1
FILES2 = [(n, d) for n, d in zipfile.ZipFile(out_he).infolist() and [(it.filename, zipfile.ZipFile(out_he).read(it.filename)) for it in zipfile.ZipFile(out_he).infolist()]]
zo = zipfile.ZipFile(out_he + '.tmp', 'w', zipfile.ZIP_DEFLATED)
for n, d in FILES2:
    if n == 'word/document.xml': d = etree.tostring(hdoc, xml_declaration=True, encoding='UTF-8', standalone=True)
    zo.writestr(n, d)
zo.close(); shutil.move(out_he + '.tmp', out_he)
print('hebrew rebuilt')
