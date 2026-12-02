#!/usr/bin/env python3
"""The meaning check: a quotation candidate is kept only when the outside passage is also close in meaning (bge-m3 cosine)
to the library paragraph that quotes or cites the shared source.
usage: meaning-check.py candidates-bge.jsonl <min cosine> [<same-teaching cosine>]  -> sources/mafteach/quote-parallels.json"""
import base64, glob, json, os, sys
import numpy as np
V, MIN = sys.argv[1], float(sys.argv[2]); TEACH = float(sys.argv[3]) if len(sys.argv) > 3 else 9
vec = {}
for l in open(V):
    d = json.loads(l); v = np.frombuffer(base64.b64decode(d['v']), dtype=np.int8).astype(np.float32); vec[d['ref']] = v / (np.linalg.norm(v) or 1)
cand = json.load(open('sources/mafteach/quote-candidates.json'))['passages']
paras = {}
for f in glob.glob('dist/library/accuracy/connections/*.json') + glob.glob('dist/library/accuracy/created/*.json'):
    for sec, placed in json.load(open(f)).items():
        if sec in cand:
            for n, items in placed.items():
                if n != '?':
                    for x in items: paras.setdefault((sec, x[0]), []).append(n)
out, scored = {}, []
for sec, items in cand.items():
    keep = []
    for x in items:
        if x[0].split(' ')[0] == x[3].split(' ')[0] and x[0].rsplit(' ', 1)[0].split(',')[0] == x[3].rsplit(' ', 1)[0].split(',')[0]: continue   # the outside text is the cited source itself
        o = vec.get('out|' + x[0]); ps = [vec[k] for n in paras.get((sec, x[3]), []) if (k := f'lib|{sec}#{n}') in vec]
        if o is None or not ps: continue
        c = max(float(p @ o) for p in ps); scored.append((c, sec, x))
        if c >= MIN: keep.append((c, x))
    keep.sort(key=lambda t: -t[0]); seen = set(); keep = [t for t in keep if not (tuple(np.round(vec['out|' + t[1][0]][:8], 3)) in seen or seen.add(tuple(np.round(vec['out|' + t[1][0]][:8], 3))))]   # one copy of texts printed twice (e.g. Derush al HaTorah)
    if keep: out[sec] = [x[:4] + (['teaching' if c >= TEACH else 'quotes', x[5], round(c, 3)]) for c, x in keep[:4]]
json.dump({'version': '2026-12-01', 'source': 'Quotation candidates that also pass the meaning check (bge-m3 cosine to the citing paragraph)',
           'min_cosine': MIN, 'passages': out}, open(os.environ.get('OUT', 'sources/mafteach/quote-checked.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(sorted(scored, key=lambda t: -t[0]), open('/tmp/claude-0/-home-claude/fa0f85d3-f514-5af8-a7c5-3aa8e0714fa8/scratchpad/scored.json', 'w'), ensure_ascii=False)
cs = np.array([s[0] for s in scored]); print('scored', len(cs), 'quantiles', np.round(np.quantile(cs, [.1, .25, .5, .75, .9]), 3), 'kept passages', len(out), 'links', sum(map(len, out.values())))
