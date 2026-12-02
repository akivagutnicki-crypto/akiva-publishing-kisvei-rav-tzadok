import json, os, sys, glob, re
S = sys.argv[1]; M = os.path.join(S, 'mcp-data')
print('meaning index:', open(os.path.join(S, 'library/meaning/index.json')).read()[:300])
for f in sorted(glob.glob(M + '/text/peri-tzadik*'))[:5]: print('text file', f, os.path.getsize(f))
cat = json.load(open(M + '/catalog.json'))
b = next(x for x in (cat if isinstance(cat, list) else cat.get('books', [])) if 'eri' in json.dumps(x)[:200] and 'Tzadik' in json.dumps(x)[:300])
print('catalog keys', list(b.keys())[:20])
def walk(n, path=''):
    if isinstance(n, dict):
        s = json.dumps(n, ensure_ascii=False)
        if ('Sukkot 1' in s or 'Purim 5' in s) and len(s) < 600: print('NODE', path, s)
        for k, v in n.items(): walk(v, path + '/' + str(k))
    elif isinstance(n, list):
        for i, v in enumerate(n): walk(v, path + f'[{i}]')
for f in glob.glob(M + '/text/peri-tzadik*.json'):
    d = json.load(open(f)); walk(d if not isinstance(d, dict) or 'toc' not in d else d['toc'], os.path.basename(f))
toc = json.load(open(os.path.join(S, 'library/data/peri-tzadik/toc.json')))
walk(toc, 'reader-toc')
