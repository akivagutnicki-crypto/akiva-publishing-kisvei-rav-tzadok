#!/usr/bin/env python3
"""Open-model embeddings (BAAI/bge-m3, run on the Actions machine: no key, no quota). Same files as embed.py:
in {ref, he} jsonl.gz, out vectors.jsonl {ref, v: base64 int8 x 1024}. Resumable; stops before the time limit."""
import base64, gzip, json, os, sys, time
import numpy as np
from sentence_transformers import SentenceTransformer
P, OUT = sys.argv[1], sys.argv[2]
DEADLINE = time.time() + float(os.environ.get('MAX_MINUTES', '320')) * 60
done = {json.loads(l)['ref'] for l in open(OUT)} if os.path.exists(OUT) else set()
SH, NS = int(os.environ.get('SHARD', '0')), int(os.environ.get('SHARDS', '1'))
todo = [p for i, p in enumerate(json.loads(l) for l in gzip.open(P)) if i % NS == SH and p['ref'] not in done]
print('to do', len(todo), 'done', len(done), flush=True)
m = SentenceTransformer('BAAI/bge-m3', device='cpu'); m.max_seq_length = int(os.environ.get('MAX_TOKENS', '512'))
todo.sort(key=lambda p: len(p.get('he') or p.get('t') or ''))    # similar lengths batch faster
with open(OUT, 'a') as out:
    for i in range(0, len(todo), 64):
        if time.time() > DEADLINE: print('time limit; resuming next run', flush=True); break
        b = todo[i:i + 64]
        V = m.encode([p.get('he') or p.get('t') or '.' for p in b], batch_size=16, normalize_embeddings=True)
        for p, v in zip(b, V):
            out.write(json.dumps({'ref': p['ref'], 'v': base64.b64encode(np.clip(np.round(v * 127), -127, 127).astype(np.int8).tobytes()).decode()}) + '\n')
        out.flush()
        if i % 1280 == 0: print('embedded', len(done) + i + len(b), flush=True)
print('vectors', sum(1 for _ in open(OUT)), flush=True)
