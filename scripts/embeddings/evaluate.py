#!/usr/bin/env python3
"""How well do Gemini-embedding neighbours find the HaMafteach HaShalem parallels, against the published ML parallels?
usage: evaluate.py vectors.jsonl dist/library  -> prints the table and writes neighbours.json (top 20 per passage)."""
import base64, glob, json, sys
import numpy as np
V, LIB = sys.argv[1], sys.argv[2]
refs, M = [], []
for l in open(V):
    d = json.loads(l); refs.append(d['ref']); M.append(np.frombuffer(base64.b64decode(d['v']), dtype=np.int8))
M = np.array(M, dtype=np.float32); M /= np.linalg.norm(M, axis=1, keepdims=True); idx = {r: i for i, r in enumerate(refs)}
def sec(r):   # labels and ML links may point to a paragraph; compare at the passage level
    if r in idx: return r
    for cut in (r.rsplit(':', 1)[0], r.rsplit(' ', 1)[0]):
        if cut in idx: return cut
    return None
labels, ml = {}, {}
for f in glob.glob(f'{LIB}/mafteach/*.json'):
    for r, e in json.load(open(f)).get('passages', {}).items():
        s = sec(r); L = {sec(x[0]) for x in e.get('p', [])} - {None, s}
        if s and L: labels[s] = L
for f in glob.glob(f'{LIB}/ml-parallels/*.json'):
    for r, items in json.load(open(f)).get('passages', {}).items():
        s = sec(r)
        if s: ml[s] = [t for t in dict.fromkeys(sec(x[0]) for x in items) if t and t != s]
S = M @ M.T; np.fill_diagonal(S, -1)
nb = {r: [refs[j] for j in np.argsort(-S[i])[:20]] for i, r in enumerate(refs)}
def score(get, k):
    p = r = n = 0
    for s, L in labels.items():
        got = get(s)
        if got is None: continue
        n += 1; top = got[:k]; p += len(set(top) & L) / k; r += len(set(got[:20]) & L) / len(L)
    return n, p / max(n, 1), r / max(n, 1)
both = lambda s: list(dict.fromkeys([x for pair in zip(ml.get(s, []), nb.get(s, [])) for x in pair] + nb.get(s, [])))
rows = [('embeddings', lambda s: nb.get(s)), ('published ML parallels', lambda s: ml.get(s)), ('ML + embeddings, interleaved', lambda s: both(s) if s in nb else None)]
for name, get in rows:
    n, p, r = score(get, 10); print(f'{name:32s} passages {n:5d}  precision@10 {p:.3f}  recall@20 {r:.3f}')
json.dump({r: [[x, round(float(S[idx[r], idx[x]]), 3)] for x in v] for r, v in nb.items()}, open('neighbours.json', 'w'), ensure_ascii=False)
