# Add Sefaria hyperlinks to the source refs in a Word file's footnotes. The visible text and formatting are unchanged:
# each ref's own words become the link (to the text with Sefaria's connections panel open).
import sys, zipfile, copy, json, re
sys.path.insert(0, '/tmp/claude-0/links')
from lxml import etree
import final
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
R = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
PR = 'http://schemas.openxmlformats.org/package/2006/relationships'
q = lambda t: '{%s}%s' % (W, t)
def split_run(r, k):
    """split run r (single w:t) at char k; returns (left, right)"""
    t = r.find(q('t')); s = t.text or ''
    r2 = copy.deepcopy(r)
    t.text = s[:k]; r2.find(q('t')).text = s[k:]
    for x in (t, r2.find(q('t'))): x.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    r.addnext(r2); return r, r2
def process(src, dst, report):
    zin = zipfile.ZipFile(src)
    fx = etree.fromstring(zin.read('word/footnotes.xml'))
    relname = 'word/_rels/footnotes.xml.rels'
    rels = etree.fromstring(zin.read(relname)) if relname in zin.namelist() else etree.Element('{%s}Relationships' % PR, nsmap={None: PR})
    existing = {r.get('Id') for r in rels}
    n = 0; urlid = {}
    for fn in fx.iter(q('footnote')):
        fid = fn.get(q('id'))
        if int(fid) < 1: continue
        for p in fn.iter(q('p')):
            runs = [r for r in p if r.tag == q('r')]
            # only plain runs: one w:t or none
            text = ''.join(''.join(t.text or '' for t in r.iter(q('t'))) for r in runs)
            L = final.links(text)
            for s, e, ref, kind in L:
                report.append({'fn': fid, 'span': text[s:e], 'ref': ref, 'kind': kind})
            todo = [(s, e, ref) for s, e, ref, kind in L if ref]
            for s, e, ref in reversed(todo):
                # locate runs covering [s,e)
                runs = [r for r in p if r.tag == q('r')]
                pos = 0; inside = []
                for r in list(runs):
                    ts = r.findall(q('t'))
                    if len(ts) > 1: raise RuntimeError('multi-t run')
                    ln = len(ts[0].text or '') if ts else 0
                    a, b = pos, pos + ln
                    if ln and b > s and a < e:
                        if a < s: _, r = split_run(r, s - a); a = s
                        if b > e: r, _ = split_run(r, e - a); b = e
                        inside.append(r)
                    pos += ln
                if ''.join(r.find(q('t')).text for r in inside) != text[s:e]: raise RuntimeError('span mismatch ' + text[s:e])
                u = final.url(ref) + '?lang=bi&with=all'
                if u not in urlid:
                    rid = 'rIdSef%d' % (len(urlid) + 1)
                    while rid in existing: rid += 'x'
                    urlid[u] = rid
                    el = etree.SubElement(rels, '{%s}Relationship' % PR)
                    el.set('Id', rid); el.set('Type', R + '/hyperlink'); el.set('Target', u); el.set('TargetMode', 'External')
                h = etree.Element(q('hyperlink')); h.set('{%s}id' % R, urlid[u]); h.set(q('history'), '1')
                inside[0].addprevious(h)
                for r in inside: h.append(r)
                n += 1
    zout = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
    for item in zin.infolist():
        if item.filename == 'word/footnotes.xml': zout.writestr(item, etree.tostring(fx, xml_declaration=True, encoding='UTF-8', standalone=True))
        elif item.filename == relname: zout.writestr(item, etree.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True))
        else: zout.writestr(item, zin.read(item.filename))
    if relname not in zin.namelist():
        zout.writestr(relname, etree.tostring(rels, xml_declaration=True, encoding='UTF-8', standalone=True))
    zout.close()
    return n
if __name__ == '__main__':
    rep = []
    print(process(sys.argv[1], sys.argv[2], rep))
    json.dump(rep, open(sys.argv[3], 'w'), ensure_ascii=False, indent=0)
