#!/usr/bin/env python3
"""Read-only: show how Toldos HaKohen is stored on the live site (leaves, row keys, Moskovitz asterisk notes)."""
import json, sys, pathlib, re
site = pathlib.Path(sys.argv[1]); d = site / 'library/data/toldos-hakohen'
print('exists', d.is_dir(), sorted(p.name for p in d.iterdir())[:40] if d.is_dir() else '')
if not d.is_dir():
    hits = [str(p) for p in (site / 'library/data').glob('*told*')]; print('candidates', hits); sys.exit()
print('TOC', (d / 'toc.json').read_text()[:2500])
for f in sorted(d.glob('*.json'), key=lambda p: (len(p.stem), p.stem)):
    if f.name == 'toc.json': continue
    rows = json.loads(f.read_text())
    print('=== leaf', f.name, type(rows).__name__, len(rows))
    for i, r in enumerate(rows if isinstance(rows, list) else []):
        s = json.dumps(r, ensure_ascii=False)
        if i < 2 or '*' in s: print('  ', i, s[:700])
fj = json.loads((site / 'library/data/files.json').read_text())
print('files.json keys', list(fj)[:10] if isinstance(fj, dict) else len(fj))
print([x for x in json.dumps(fj, ensure_ascii=False).split('},') if 'oldos' in x][:3])
