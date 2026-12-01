#!/usr/bin/env python3
"""Gemini embeddings of every reader passage, on the free tier, resumable.
In:  passages.jsonl.gz {ref, book, he}   Out/cache: vectors.jsonl {ref, v: base64 int8 x 768}
Each passage: up to three 1,800-character pieces spread across it, embedded (SEMANTIC_SIMILARITY, 768 dims) and averaged.
The key comes only from GEMINI_API_KEY. On a quota refusal it waits, and after repeated refusals it stops cleanly so the next run resumes."""
import base64, gzip, json, os, sys, time, urllib.request, urllib.error
import numpy as np
KEY = os.environ['GEMINI_API_KEY']; MODEL = os.environ.get('EMBED_MODEL', 'gemini-embedding-001')
URL = f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:batchEmbedContents'
P, OUT = sys.argv[1], sys.argv[2]
DEADLINE = time.time() + float(os.environ.get('MAX_MINUTES', '320')) * 60
done = set()
if os.path.exists(OUT):
    for l in open(OUT): done.add(json.loads(l)['ref'])
passages = [json.loads(l) for l in gzip.open(P)]
todo = [p for p in passages if p['ref'] not in done]
print('passages', len(passages), 'done', len(done), 'to do', len(todo), flush=True)
def pieces(t, size=1800, n=3):
    if len(t) <= size: return [t]
    k = min(n, (len(t) + size - 1) // size); step = (len(t) - size) / max(1, k - 1)
    return [t[int(i * step): int(i * step) + size] for i in range(k)]
def call(texts):
    body = json.dumps({'requests': [{'model': f'models/{MODEL}', 'content': {'parts': [{'text': t}]}, 'taskType': 'SEMANTIC_SIMILARITY', 'outputDimensionality': 768} for t in texts]}).encode()
    refusals = 0
    while True:
        req = urllib.request.Request(URL, body, {'content-type': 'application/json', 'x-goog-api-key': KEY})
        try:
            with urllib.request.urlopen(req, timeout=120) as r: return [e['values'] for e in json.load(r)['embeddings']]
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:300]
            if e.code in (429, 500, 503) and refusals < 8 and time.time() < DEADLINE:
                refusals += 1; print('wait', e.code, msg[:120], flush=True); time.sleep(30 * refusals); continue
            raise RuntimeError(f'{e.code} {msg}')
out = open(OUT, 'a'); batch, refs, budget, n = [], [], 0, 0
def flush():
    global batch, refs, budget, n
    if not batch: return
    vecs = np.array(call([t for _, t in batch]), dtype=np.float32)
    for ref in refs:
        v = vecs[[i for i, (r, _) in enumerate(batch) if r == ref]].mean(0); v /= np.linalg.norm(v) or 1
        out.write(json.dumps({'ref': ref, 'v': base64.b64encode(np.clip(np.round(v * 127), -127, 127).astype(np.int8).tobytes()).decode()}) + '\n')
    out.flush(); n += len(refs); batch, refs, budget = [], [], 0
    time.sleep(float(os.environ.get('PAUSE', '4')))
try:
    for p in todo:
        if time.time() > DEADLINE: print('time limit; resuming next run', flush=True); break
        ps = pieces(p['he'])
        if len(batch) + len(ps) > 90 or budget + sum(map(len, ps)) > 60000: flush()
        batch += [(p['ref'], t) for t in ps]; refs.append(p['ref']); budget += sum(map(len, ps))
        if n and n % 500 < 3: print('embedded', len(done) + n, flush=True)
    else:
        flush()
except RuntimeError as e:
    print('stopped:', e, flush=True)
out.close()
total = sum(1 for _ in open(OUT))
print('vectors', total, 'of', len(passages), flush=True)
open('embed-status.txt', 'w').write('complete' if total >= len(passages) else 'partial')
