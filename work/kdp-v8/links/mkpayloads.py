import sys, json, gzip, collections
sys.path.insert(0, '/tmp/claude-0/links')
import payload, final
OUT = '/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/overlays/kdp-v8-notes/'
import os; os.makedirs(OUT, exist_ok=True)
for key in ['kh','oz','mc','dc','lt','pid','am','ih','rl1','rl2']:
    d = payload.build(f'out/{key}.docx', key)
    rep = json.load(open(f'out/{key}.rep.json'))
    byfn = collections.defaultdict(list)
    for r in rep:
        if r['ref']: byfn[int(r['fn'])].append(r['ref'])
    for n in d['notes']:
        srcs = []
        for ref in byfn[n['fid']]:
            if any(s['ref'] == ref for s in srcs): continue
            u = final.url(ref)
            if ref.startswith('KV:'):
                srcs.append({'ref': ref[3:], 'url': u, 'connectionsUrl': u, 'library': 'kisvei'})
            else:
                srcs.append({'ref': ref, 'url': u + '?lang=bi', 'connectionsUrl': u + '?lang=bi&with=all', 'library': 'sefaria'})
        n['sources'] = srcs
        for p in n['paragraphs']:
            for r in p:
                if r['href'] and 'sefaria.org' in r['href']: r['href'] = r['href'].replace('&with=all', '')
        del n['links']
    raw = json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode()
    open(OUT + key + '.json.gz', 'wb').write(gzip.compress(raw, 9, mtime=0))
    print(key, len(d['notes']), sum(len(n['sources']) for n in d['notes']), len(raw)//1024, 'KB')
