# Build the reader payload for one KDP book: the docx Hebrew word stream (normalized) and every note with its anchor word.
import sys, json, re, gzip
sys.path.insert(0, '/tmp/claude-0/links')
import notes_extract as NE, align as A
def build(docx, key):
    notes, anchors = NE.extract(docx)
    words = []; marks = {}
    from lxml import etree
    import zipfile
    W = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    dx = etree.fromstring(zipfile.ZipFile(docx).read('word/document.xml'))
    order = []
    for p in dx.iter(W + 'p'):
        text = ''; refs = []
        for el in p.iter(W + 't', W + 'footnoteReference', W + 'tab'):
            if el.tag == W + 't': text += el.text or ''
            elif el.tag == W + 'tab': text += ' '
            else: refs.append((int(el.get(W + 'id')), len(text)))
        ws = A.words_with_ends(text)
        base = len(words)
        for fid, pos in refs:
            k = sum(1 for w, e in ws if e <= pos)          # words before the marker in this paragraph
            marks[fid] = base + k - 1                      # anchor: after this global word
            order.append(fid)
        words += [w for w, e in ws]
    out = []
    for i, fid in enumerate(order, 1):
        paras = notes[fid]
        srcs = []
        for p in paras:
            for r in p:
                if r['href'] and r['href'] not in [s['href'] for s in srcs]: srcs.append({'href': r['href'], 'label': r['text']})
        out.append({'n': i, 'fid': fid, 'w': marks[fid], 'ctx': words[max(0, marks[fid] - 5): marks[fid] + 1], 'paragraphs': paras, 'links': srcs})
    return {'book': key, 'words': words, 'notes': out}
if __name__ == '__main__':
    d = build(sys.argv[1], sys.argv[2]); print(len(d['words']), len(d['notes']), d['notes'][0]['ctx'], d['notes'][0]['w'])
