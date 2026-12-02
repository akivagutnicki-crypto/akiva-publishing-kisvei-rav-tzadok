import json, os, sys, glob, re
S = sys.argv[1]; M = os.path.join(S, 'mcp-data')
head = json.load(open(M + '/text/peri-tzadik.json')); print('head', json.dumps(head)[:300])
secs = None
for f in sorted(glob.glob(M + '/text/peri-tzadik.part*.json')):
    d = json.load(open(f)); print(os.path.basename(f), list(d.keys()))
    for k in ('sections', 'secs', 'toc'):
        if k in d and secs is None: secs = d[k]; print('sections from', f, len(secs))
    for p in d.get('paras', []):
        if re.match(r'Peri Tzadik, (Sukkot 1|Purim 5):', p['r']):
            print(os.path.basename(f), p['r'], 's=', p['s'], 'h=', p.get('h'), '|', json.dumps(p.get('t') or p.get('p'), ensure_ascii=False)[:120])
if secs:
    for i, s in enumerate(secs):
        js = json.dumps(s, ensure_ascii=False)
        if re.search(r'Sukkot 1"|Purim 5"|Sukkot 1,|Purim 5,', js): print('SEC', i, js[:400])
