#!/usr/bin/env python3
"""Texts for the meaning check of the quotation candidates (sources/mafteach/quote-candidates.json):
each outside candidate passage ("out|<ref>") and each library paragraph that quotes or cites the shared source ("lib|<section>#<n>").
usage: prep-candidates.py <site library dir> genre-corpus.jsonl.gz <out.jsonl.gz>"""
import glob, gzip, json, os, re, sys
LIB, CORPUS, OUT = sys.argv[1:4]
cand = json.load(open('sources/mafteach/quote-candidates.json'))['passages']
want_out = {x[0] for v in cand.values() for x in v}
want = {}   # section -> set of sources it shares
for sec, v in cand.items(): want.setdefault(sec, set()).update(x[3] for x in v)
paras = {}  # section -> {n: [sources]}
for f in glob.glob('dist/library/accuracy/connections/*.json') + glob.glob('dist/library/accuracy/created/*.json'):
    for sec, placed in json.load(open(f)).items():
        if sec not in want: continue
        for n, items in placed.items():
            if n == '?': continue
            for x in items:
                if x[0] in want[sec]: paras.setdefault(sec, {}).setdefault(n, []).append(x[0])
strip = lambda s: re.sub(r'\s+', ' ', re.sub(r'[^א-ת"\' .,:;?!()-]', ' ', re.sub(r'[֑-ׇ]', '', re.sub(r'<[^>]+>', ' ', s or '')))).strip()
def leaves(n, out):
    if isinstance(n, list):
        for x in n: leaves(x, out)
    elif isinstance(n, dict):
        if n.get('ref') and n.get('id') is not None:
            if isinstance(n.get('shape'), list):
                for c in range(len(n['shape'])): out.append({'ref': f"{n['ref']} {c + 1}", 'id': f"{n['id']}-{c + 1}", 'chapter': True})
            else: out.append(n)
        for v in n.values():
            if isinstance(v, (dict, list)): leaves(v, out)
lines = []
for book in json.load(open(f'{LIB}/data/catalog.json')):
    d = f"{LIB}/data/{book['slug']}"
    if not os.path.exists(f'{d}/toc.json'): continue
    al = []; leaves(json.load(open(f'{d}/toc.json'))['toc'], al); plain = {n['ref'] for n in al if not n.get('chapter')}
    for n in {n['ref']: n for n in al if not n.get('chapter') or n['ref'] not in plain}.values():
        if n['ref'] not in paras or not os.path.exists(f"{d}/{n['id']}.json"): continue
        data = [p for p in json.load(open(f"{d}/{n['id']}.json")) if not (isinstance(p, dict) and p.get('h') is not None and not p.get('p') and not p.get('he'))]
        for k, p in enumerate(data):
            num = str(p.get('n', k + 1)) if isinstance(p, dict) else str(k + 1)
            if num not in paras[n['ref']]: continue
            he = p if isinstance(p, str) else ' '.join(x[0] if isinstance(x, list) else str(x) for x in p['p']) if isinstance(p.get('p'), list) else p.get('he', '')
            lines.append(json.dumps({'ref': f"lib|{n['ref']}#{num}", 'he': strip(he)[:1500]}, ensure_ascii=False))
nlib = len(lines)
for l in gzip.open(CORPUS):
    e = json.loads(l)
    if e['ref'] in want_out: lines.append(json.dumps({'ref': 'out|' + e['ref'], 'he': strip(e['he'])[:1500]}, ensure_ascii=False))
gzip.open(OUT, 'wt').write('\n'.join(lines))
print('library paragraphs', nlib, 'outside passages', len(lines) - nlib, 'chars', sum(len(json.loads(x)['he']) for x in lines))
