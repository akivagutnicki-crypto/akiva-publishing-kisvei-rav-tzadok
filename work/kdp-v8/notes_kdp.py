"""Mechanical KDP footnote pass on a Word edition (no wording is generated here):
  1. a ref sitting after an English gloss moves to the end of the Hebrew phrase before it;
  2. refs standing together (nothing but spaces between) become one note: the later notes' paragraphs join the first;
  3. a quoted Hebrew window (a quotation whose letters are mostly Hebrew) is removed from the note;
  4. notes are re-set in the house footnote style: bold label (the note's leading bold / linked words), plain body, no links.
usage: notes_kdp.py in.docx out.docx report.json"""
import sys, re, json, zipfile, copy
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'
src, dst, rep = sys.argv[1:4]
z = zipfile.ZipFile(src)
doc = etree.fromstring(z.read('word/document.xml')); fns = etree.fromstring(z.read('word/footnotes.xml'))
HEB = re.compile(r'[א-ת]'); LAT = re.compile(r'[A-Za-z]')
def txt(e): return ''.join(t.text or '' for t in e.iter(q('t')))
def is_ref(r): return r.tag == q('r') and r.find(q('footnoteReference')) is not None
def is_rtl(r):
    x = r.find(q('rPr') + '/' + q('rtl')); return x is not None and x.get(q('val'), '1') not in ('0', 'false')
def blank(r): return r.tag == q('r') and not is_ref(r) and not re.sub(r'[\s‎‏‪-‮—–-]', '', txt(r))
def kind(r):
    if is_ref(r): return 'R'
    if r.tag != q('r'): return 'X'
    if blank(r): return 'S'
    t = txt(r)
    return 'H' if (is_rtl(r) or (HEB.search(t) and not LAT.search(t))) else 'E'
moved = []; merged = []; report = {'moved': 0, 'merged_groups': 0, 'unmovable': [], 'windows_dropped': 0}
N = {f.get(q('id')): f for f in fns.findall(q('footnote'))}
for p in doc.iter(q('p')):
    kids = [k for k in p if k.tag in (q('r'), q('hyperlink'))]
    if not any(is_ref(k) for k in kids): continue
    # 1. move English-anchored refs
    seq = [k for k in p if k.tag == q('r')]
    for r in [k for k in seq if is_ref(k)]:
        prev = r.getprevious()
        while prev is not None and ((prev.tag == q('r') and (blank(prev) or is_ref(prev))) or (prev.tag in (q('bdo'), q('dir')) and not txt(prev).strip())): prev = prev.getprevious()
        if prev is None: continue
        if not (prev.tag in (q('bdo'), q('dir')) or (prev.tag == q('r') and kind(prev) == 'E')): continue
        h = prev.getprevious()
        while h is not None and not (h.tag == q('r') and kind(h) == 'H'): h = h.getprevious()
        if h is None: report['unmovable'].append(r.find(q('footnoteReference')).get(q('id'))); continue
        # place after h and after any refs already there
        tgt = h
        while tgt.getnext() is not None and is_ref(tgt.getnext()): tgt = tgt.getnext()
        p.remove(r); tgt.addnext(r); report['moved'] += 1
    # 2. merge refs standing together
    seq = [k for k in p if k.tag == q('r')]
    i = 0
    while i < len(seq):
        if not is_ref(seq[i]): i += 1; continue
        grp = [seq[i]]; j = i + 1
        while j < len(seq) and (is_ref(seq[j]) or blank(seq[j])):
            if is_ref(seq[j]): grp.append(seq[j])
            j += 1
        # trailing blanks after the last ref are not part of the group
        if len(grp) > 1:
            first = N[grp[0].find(q('footnoteReference')).get(q('id'))]
            for r in grp[1:]:
                fid = r.find(q('footnoteReference')).get(q('id')); f = N.pop(fid)
                for fp in f.findall(q('p')):
                    for fr in fp.iter(q('footnoteRef')): fr.getparent().getparent().remove(fr.getparent())
                    first.append(fp)
                fns.remove(f); p.remove(r)
            # the source comes first, the "Compare" parallel after it
            ps = first.findall(q('p'))
            ptxt = lambda e: ''.join(t.text or '' for t in e.iter(q('t'))).strip()
            if ps and ptxt(ps[0]).startswith('Compare') and any(not ptxt(e).startswith('Compare') for e in ps):
                fr = ps[0].find('.//' + q('footnoteRef')); frun = fr.getparent(); ps[0].remove(frun)
                order = [e for e in ps if not ptxt(e).startswith('Compare')] + [e for e in ps if ptxt(e).startswith('Compare')]
                for e in ps: first.remove(e)
                for e in order: first.append(e)
                pp = order[0].find(q('pPr')); (pp.addnext(frun) if pp is not None else order[0].insert(0, frun))
            report['merged_groups'] += 1
        i = j
# 3+4. re-set every note
RPR = '<w:rPr xmlns:w="%s"><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:sz w:val="17"/><w:szCs w:val="17"/><w:u w:val="none"/><w:b w:val="%d"/><w:bCs w:val="%d"/><w:rtl w:val="0"/></w:rPr>'
PPR = '<w:pPr xmlns:w="%s"><w:pStyle w:val="FootnoteText"/><w:jc w:val="both"/><w:keepNext w:val="0"/><w:keepLines w:val="0"/><w:widowControl w:val="1"/><w:bidi w:val="0"/><w:spacing w:before="0" w:after="60" w:line="236" w:lineRule="exact"/><w:ind w:left="0" w:right="0" w:firstLine="0"/></w:pPr>' % W
REFR = '<w:r xmlns:w="%s"><w:rPr><w:vertAlign w:val="superscript"/><w:sz w:val="17"/><w:szCs w:val="17"/><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman" w:eastAsia="Times New Roman"/><w:color w:val="000000"/><w:u w:val="none"/><w:b w:val="0"/><w:bCs w:val="0"/></w:rPr><w:footnoteRef/></w:r>' % W
QUOTE = re.compile(r'“([^“”]*)”|"([^"]*)"')
def drop_windows(s):
    n = 0
    def f(m):
        nonlocal n
        inner = m.group(1) if m.group(1) is not None else m.group(2)
        h, l = len(HEB.findall(inner)), len(LAT.findall(inner))
        if h >= 3 and h > 2 * l: n += 1; return ''
        return m.group(0)
    s = QUOTE.sub(f, s)
    return re.sub(r'\s{2,}', ' ', s).replace(' .', '.').strip(), n
def run(t, b):
    r = etree.fromstring('<w:r xmlns:w="%s">' % W + (RPR % (W, b, b)) + '<w:t xml:space="preserve"></w:t></w:r>')
    r.find(q('t')).text = t; return r
for fid, f in N.items():
    if int(fid) < 1: continue
    paras = []
    for fp in f.findall(q('p')):
        lab, body, started = '', '', False
        for el in fp:
            if el.tag == q('r') and el.find(q('footnoteRef')) is not None: continue
            if el.tag not in (q('r'), q('hyperlink')): continue
            t = txt(el)
            b = el.tag == q('hyperlink') or (el.find(q('rPr') + '/' + q('b')) is not None and el.find(q('rPr') + '/' + q('b')).get(q('val'), '1') not in ('0', 'false'))
            if not started and (b or not t.strip()) and not (body):
                if t.strip() or lab: lab += t
                continue
            started = True; body += t
        lab = lab.strip()
        if lab and not lab.endswith(('.', ':', '?', '!')): lab = lab.rstrip(' .') + '.'
        lab = re.sub(r'\.\s*\.$', '.', lab)
        body = re.sub(r'^\s*[.:—–-]+\s*', ' ', body) if lab else body
        body, n = drop_windows(body); report['windows_dropped'] += n
        if lab or body: paras.append((lab, body))
    for fp in f.findall(q('p')): f.remove(fp)
    for k, (lab, body) in enumerate(paras):
        fp = etree.SubElement(f, q('p')); fp.append(etree.fromstring(PPR))
        if k == 0: fp.append(etree.fromstring(REFR))
        fp.append(run(' ', 0))
        if lab: fp.append(run(lab, 1))
        if body: fp.append(run((' ' if lab else '') + body, 0))
# strip body hyperlinks (keep their runs)
for h in list(doc.iter(q('hyperlink'))):
    par = h.getparent(); i = par.index(h)
    for k in list(h): par.insert(i, k); i += 1
    par.remove(h)
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    d = z.read(it.filename)
    if it.filename == 'word/document.xml': d = etree.tostring(doc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': d = etree.tostring(fns, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close()
# report residual Hebrew and editorial remarks
META = re.compile(r'Reader|inherited|ZIP|HebrewBooks|Har Bracha|the printed (?:Hebrew|text|edition)|old printing|link|PDF|OCR|scan', re.I)
res = []
for fid, f in N.items():
    if int(fid) < 1: continue
    t = ' ¶ '.join(txt(fp) for fp in f.findall(q('p')))
    if HEB.search(t) or META.search(t): res.append({'id': fid, 'heb': bool(HEB.search(t)), 'meta': bool(META.search(t)), 'text': t.strip()})
report['flag'] = res; report['notes'] = sum(1 for k in N if int(k) > 0)
json.dump(report, open(rep, 'w'), ensure_ascii=False, indent=1)
print({k: (v if not isinstance(v, list) else len(v)) for k, v in report.items()})
