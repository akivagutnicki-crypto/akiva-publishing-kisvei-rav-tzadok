"""Draft English headlines and sub-headlines for KDP editions of Rav Tzadok's sefarim (Gemini free tier).
usage: headings_gemini.py <items.json> <out.json>   (GEMINI_API_KEY in the environment; resumes from out.json)
items: {k, kind: head|sub, book, section, topic, marker, long, paras:[{n, text}]}
out: {k: {"headline": str, "subs": [{"n": int, "sub": str}]}}"""
import json, os, sys, time, urllib.request, urllib.error
KEY = os.environ['GEMINI_API_KEY']; API = 'https://generativelanguage.googleapis.com'
MODELS = ['gemini-flash-latest', 'gemini-flash-lite-latest', 'gemini-3.1-flash-lite']; dead = set()
PROMPT = """You are an editor of Akiva Publishing's Hebrew-English editions of Rav Tzadok HaKohen of Lublin.
For each item below (one siman or os of the sefer, given as its English translation, paragraph by paragraph) return:
- "k": the item's key;
- "headline": the title of this siman/os, 2 to 7 words, Title Case, naming its central idea (examples of the house style: "Redemption Through Unconditional Love", "The Half-Shekel and the Sanctity of Wealth", "Moshe's Birth and Death in Adar", "The Duty to Ask").
  For an item of kind "sub", the headline titles only the passage given (it replaces a heading that was just the passage's opening words).
- "subs": for items with "long": true: sub-headlines placed before later paragraphs where a new step of the argument begins, as [{"n": paragraph number (never 1), "sub": 3 to 8 words, Title Case}]. For kind "head", one to three. For kind "subs" (a long stretch with no headings at all; return "headline": "" for these), one sub-headline at paragraph 1 is allowed and then one every four to six paragraphs. Otherwise [].

Style rules (strict):
- Never begin with a gerund or process word ("Examining", "Exploring", "Explaining", "Understanding", "Discussing", "Analyzing", "Tracing", "Describing", "Interpreting", "Introducing", "Reflecting").
- No "The concept of", "The idea of", "The meaning of", "The role of". No quotation marks, no rabbi's name, no final period.
- Ashkenazi transliteration: Hashem, Avraham, Yitzchak, Yaakov, Yosef, Moshe, Aharon, Dovid, Shlomo, Esav, Mitzrayim, Bnei Yisrael, Shabbos, Sukkos, Pesach, Shavuos, Purim, Torah, mitzvos, teshuvah, emunah, bitachon, yetzer hara, tzaddik, Beis HaMikdash, Eretz Yisrael, Chazal, Klal Yisrael. Never "Abraham", "Isaac", "Jacob", "Joseph", "Moses", "David", "Solomon", "Egypt", "Sabbath", "God", "Lord".
- Base every heading only on what the passage says.

Items:
"""
def call(model, prompt):
    payload = {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.2, 'responseMimeType': 'application/json', 'maxOutputTokens': 8192}}
    req = urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', data=json.dumps(payload).encode(),
                                 headers={'Content-Type': 'application/json', 'x-goog-api-key': KEY})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(json.load(r)['candidates'][0]['content']['parts'][0]['text'])
def ask(prompt):
    for attempt in range(8):
        for m in MODELS:
            if m in dead: continue
            try: return call(m, prompt)
            except urllib.error.HTTPError as e:
                if e.code == 404 or (e.code == 429 and attempt >= 2): dead.add(m)
                print(m, e.code, flush=True)
            except Exception as e: print(m, 'error', str(e)[:100], flush=True)
        if len(dead) == len(MODELS): raise SystemExit('all models unavailable; rerun to resume')
        time.sleep(20 * (attempt + 1))
    raise SystemExit('gave up')
items = json.load(open(sys.argv[1])); out_p = sys.argv[2]
out = json.load(open(out_p)) if os.path.exists(out_p) else {}
todo = [it for it in items if it['k'] not in out]
batch, size = [], 0
def flush(b):
    body = json.dumps([{'k': it['k'], 'kind': it['kind'], 'book': it['book'], 'section': it['section'], 'long': it['long'],
                        'paragraphs': [{'n': p['n'], 'text': p['text']} for p in it['paras']]} for it in b], ensure_ascii=False)
    res = ask(PROMPT + body)
    for r in res:
        if isinstance(r, dict) and r.get('k') and (r.get('headline') or r.get('subs')): out[r['k']] = {'headline': r.get('headline') or '', 'subs': r.get('subs') or []}
    json.dump(out, open(out_p, 'w'), ensure_ascii=False, indent=0); print(len(out), '/', len(items), flush=True); time.sleep(4)
for it in todo:
    L = sum(len(p['text']) for p in it['paras'])
    if batch and (size + L > 26000 or len(batch) >= 14): flush(batch); batch, size = [], 0
    batch.append(it); size += L
if batch: flush(batch)
print('done', len(out), 'of', len(items))
