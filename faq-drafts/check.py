#!/usr/bin/env python3
"""Validate FAQ answers against the evidence packs.
usage: check.py <evidence.json> <answers files...>
- every '> ' Hebrew quote must appear, as whole words, in a passage text of that question's evidence (nikkud ignored)
- every [Ref] cited in the answer must be in its refs list and in the evidence (hits or texts) or extra.json
- no forbidden names"""
import json, re, sys, os
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
def norm(s): return ' ' + ' '.join(re.sub(r'[^א-ת ]', ' ', re.sub(r'[֑-ׇ]', '', s).replace('־', ' ')).translate(FIN).split()) + ' '
ev = {e['n']: e for e in json.load(open(sys.argv[1]))}
extra = json.load(open(os.path.join(os.path.dirname(__file__), 'extra.json'))) if os.path.exists(os.path.join(os.path.dirname(__file__), 'extra.json')) else {}
BANNED = re.compile(r'Torat HaKohen|Toras HaKohen|תורת הכהן|Naiman|ניימאן|Har Bracha|Biur Mishulav|Ne.imos Tzedek', re.I)
bad = 0
for f in sys.argv[2:]:
    for a in json.load(open(f)):
        n = a['n']; e = ev.get(n)
        if not e: print(n, 'NO EVIDENCE'); bad += 1; continue
        texts = ' '.join(norm(t.get('he', '') + ' ' + t.get('en', '')) for t in e.get('texts', []))
        known = {h['ref'] for h in e.get('hits', [])} | {t['ref'] for t in e.get('texts', [])} | set(extra.get(str(n), [])) | set(extra.get('*', []))
        knownsec = {r.rsplit(':', 1)[0] for r in known}
        for q in re.findall(r'^> (.+)$', a['answer'], re.M):
            if norm(q).strip() and norm(q) not in texts: print(n, 'QUOTE NOT FOUND:', q); bad += 1
        for r in set(re.findall(r'\[([A-Z][^\]]*?\d[^\]]*)\]', a['answer'])):
            if r not in a['refs']: print(n, 'REF NOT IN LIST:', r); bad += 1
            if r not in known and r.rsplit(':', 1)[0] not in knownsec: print(n, 'REF NOT IN EVIDENCE:', r); bad += 1
        for r in a['refs']:
            if r not in known and r.rsplit(':', 1)[0] not in knownsec: print(n, 'LISTED REF NOT IN EVIDENCE:', r); bad += 1
        if BANNED.search(a['answer']): print(n, 'FORBIDDEN NAME'); bad += 1
        w = len(a['answer'].split())
        if w < 100 or w > 320: print(n, 'LENGTH', w)
print('problems:', bad)
