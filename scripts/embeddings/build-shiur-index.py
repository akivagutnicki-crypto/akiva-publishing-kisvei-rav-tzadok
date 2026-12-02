#!/usr/bin/env python3
"""Shiur transcript paragraphs for the fused search: project the bge-m3 vectors with the paragraphs' PCA, keep the first
SD (256) components, renormalize, int8 -> dist/library/meaning/shiurim/. usage: build-shiur-index.py <shiurim-paragraphs.jsonl.gz>
<sources/mafteach/shiurim.json> <shard files...>"""
import base64, gzip, json, os, sys
import numpy as np
M = 'dist/library/meaning'; OUT = M + '/shiurim'; SD = 256
ix = json.load(open(M + '/index.json')); D, F = ix['dims'], ix['full']
P = np.fromfile(M + '/' + ix['pca'], dtype=np.float32).reshape(F, D)[:, :SD]; mean = np.fromfile(M + '/' + ix['mean'], dtype=np.float32)
paras = {}
for l in gzip.open(sys.argv[1]):
    o = json.loads(l); paras[o['ref']] = o
meta = {s['id']: s for s in json.load(open(sys.argv[2]))['shiurim']}
refs, V = [], []
for f in sys.argv[3:]:
    for l in open(f):
        r = json.loads(l)
        if r['ref'] in paras: refs.append(r['ref']); V.append(np.frombuffer(base64.b64decode(r['v']), dtype=np.int8))
order = sorted(range(len(refs)), key=lambda i: refs[i]); refs = [refs[i] for i in order]; V = [V[i] for i in order]
X = np.array(V, dtype=np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
Y = (X - mean) @ P; Y /= np.linalg.norm(Y, axis=1, keepdims=True)
Q = np.clip(np.round(Y * 127), -127, 127).astype(np.int8)
os.makedirs(OUT, exist_ok=True)
per = 9_500_000 // SD; parts = []
for i in range(0, len(Q), per):
    name = f'vectors-{len(parts)}.bin'; Q[i:i + per].tofile(f'{OUT}/{name}'); parts.append(name)
ids = sorted({paras[r]['id'] for r in refs}); si = {s: n for n, s in enumerate(ids)}
heads = sorted({paras[r]['head'] for r in refs}); hi = {h: n for n, h in enumerate(heads)}
shiurs = [{'id': s, 'title': meta.get(s, {}).get('title', s), 'speaker': meta.get(s, {}).get('speaker', ''), 'pdf': meta.get(s, {}).get('pdf', ''),
           'passages': meta.get(s, {}).get('passages', [])} for s in ids]
info = {'shiurs': shiurs, 'heads': heads, 's': [si[paras[r]['id']] for r in refs], 'k': [int(r.rsplit(':', 1)[1]) for r in refs], 'h': [hi[paras[r]['head']] for r in refs]}
json.dump(info, open(f'{OUT}/info.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'count': len(refs), 'dims': SD, 'files': parts, 'info': 'info.json'}, open(f'{OUT}/index.json', 'w'), indent=1)
print('shiur paragraphs', len(refs), 'shiurim', len(ids), 'files', parts, 'info MB', round(os.path.getsize(f'{OUT}/info.json') / 1e6, 1))
