import sys, json
S = sys.argv[1] + '/library/data/'
t = json.load(open(S + 'sod-yesharim/toc.json')); print('toc keys', list(t)[:8])
def leaves(n): return [x for c in n.get('children', []) for x in leaves(c)] if n.get('children') else [n]
L = leaves(t.get('toc', t)); print(len(L)); print([{k: v for k, v in l.items() if k in ('id', 'ref', 'en')} for l in L[:3]], L[8])
rows = json.load(open(S + f"sod-yesharim/{L[8]['id']}.json")); print(len(rows), [list(r) for r in rows[:3]])
f = json.load(open(S + 'files.json')); print('files.json', type(f).__name__, list(f)[:5] if isinstance(f, dict) else len(f), str(f.get('version') if isinstance(f, dict) else '')[:40])
