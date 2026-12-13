# Extract the vetted notes and their Hebrew anchors from a (linked) KDP Word file.
import zipfile, re, json, sys
from lxml import etree
W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
R = '{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def isb(r):
    rp = r.find(W + 'rPr'); b = rp.find(W + 'b') if rp is not None else None
    return b is not None and b.get(W + 'val', '1') not in ('0', 'false')
def extract(path):
    z = zipfile.ZipFile(path)
    rels = {}
    if 'word/_rels/footnotes.xml.rels' in z.namelist():
        for r in etree.fromstring(z.read('word/_rels/footnotes.xml.rels')): rels[r.get('Id')] = r.get('Target')
    fx = etree.fromstring(z.read('word/footnotes.xml')); notes = {}
    for fn in fx.iter(W + 'footnote'):
        fid = int(fn.get(W + 'id'))
        if fid < 1: continue
        paras = []
        for p in fn.iter(W + 'p'):
            rich = []
            for el in p:
                if el.tag == W + 'r':
                    t = ''.join(x.text or '' for x in el.iter(W + 't'))
                    if t: rich.append({'text': t, 'bold': isb(el), 'href': None})
                elif el.tag == W + 'hyperlink':
                    u = rels[el.get(R + 'id')]
                    for r in el.iter(W + 'r'):
                        t = ''.join(x.text or '' for x in r.iter(W + 't'))
                        if t: rich.append({'text': t, 'bold': isb(r), 'href': u})
            # merge adjacent runs of identical style
            m = []
            for r in rich:
                if m and m[-1]['bold'] == r['bold'] and m[-1]['href'] == r['href']: m[-1]['text'] += r['text']
                else: m.append(dict(r))
            if m and m[0]['text'].startswith(' ') and not m[0]['bold'] and not m[0]['href']:
                m[0]['text'] = m[0]['text'].lstrip()
                if not m[0]['text']: m = m[1:]
            if m: paras.append(m)
        notes[fid] = paras
    dx = etree.fromstring(z.read('word/document.xml')); anchors = []
    for pi, p in enumerate(dx.iter(W + 'p')):
        text = ''; refs = []
        for el in p.iter(W + 't', W + 'footnoteReference', W + 'tab'):
            if el.tag == W + 't': text += el.text or ''
            elif el.tag == W + 'tab': text += '\t'
            else: refs.append((int(el.get(W + 'id')), len(text)))
        for fid, pos in refs: anchors.append({'fid': fid, 'para': pi, 'pos': pos, 'ptext': text})
    return notes, anchors
if __name__ == '__main__':
    n, a = extract(sys.argv[1])
    print(len(n), len(a)); print(json.dumps(a[0], ensure_ascii=False)[:600]); print(json.dumps(n[a[0]['fid']], ensure_ascii=False)[:600])
