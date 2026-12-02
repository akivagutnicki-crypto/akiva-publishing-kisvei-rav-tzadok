#!/usr/bin/env python3
"""Print evidence packs compactly. usage: show.py <evidence.json> <from> <to> [he chars] [en chars]"""
import json, sys
ev = json.load(open(sys.argv[1])); a, b = int(sys.argv[2]), int(sys.argv[3])
H = int(sys.argv[4]) if len(sys.argv) > 4 else 260; N = int(sys.argv[5]) if len(sys.argv) > 5 else 300
for e in ev:
    if not a <= e['n'] < b: continue
    print(f"=== {e['n']} [{e['theme']}] {e['q']}")
    for h in e.get('hits', [])[:10]: print('  hit', h['ref'], ('| ' + ' / '.join(h['why'])[:160]) if h.get('why') else '')
    for s in e.get('shiurim', [])[:4]: print('  shiur', s.get('label', '')[:120])
    for t in e.get('texts', []): print(f"  TEXT {t['ref']}\n    HE {t.get('he','')[:H]}\n    EN {t.get('en','')[:N]}")
