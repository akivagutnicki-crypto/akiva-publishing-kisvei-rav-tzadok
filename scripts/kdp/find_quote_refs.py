"""For each item {book, phrase}, search Sefaria for the phrase and return the best hit inside that book,
with the hit segment's Hebrew and English.  usage: find_quote_refs.py <items.json> <out.json>"""
import json, sys, time, urllib.parse, urllib.request
def http(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                 headers={'User-Agent': 'akiva-publishing', 'Content-Type': 'application/json'})
    for i in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
        except Exception as e: err = e; time.sleep(3 * (i + 1))
    raise err
def norm(s): return s.lower().replace('bereishit', 'bereshit').replace('shemos', 'shemot').replace(' ', '')
out = []
for it in json.load(open(sys.argv[1])):
    res = {**it, 'hit': None}
    for field, slop in (('exact', 2), ('naive_lemmatizer', 8)):
        try:
            r = http('https://www.sefaria.org/api/search-wrapper', {'query': it['phrase'], 'type': 'text', 'field': field, 'slop': slop,
                                                                    'size': 20, 'source_proj': True})
        except Exception as e:
            res['error'] = str(e)[:120]; continue
        hits = [h.get('_source', {}).get('ref', '') for h in r.get('hits', {}).get('hits', [])]
        hits = [h for h in hits if norm(h).startswith(norm(it['book']))]
        if hits:
            ref = hits[0]
            t = http('https://www.sefaria.org/api/v3/texts/' + urllib.parse.quote(ref.replace(' ', '_')) + '?version=hebrew&version=english&return_format=text_only')
            vs = {v.get('language'): v.get('text') for v in t.get('versions', [])}
            res['hit'] = {'ref': ref, 'he': vs.get('he'), 'en': vs.get('en'), 'field': field}
            break
    out.append(res); time.sleep(0.4)
json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False, indent=0)
print(sum(1 for o in out if o['hit']), 'of', len(out), 'found')
