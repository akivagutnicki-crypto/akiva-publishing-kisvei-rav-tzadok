#!/usr/bin/env python3
"""Read-only: describe the reader leaves of the KDP v8 books (format, sections, existing notes)."""
import json, sys, re
from pathlib import Path
site = Path(sys.argv[1])
SLUGS = ['kometz-haminchah','ohr-zarua-latzadik','machshavot-charutz','poked-akarim','divrei-chalomot','iggeret-hakodesh',
         'likkutei-torah-on-shabbat','resisei-layla','peri-tzadik']
for slug in SLUGS:
    d = site / 'library/data' / slug
    print('=====', slug, d.exists())
    if not d.exists(): continue
    names = sorted(p.name for p in d.iterdir())
    print('files', len(names), names[:12])
    toc = json.loads((d / 'toc.json').read_text())
    s = json.dumps(toc, ensure_ascii=False)
    print('toc', s[:1500])
    leaf = sorted([p for p in d.glob('*.json') if p.stem.isdigit()], key=lambda p: int(p.stem))
    tot = 0
    for p in leaf:
        x = json.loads(p.read_text()); rows = x if isinstance(x, list) else x.get('items', x)
        n = sum(len(r.get('footnotes') or []) for r in rows if isinstance(r, dict)) if isinstance(rows, list) else -1
        tot += max(n, 0)
    print('leaves', len(leaf), 'footnotes total', tot)
    x = json.loads(leaf[0].read_text())
    print('leaf0 type', type(x).__name__, (list(x.keys())[:20] if isinstance(x, dict) else len(x)))
    rows = x if isinstance(x, list) else x.get('items')
    if isinstance(rows, list) and rows:
        print('row0', json.dumps(rows[0], ensure_ascii=False)[:1200])
        for r in rows:
            if isinstance(r, dict) and r.get('footnotes'):
                print('row-with-note keys', list(r.keys())); print('note', json.dumps(r['footnotes'][0], ensure_ascii=False)[:2500]); break
    if slug == 'peri-tzadik':
        for p in leaf:
            x = json.loads(p.read_text()); t = json.dumps(x, ensure_ascii=False)[:300]
            if 'Pidyon' in t or 'Amalah' in t: print('PT leaf', p.name, t[:300])
