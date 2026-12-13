"""Build a KDP 7x10 interior docx in the house (Pub*) format from a Word edition after the note pass.
Template shell: mc_final.docx (styles, page setup with mirror margins, headers/footers, fonts).
usage: tokdp.py <book.py config> <in.docx> <out.docx>
config: KEY, HEB, ENG, ENG_LINES (title split), DESC, WORK, ROLE(style, text, index) -> 'work'|'part'|'os'|'topic'|'skip'|'body',
        OS_LABEL(text) -> heading text for an os, TOPICS {os heading text: English topic title}"""
import sys, re, copy, zipfile, importlib.util
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
XS = '{http://www.w3.org/XML/1998/namespace}space'
TPL = '/tmp/claude-0/final/mc_final.docx'
cfgf, src, dst = sys.argv[1:4]
sp = importlib.util.spec_from_file_location('c', cfgf); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
tz = zipfile.ZipFile(TPL); tdoc = etree.fromstring(tz.read('word/document.xml')); tps = list(tdoc.iter(q('p')))
sz = zipfile.ZipFile(src); sdoc = etree.fromstring(sz.read('word/document.xml')); sfn = etree.fromstring(sz.read('word/footnotes.xml'))
def txt(e): return ''.join(t.text or '' for t in e.iter(q('t')))
def settext(p, s):
    """Keep the first text run's formatting, put s in it, drop the other runs and bookmarks."""
    for b in list(p):
        if b.tag in (q('bookmarkStart'), q('bookmarkEnd')): p.remove(b)
    rs = [r for r in p.findall(q('r')) if r.find(q('t')) is not None]
    for r in rs[1:]: p.remove(r)
    t = rs[0].find(q('t')); t.text = s; t.set(XS, 'preserve'); return p
def clone(i): return copy.deepcopy(tps[i])
bm = [500000]
def bookmark(p, name):
    bm[0] += 1; s = etree.Element(q('bookmarkStart')); s.set(q('id'), str(bm[0])); s.set(q('name'), name)
    e = etree.Element(q('bookmarkEnd')); e.set(q('id'), str(bm[0]))
    pPr = p.find(q('pPr')); i = 1 if pPr is not None else 0
    p.insert(i, s); p.append(e)
body_out = []; toc = []
def chapter(text, big):
    p = clone(104 if big else 105)
    if big: settext(p, text)
    else:
        # "Os 3   אוֹת ג׳" -> latin run + hebrew run (template para 105 has exactly that shape)
        m = re.match(r'^(.*?)(\s{2,})([֐-׿].*)$', text)
        for b in list(p):
            if b.tag in (q('bookmarkStart'), q('bookmarkEnd')): p.remove(b)
        rs = [r for r in p.findall(q('r'))]
        if m: rs[0].find(q('t')).text = m.group(1) + m.group(2); rs[1].find(q('t')).text = m.group(3)
        else: rs[0].find(q('t')).text = text; p.remove(rs[1])
    name = 'KDP%05d' % len(body_out); bookmark(p, name); body_out.append(p); return name
def topic(text):
    p = settext(clone(106), text); name = 'KDP%05d' % len(body_out); bookmark(p, name); body_out.append(p); return name
BODYPPR = tps[107].find(q('pPr'))
REFRPR = tdoc.find('.//' + q('footnoteReference')).getparent().find(q('rPr'))
def bodypara(p):
    np = etree.Element(q('p')); np.append(copy.deepcopy(BODYPPR))
    for el in p:
        if el.tag == q('pPr'): continue
        if el.tag in (q('bookmarkStart'), q('bookmarkEnd'), q('proofErr')): continue
        e = copy.deepcopy(el)
        for r in ([e] if e.tag == q('r') else list(e.iter(q('r')))):
            if r.find(q('footnoteReference')) is not None:
                old = r.find(q('rPr'))
                if old is not None: r.remove(old)
                r.insert(0, copy.deepcopy(REFRPR)); continue
            rp = r.find(q('rPr'))
            if rp is None: rp = etree.Element(q('rPr')); r.insert(0, rp)
            for tag in ('sz', 'szCs', 'rStyle', 'color', 'highlight', 'shd'):
                for x in rp.findall(q(tag)): rp.remove(x)
            if rp.find(q('rFonts')) is None:
                f = etree.SubElement(rp, q('rFonts'))
                for a in ('ascii', 'hAnsi', 'cs', 'eastAsia'): f.set(q(a), 'Times New Roman')
            etree.SubElement(rp, q('color')).set(q('val'), '000000')
            etree.SubElement(rp, q('sz')).set(q('val'), '19'); etree.SubElement(rp, q('szCs')).set(q('val'), '19')
        np.append(e)
    body_out.append(np)
# walk the source
sps = [p for p in sdoc.find(q('body')) if p.tag == q('p')]
sty = lambda p: (p.find(q('pPr') + '/' + q('pStyle')).get(q('val')) if p.find(q('pPr') + '/' + q('pStyle')) is not None else '')
started = False; nos = 0
if hasattr(C, 'BIGTITLE'): toc.append((0, C.BIGTITLE, chapter(C.BIGTITLE, True)))
for i, p in enumerate(sps):
    t = txt(p).strip(); s = sty(p)
    if i in getattr(C, 'WORKS_AT', {}): toc.append((0, C.WORKS_AT[i], chapter(C.WORKS_AT[i], True)))
    if i in getattr(C, 'INSERT', {}): toc.append((1, C.INSERT[i], topic(C.INSERT[i])))
    role = C.ROLE(s, t, i)
    if role == 'skip' or (not t and role != 'body'): continue
    if role == 'body' and not t and p.find('.//' + q('footnoteReference')) is None: continue
    if role == 'work':
        toc.append((0, t if not hasattr(C, 'WORKNAME') else C.WORKNAME(t), chapter(C.WORKNAME(t) if hasattr(C, 'WORKNAME') else t, True)))
    elif role == 'part':
        toc.append((0, C.PARTNAME(t), chapter(C.PARTNAME(t), False)))
    elif role == 'os':
        nos += 1; lab = C.OS_LABEL(t); nm = chapter(lab, False)
        tp = C.TOPICS.get(t) if hasattr(C, 'TOPICS') else None
        if tp is None and hasattr(C, 'TOPIC_AT'): tp = C.TOPIC_AT(t, i)
        short = re.split(r'\s{2,}', lab)[0]
        if tp: topic(tp); toc.append((1, f'{short}: {tp}', nm))
        else: toc.append((1, short, nm))
    elif role == 'sub':
        topic(C.SUBHEAD(t) if hasattr(C, 'SUBHEAD') else t)
    elif role == 'topic':
        _h = C.SUBHEAD(t) if hasattr(C, 'SUBHEAD') else t; toc.append((2, _h, topic(_h)))
    else: bodypara(p)
# assemble the document from the template shell
body = tdoc.find(q('body')); old = list(body)
front = [copy.deepcopy(x) for x in old[:13]]       # PubFront 0-5, BookFront 6-12 (12 carries the section break)
front[0] = settext(front[0], C.HEB);
p1 = front[1]
for b in list(p1):
    if b.tag in (q('bookmarkStart'), q('bookmarkEnd')): p1.remove(b)
r0 = p1.find(q('r')); rpr = copy.deepcopy(r0.find(q('rPr')))
for r in p1.findall(q('r')): p1.remove(r)
nr = etree.SubElement(p1, q('r'))
if rpr is not None: nr.append(rpr)
for k, ln in enumerate(C.ENG_LINES):
    if k: etree.SubElement(nr, q('br'))
    t = etree.SubElement(nr, q('t')); t.text = ln; t.set(XS, 'preserve')
settext(front[2], getattr(C, 'SUBTITLE', 'Interlinear Translation with Annotated Footnotes'))
settext(front[6], C.ENG); settext(front[8], C.DESC)
contents_title = copy.deepcopy(old[13]); tocproto = {lvl: copy.deepcopy(tps[k]) for lvl, k in ((0, 14), (1, 15), (2, 16))}
sect_contents = copy.deepcopy(tps[103]); final_sect = copy.deepcopy(old[-1])
for x in old: body.remove(x)
for x in front: body.append(x)
body.append(contents_title)
for lvl, title, name in toc:
    p = copy.deepcopy(tocproto[min(lvl, 2)])
    rs = [r for r in p.iter(q('r')) if r.find(q('t')) is not None]
    rs[0].find(q('t')).text = title
    for r in rs[1:-1]: r.getparent().remove(r)
    fs = p.find('.//' + q('fldSimple'))
    if fs is not None: fs.set(q('instr'), f' PAGEREF {name} \\h ')
    body.append(p)
body.append(sect_contents)
for x in body_out: body.append(x)
body.append(final_sect)
# footnotes: book's notes, template separators
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
hdr = tz.read('word/headerPublishing.xml').decode().replace('Machshavos Charutz and Poked Akarim', C.ENG)
for it in tz.infolist():
    d = tz.read(it.filename)
    if it.filename == 'word/document.xml': d = etree.tostring(tdoc, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/footnotes.xml': d = etree.tostring(sfn, xml_declaration=True, encoding='UTF-8', standalone=True)
    elif it.filename == 'word/_rels/footnotes.xml.rels': d = b'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"/>'
    elif it.filename == 'word/headerPublishing.xml': d = hdr.encode()
    elif it.filename == 'docProps/core.xml': d = re.sub(rb'<dc:title>.*?</dc:title>', b'<dc:title>' + C.ENG.encode() + b'</dc:title>', d)
    out.writestr(it, d)
out.close()
print('built', dst, len(body_out), 'body paragraphs,', len(toc), 'contents entries,', nos, 'os')
