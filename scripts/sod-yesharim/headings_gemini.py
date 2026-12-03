#!/usr/bin/env python3
"""Draft maamar headlines and paragraph sub-headlines for Sod Yesharim with Gemini (free tier).

Usage: headings_gemini.py <out.json>   (GEMINI_API_KEY in the environment). Resumes from an existing out.json.
Reads sources/akiva/emes-yesharim-editions/Sod_Yesharim.part{1,2}.json.gz. Drafts only: every heading is reviewed before use.
"""
import json, os, sys, gzip, time, re, urllib.request, urllib.error

KEY = os.environ['GEMINI_API_KEY']; API = 'https://generativelanguage.googleapis.com'
MODELS = [m for m in os.environ.get('GEMINI_MODELS', 'gemini-flash-lite-latest,gemini-3.1-flash-lite,gemini-flash-latest,gemini-2.5-flash-lite').split(',') if m]
OUT = sys.argv[1]
PROMPT = """You are an editor of Akiva Publishing's Hebrew-English edition of Sod Yesharim by Rabbi Gershon Henoch Leiner of Radzin (Izhbitz-Radzin chassidus), section: {section}.
The original print runs each section as one continuous stream of paragraphs. Several separate maamarim (discourses, often from different Shabbosos or years) follow one another with no marking. Your job is to mark where each maamar begins and to give clear headings.

For EACH paragraph below return:
- "n": its number;
- "newMaamar": true if a new, independent maamar begins with this paragraph. A new maamar typically opens by quoting a verse of the parsha (or of the festival's reading), or a Zohar, Gemara or Midrash, and starts a fresh line of thought; a paragraph that continues the argument (opening "and this is", "however", "ibid.", "and so", "this explains", or developing the same verse or idea) is NOT new. {first}
- "headline": ONLY when newMaamar is true: the maamar's title, 3 to 9 words, Title Case, naming its central idea specifically (e.g. "Yaakov's Wish to Dwell in Peace", "Sackcloth and the Lowering of Da'as"). No quotation marks, no "Maamar", no rabbi's name.
- "sub": a sub-headline for this paragraph, 4 to 12 words, sentence case, saying specifically what this paragraph teaches (e.g. "Concealment as the path to completeness"). Never repeat the headline word for word. No final period.
Use standard Ashkenazi transliteration (Yaakov, Yosef, Shabbos, Chanukah, Hashem, teshuvah, da'as, Malchus).

The paragraph before these (for context only): {prev}
The current maamar so far is titled: {cur}

Paragraphs:
{paras}

Return only a JSON array."""

def call(model, prompt):
    payload = {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.2, 'responseMimeType': 'application/json', 'maxOutputTokens': 8192}}
    req = urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', method='POST', data=json.dumps(payload).encode(),
                                 headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=600) as r: return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:300]
            if e.code == 429: raise RuntimeError(('daily:' if 'PerDay' in body or 'per day' in body else 'rate:') + body)
            if e.code in (500, 503) and attempt < 1: time.sleep(10); continue
            if e.code == 404: raise RuntimeError('gone:' + body)
            raise RuntimeError(f'{e.code}: {body}')
        except Exception:
            if attempt < 5: time.sleep(15); continue
            raise

dead = set()
def ask(prompt, ns):
    for rnd in range(30):
        for m in MODELS:
            if m in dead: continue
            try:
                res = call(m, prompt)
                txt = ''.join(x.get('text', '') for x in res['candidates'][0]['content']['parts'])
                arr = json.loads(txt)
                got = {int(a['n']): a for a in arr}
                assert set(got) == set(ns), f'numbers {sorted(got)} vs {ns}'
                for a in got.values():
                    assert a.get('sub'), 'missing sub'
                    if a.get('newMaamar'): assert a.get('headline'), 'missing headline'
                return got, m
            except RuntimeError as e:
                s = str(e)
                if s.startswith('daily') or s.startswith('gone'): dead.add(m); print('  dropped:', m, s[:60], flush=True)
                elif s.startswith('rate'): time.sleep(30)
                else: print('  ', m, s[:150], flush=True)
            except Exception as e:
                print('  ', m, 'bad output:', str(e)[:150], flush=True)
        if len(dead) == len(MODELS): raise SystemExit('all models at their daily limit; rerun later to resume')
        time.sleep(30)
    raise SystemExit('gave up')

out = json.load(open(OUT)) if os.path.exists(OUT) else {}
secs = []
for part in (1, 2):
    for s in json.load(gzip.open(f'sources/akiva/emes-yesharim-editions/Sod_Yesharim.part{part}.json.gz')):
        secs.append(s)
for s in secs:
    key = s['key']; label = f"{s['en']} ({s['he']})"
    paras = [it for it in s['items'] if 'p' in it]
    done = out.setdefault(key, {})
    prev, cur = '(none: this is the start of the section)', '(none yet)'
    chunk = []
    def flush(chunk):
        global prev, cur
        if not chunk: return
        ns = [it['n'] for it in chunk]
        if all(str(n) in done for n in ns):
            pass
        else:
            text = '\n\n'.join(f"[{it['n']}] Hebrew opens: {' '.join(re.sub(r'[֑-ׇ]', '', ' '.join(x[0] for x in it['p'])).split()[:14])}\nEnglish: {' '.join(re.sub(r'^\[|\]$', '', x[1].strip()) for x in it['p'])}" for it in chunk)
            first = 'Paragraph 1 of the section is always a new maamar.' if ns[0] == paras[0]['n'] else ''
            got, m = ask(PROMPT.format(section=label, first=first, prev=prev, cur=cur, paras=text), ns)
            for n in ns: done[str(n)] = got[n]
            json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=0)
            print(key, ns[0], '-', ns[-1], m, flush=True)
        for n in ns:
            if done[str(n)].get('newMaamar') or n == paras[0]['n']: cur = done[str(n)].get('headline') or cur
        last = chunk[-1]
        prev = ' '.join(re.sub(r'^\[|\]$', '', x[1].strip()) for x in last['p'])[-600:]
    size = 0
    for it in paras:
        L = sum(len(x[1]) for x in it['p'])
        if chunk and size + L > 60000: flush(chunk); chunk, size = [], 0
        chunk.append(it); size += L
    flush(chunk)
print('done', sum(len(v) for v in out.values()), 'paragraphs')
