#!/usr/bin/env python3
"""Every transcribed shiur (the reader's Audio section Word files), paragraph by paragraph, for the meaning search:
shiurim-paragraphs.jsonl.gz {ref: "Shiur <id>:<n>", t, head, speaker, title}. Footnotes are left out (they quote sources).
usage: prep-shiurim.py <sources/mafteach/shiurim.json> <dist/library> <out>"""
import gzip, json, re, sys
from pathlib import Path
from docx import Document
meta, lib, out = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
rows, n_sh = [], 0
for s in json.load(open(meta))['shiurim']:
    f = lib / s['docx'] if s.get('docx') else None
    if not f or not f.exists(): continue
    try: doc = Document(str(f))
    except Exception: continue
    n_sh += 1; head = ''; k = 0
    for p in doc.paragraphs:
        t = re.sub(r'\s+', ' ', p.text).strip()
        if not t: continue
        st = (p.style.name or '').lower() if p.style is not None else ''
        if st.startswith('heading') or st == 'title' or (len(t) < 90 and p.runs and all(r.bold for r in p.runs if r.text.strip())):
            head = t; continue
        if len(t) < 60: continue
        k += 1
        rows.append({'ref': f"Shiur {s['id']}:{k}", 't': (head + ' — ' if head else '') + t[:1300], 'head': head,
                     'speaker': s.get('speaker', ''), 'title': s.get('title', ''), 'id': s['id']})
with gzip.open(out, 'wt') as g:
    for r in rows: g.write(json.dumps(r, ensure_ascii=False) + '\n')
print('shiurim', n_sh, 'paragraphs', len(rows))
