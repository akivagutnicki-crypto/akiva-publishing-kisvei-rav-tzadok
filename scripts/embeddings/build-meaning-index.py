#!/usr/bin/env python3
"""The reader's meaning-search index: every paragraph's bge-m3 vector, reduced to 384 dimensions (PCA) and stored as int8,
in files under 10 MB, for the Cloudflare Worker (cloudflare/meaning.mjs), which embeds a question with the same model.
usage: build-meaning-index.py <out dir> <shard vectors...>   (paragraphs-bge-*.jsonl from embed-data)"""
import base64, json, os, sys
import numpy as np
OUT, files = sys.argv[1], sys.argv[2:]
D = int(os.environ.get('DIMS', '384'))
refs, V = [], []
for f in files:
    for l in open(f):
        d = json.loads(l); refs.append(d['ref']); V.append(np.frombuffer(base64.b64decode(d['v']), dtype=np.int8))
order = sorted(range(len(refs)), key=lambda i: refs[i]); refs = [refs[i] for i in order]
X = np.array([V[i] for i in order], dtype=np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
mean = X.mean(0); Xc = X - mean
_, S, Vt = np.linalg.svd(Xc[np.random.default_rng(0).choice(len(Xc), min(len(Xc), 20000), replace=False)], full_matrices=False)
P = Vt[:D].T.astype(np.float32)                       # 1024 x D
Y = Xc @ P; Y /= np.linalg.norm(Y, axis=1, keepdims=True)
Q = np.clip(np.round(Y * 127), -127, 127).astype(np.int8)
os.makedirs(OUT, exist_ok=True)
per = (9_500_000 // D); parts = []
for i in range(0, len(Q), per):
    name = f'vectors-{len(parts)}.bin'; Q[i:i + per].tofile(f'{OUT}/{name}'); parts.append(name)
P.tofile(f'{OUT}/pca.bin'); mean.astype(np.float32).tofile(f'{OUT}/mean.bin')
json.dump(refs, open(f'{OUT}/refs.json', 'w'), ensure_ascii=False, separators=(',', ':'))
kept = float((S[:D] ** 2).sum() / (S ** 2).sum())
json.dump({'model': 'BAAI/bge-m3 (@cf/baai/bge-m3 for questions)', 'full': X.shape[1], 'dims': D, 'count': len(refs), 'files': parts,
           'pca': 'pca.bin', 'mean': 'mean.bin', 'refs': 'refs.json', 'variance_kept': round(kept, 3),
           'version': __import__('hashlib').sha1(Q.tobytes()[:4_000_000]).hexdigest()[:12]}, open(f'{OUT}/index.json', 'w'), indent=1)
print('paragraphs', len(refs), 'dims', D, 'variance kept', round(kept, 3), 'files', parts)
