#!/usr/bin/env python3
"""Read-only: show the KDP v8 notes that were not placed on an exactly matching word, with both texts."""
import importlib.util, sys, json, gzip
from pathlib import Path
spec = importlib.util.spec_from_file_location('k', Path(__file__).with_name('kdp-v8-notes.py'))
k = importlib.util.module_from_spec(spec); spec.loader.exec_module(k)
site = Path(sys.argv[1])
for code, keys, slugs, pattern in k.BOOKS:
    if code not in ('OZ', 'MC', 'RL'): continue
    L = []
    for slug in slugs: L += k.leaves(site, slug, pattern)
    lw, loc = [], []
    for li, (path, rows) in enumerate(L):
        for ri, row in enumerate(rows):
            if not isinstance(row, dict) or not row.get('p'): continue
            for pi, pair in enumerate(row['p']):
                for w, e in k.words_with_ends(k.plain(pair[0])):
                    lw.append(w); loc.append((li, ri, pi, e))
    for vol, key in enumerate(keys, 1):
        P = json.loads(gzip.decompress((k.PAYLOAD / (key + '.json.gz')).read_bytes()))
        mp, _ = k.place(P['words'], lw)
        for note in P['notes']:
            w = note['w']
            if w in mp: continue
            kk = w
            while kk >= 0 and kk not in mp: kk -= 1
            li, ri, pi, end = loc[mp[kk]]
            row = L[li][1][ri]
            print('=====', code, 'vol', vol, 'printed note', note['n'], 'gap', w - kk, 'leaf', L[li][0].name, 'row', ri, 'phrase', pi)
            print('LABEL', ''.join(r['text'] for r in note['paragraphs'][0])[:300])
            print('WORD EDITION (normalized, up to the marker):', ' '.join(P['words'][max(0, w - 14): w + 1]), '|| after:', ' '.join(P['words'][w + 1: w + 8]))
            print('READER PHRASE:', k.plain(row['p'][pi][0]), '|| EN:', k.plain(row['p'][pi][1])[:200])
            nxt = row['p'][pi + 1][0] if pi + 1 < len(row['p']) else ''
            print('READER NEXT PHRASE:', k.plain(nxt))
            print('ANCHOR AFTER:', k.plain(row['p'][pi][0])[:end])
