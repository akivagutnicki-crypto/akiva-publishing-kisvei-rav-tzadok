#!/usr/bin/env python3
"""HaMafteach topic lines for the fused meaning search: project the bge-m3 line vectors with the paragraphs' PCA
(dist/library/meaning/pca.bin, mean.bin) so one question vector scores both, quantize to int8, write
dist/library/meaning/lines/. usage: build-lines-index.py <maflines.jsonl.gz> <shard files...>"""
import base64, gzip, json, os, sys
import numpy as np
M = 'dist/library/meaning'; OUT = M + '/lines'
ix = json.load(open(M + '/index.json')); D, F = ix['dims'], ix['full']
P = np.fromfile(M + '/' + ix['pca'], dtype=np.float32).reshape(F, D); mean = np.fromfile(M + '/' + ix['mean'], dtype=np.float32)
lines = {}
for l in gzip.open(sys.argv[1]):
    o = json.loads(l); lines[o['ref']] = o
ids, V = [], []
for f in sys.argv[2:]:
    for l in open(f):
        r = json.loads(l)
        if r['ref'] in lines: ids.append(r['ref']); V.append(np.frombuffer(base64.b64decode(r['v']), dtype=np.int8))
X = np.array(V, dtype=np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
Y = (X - mean) @ P; Y /= np.linalg.norm(Y, axis=1, keepdims=True)
Q = np.clip(np.round(Y * 127), -127, 127).astype(np.int8)
os.makedirs(OUT, exist_ok=True)
per = 9_500_000 // D; parts = []
for i in range(0, len(Q), per):
    name = f'vectors-{len(parts)}.bin'; Q[i:i + per].tofile(f'{OUT}/{name}'); parts.append(name)
sections = sorted({s for i in ids for s in lines[i]['refs']}); si = {s: n for n, s in enumerate(sections)}
en = [lines[i]['t'].split(' || ')[0][:140] if ' || ' in lines[i]['t'] else '' for i in ids]
info = {'sections': sections, 'r': [[si[s] for s in lines[i]['refs']] for i in ids], 'T': [lines[i].get('T') for i in ids], 'en': en, 'id': ids}
json.dump(info, open(f'{OUT}/lines.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'count': len(ids), 'dims': D, 'files': parts, 'info': 'lines.json'}, open(f'{OUT}/index.json', 'w'), indent=1)
print('lines', len(ids), 'sections', len(sections), 'files', parts, 'info MB', round(os.path.getsize(f'{OUT}/lines.json') / 1e6, 1))
