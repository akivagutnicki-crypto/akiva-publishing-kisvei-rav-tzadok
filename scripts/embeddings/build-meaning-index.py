#!/usr/bin/env python3
"""The reader's meaning-search index: every paragraph's bge-m3 vector, reduced to 384 dimensions (PCA) and stored as int8,
in files under 10 MB, for the Cloudflare Worker (cloudflare/meaning.mjs), which embeds a question with the same model.
usage: build-meaning-index.py <out dir> <shard vectors...>   (paragraphs-bge-*.jsonl from embed-data)
REUSE_PCA=<dir>: keep that index's mean and projection (so the index lines and shiur indexes built on it stay valid).
DROP_BOOKS=<json list>: leave out earlier vectors of these sefarim (files named in REPLACE_FILES carry their new vectors).
REPLACE_FILES=<space-separated paths>: shard files whose refs win over the earlier ones."""
import base64, json, os, sys
import numpy as np
OUT, files = sys.argv[1], sys.argv[2:]
D = int(os.environ.get('DIMS', '384'))
refs, V = [], []
drop = json.load(open(os.environ['DROP_BOOKS'])) if os.environ.get('DROP_BOOKS') else []
newf = set(os.environ.get('REPLACE_FILES', '').split())
gone = lambda r: any(r.startswith(b + ',') or __import__('re').match(__import__('re').escape(b) + r' \d', r) for b in drop)   # not 'Mei HaShiloach Yahrzeit…'
seen = {}
for f in sorted(files, key=lambda f: f in newf):          # earlier vectors first, replacements last
    for l in open(f):
        d = json.loads(l)
        if f not in newf and gone(d['ref']): continue
        v = np.frombuffer(base64.b64decode(d['v']), dtype=np.int8)
        if d['ref'] in seen: V[seen[d['ref']]] = v; continue
        seen[d['ref']] = len(refs); refs.append(d['ref']); V.append(v)
order = sorted(range(len(refs)), key=lambda i: refs[i]); refs = [refs[i] for i in order]
X = np.array([V[i] for i in order], dtype=np.float32); X /= np.linalg.norm(X, axis=1, keepdims=True)
R = os.environ.get('REUSE_PCA')
if R:
    mean = np.fromfile(f'{R}/mean.bin', dtype=np.float32); P = np.fromfile(f'{R}/pca.bin', dtype=np.float32).reshape(-1, D)
    Xc = X - mean; old = json.load(open(f'{R}/index.json')); kept = old.get('variance_kept')
else:
    mean = X.mean(0); Xc = X - mean
    _, S, Vt = np.linalg.svd(Xc[np.random.default_rng(0).choice(len(Xc), min(len(Xc), 20000), replace=False)], full_matrices=False)
    P = Vt[:D].T.astype(np.float32)                   # 1024 x D
    kept = float((S[:D] ** 2).sum() / (S ** 2).sum())
Y = Xc @ P; Y /= np.linalg.norm(Y, axis=1, keepdims=True)
Q = np.clip(np.round(Y * 127), -127, 127).astype(np.int8)
os.makedirs(OUT, exist_ok=True)
per = (9_500_000 // D); parts = []
for i in range(0, len(Q), per):
    name = f'vectors-{len(parts)}.bin'; Q[i:i + per].tofile(f'{OUT}/{name}'); parts.append(name)
P.tofile(f'{OUT}/pca.bin'); mean.astype(np.float32).tofile(f'{OUT}/mean.bin')
json.dump(refs, open(f'{OUT}/refs.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump({'model': 'BAAI/bge-m3 (@cf/baai/bge-m3 for questions)', 'full': X.shape[1], 'dims': D, 'count': len(refs), 'files': parts,
           'pca': 'pca.bin', 'mean': 'mean.bin', 'refs': 'refs.json', 'variance_kept': round(kept, 3) if kept is not None else None,
           'version': __import__('hashlib').sha1(Q.tobytes()[:4_000_000]).hexdigest()[:12]}, open(f'{OUT}/index.json', 'w'), indent=1)
print('paragraphs', len(refs), 'dims', D, 'variance kept', kept, 'files', parts)
