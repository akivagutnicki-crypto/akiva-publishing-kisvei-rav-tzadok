#!/usr/bin/env python3
"""English for connected sources that have none: only the quoted segment of each source a connection shows, translated from
its Hebrew/Aramaic (Gemini, free tier). Usage: GEMINI_API_KEY=... python3 translate-sources.py needs-translation.json translations.json
Resumable: refs already in translations.json are skipped. Output keys are normalized refs (lower case), as the reader looks them up."""
import json, os, re, sys, time, urllib.request, urllib.error
API = 'https://generativelanguage.googleapis.com'
KEY = os.environ['GEMINI_API_KEY']
MODELS = [m for m in os.environ.get('GEMINI_MODELS', 'gemini-flash-lite-latest,gemini-2.5-flash-lite,gemini-3.1-flash-lite,gemma-4-31b-it').split(',') if m]
RPM = float(os.environ.get('GEMINI_RPM', '12'))
NEEDS, OUT = sys.argv[1], sys.argv[2]
PROV = 'Akiva Publishing translation of this quoted segment, from the original (AI-assisted)'
PROMPT = """Translate each Hebrew or Aramaic Torah source below into complete, accurate, readable English.
Rules: translate every word of the source, no more and no less; no commentary or explanation; expand abbreviations (e.g. הקב"ה = the Holy One, blessed be He; וכו' = etc.);
keep names and terms in Ashkenazi transliteration where English readers of Torah expect them (Hashem, Moshe, Yaakov, Shabbos, mitzvah, Beis HaMikdash);
render quoted pesukim faithfully. Return ONLY a JSON object mapping each id to its English.
Sources:
{items}"""
last = [0.0]
def call(model, text):
    wait = last[0] + 60.0 / RPM - time.time()
    if wait > 0: time.sleep(wait)
    last[0] = time.time()
    payload = {'contents': [{'parts': [{'text': text}]}], 'generationConfig': {'temperature': 0.1, 'responseMimeType': 'application/json', 'maxOutputTokens': 16384}}
    req = urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', method='POST', data=json.dumps(payload).encode(), headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=600) as r: res = json.loads(r.read())
    return ''.join(x.get('text', '') for x in res['candidates'][0]['content']['parts'])
norm = lambda r: re.sub(r'\s+', ' ', r).strip().lower()
needs = json.load(open(NEEDS))
done = json.load(open(OUT)) if os.path.exists(OUT) else {}
todo = [n for n in needs if norm(n['ref']) not in done and 3 <= len(n['he'].split()) <= 600]
print(len(needs), 'needed;', len(todo), 'to translate', flush=True)
dead = set(); i = 0; t0 = time.time()
while i < len(todo):
    batch, words = [], 0
    while i < len(todo) and (not batch or words + len(todo[i]['he'].split()) < 1500) and len(batch) < 20:
        batch.append(todo[i]); words += len(todo[i]['he'].split()); i += 1
    items = '\n'.join(f'[{k}] {re.sub(r"<[^>]+>", "", b["he"]).strip()}' for k, b in enumerate(batch))
    got = None
    for m in [x for x in MODELS if x not in dead] * 2:
        try:
            out = json.loads(call(m, PROMPT.format(items=items)))
            got = {int(re.sub(r'\D', '', str(k)) or -1): v for k, v in out.items()}; break
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            if e.code == 429 and ('PerDay' in body or 'per day' in body): dead.add(m); print(m, 'daily limit', flush=True)
            elif e.code == 429: time.sleep(30)
            else: print(m, e.code, body[:120], flush=True); time.sleep(10)
        except Exception as e: print(m, 'failed', str(e)[:120], flush=True); time.sleep(5)
    if got is None:
        if len(dead) == len(MODELS): print('all models at their daily limit; stopping (rerun tomorrow resumes)'); break
        continue
    for k, b in enumerate(batch):
        en = got.get(k)
        if isinstance(en, str) and len(en.split()) >= max(2, 0.4 * len(b['he'].split())):
            done[norm(b['ref'])] = {'ref': b['ref'], 'he': b['he'], 'en': en.strip(), 'provenance': PROV, 'sourceUrl': 'https://www.sefaria.org/' + b['ref'].replace(' ', '_')}
    json.dump(done, open(OUT, 'w'), ensure_ascii=False)
    print(f'{i}/{len(todo)} done ({len(done)} in all, {int(time.time() - t0)}s)', flush=True)
print('translations:', len(done))
