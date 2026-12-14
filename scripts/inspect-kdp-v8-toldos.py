#!/usr/bin/env python3
"""Read-only: the parts of the live Toldos HaKohen data that are keyed by row (links.json, accuracy files)."""
import json, sys, pathlib
site = pathlib.Path(sys.argv[1]); d = site / 'library/data/toldos-hakohen'
L = json.loads((d / 'links.json').read_text())
print('links.json keys', list(L)[:20]); print(json.dumps(L, ensure_ascii=False)[:3000])
for p in ['library/accuracy/created/toldos-hakohen.json', 'library/accuracy/connections/toldos-hakohen.json']:
    f = site / p; print(p, f.is_file(), f.read_text()[:1500] if f.is_file() else '')
for p in site.rglob('*toldos-hakohen*'): print('file', p.relative_to(site))
