#!/usr/bin/env python3
"""Edit machine transcripts of shiurim with Gemini: clean garbled text, Hebrew in Hebrew letters, add headings.

Usage: gemini-edit.py <work_dir>   (reads <work_dir>/in/*.txt and ref/*.txt, writes <work_dir>/out/*.txt; GEMINI_API_KEY in the environment)
"""
import json, os, sys, time, re, urllib.request, urllib.error, concurrent.futures as cf, threading

KEY = os.environ['GEMINI_API_KEY']
API = 'https://generativelanguage.googleapis.com'
MODELS = [m for m in os.environ.get('GEMINI_MODELS', 'gemini-flash-lite-latest,gemini-3.1-flash-lite,gemini-2.5-flash-lite,gemma-4-31b-it').split(',') if m]
CHUNK = int(os.environ.get('GEMINI_CHUNK', '900'))
PROMPT = """You are editing a machine transcript of a recorded Torah shiur given by Rabbi Akiva Gutnicki, in English mixed with Hebrew and Aramaic, on the writings of Rav Tzadok HaKohen of Lublin. The shiur is titled: {title}.
This is part {i} of {n} of the transcript.

Rewrite this part as a clean, readable, edited transcript:
- Keep the speaker's own words, order, voice and content. Do not summarize, shorten, add ideas or explain. Keep his examples, stories, dedications and asides.
- Edit for readability: delete repeated words and stutters ("their their their" -> "their", "a a" -> "a"), false starts, and empty fillers ("you know", "like", "um", "so so"). Smooth broken sentences into grammatical ones using his words.
- Where the speech recognizer garbled a word or phrase, replace it with what he most likely said, using the context and the reference text below. Write only the corrected word; never show the wrong word or alternatives in brackets. Use [?] after a word only when you truly cannot tell.
- Write ALL Hebrew and Aramaic in Hebrew letters WITHOUT nikkud, including everyday Torah words he says in Hebrew: שיעור, זכות, פרשה, ספר, שבת, תפילות, חסידות, רבי, הקדמה, עילוי, ברכה, השם (for "Hashem"), גמרא, מדרש, פסוק, and names of sefarim and people (רב צדוק הכהן, איזביצא, דוד המלך). Leave English words and names of modern people in English.
- When he reads from the sefer or quotes a pasuk, Gemara or Midrash, write the quotation exactly as in the reference text or the source, in Hebrew letters.
- Ignore any headings already in the input. Add your own: a line beginning "## " where a major new topic begins, and a line beginning "### " for subtopics within it, in English (a short Hebrew phrase may be included). Put each heading right before the paragraph it describes{cont}.
- Your output must be about as long as the input part: this is an edit, not a summary.
- No timestamps. Separate paragraphs with a blank line. Output only the edited transcript text.
{note}

Reference text from the sefer being taught (unvocalized):
<<<
{ref}
>>>

Transcript part {i} of {n}:
<<<
{text}
>>>"""

lock = threading.Lock(); state = {'daily': False, 'last': 0.0}
RPM = float(os.environ.get('GEMINI_RPM', '30'))
def throttle():
    with lock:
        wait = state['last'] + 60.0 / RPM - time.time()
        if wait > 0: time.sleep(wait)
        state['last'] = time.time()

def call(model, payload):
    throttle()
    req = urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', method='POST', data=json.dumps(payload).encode(),
                                 headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'})
    for attempt in range(7):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:400]
            if e.code == 429: raise RuntimeError(('daily:' if ('PerDay' in body or 'per day' in body) else 'rate:') + body)
            if e.code in (500, 503) and attempt < 6:
                time.sleep(30 * (attempt + 1)); continue
            raise RuntimeError(f'{e.code}: {body}')
        except Exception as e:
            if attempt < 6: time.sleep(20); continue
            raise

def edit(text, title, ref, i, n):
    p = PROMPT.format(title=title, i=i, n=n, ref=ref or '(none)', text=text, note=os.environ.get('GEMINI_NOTE', ''),
                      cont='; begin with a "## " heading' if i == 1 else '; this part continues the previous one, so begin with a "### " or "## " heading only if a new topic starts here')
    payload = {'contents': [{'parts': [{'text': p}]}], 'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 32768, 'thinkingConfig': {'thinkingBudget': 0}}}
    last = None; dead = set()
    for rnd in range(12):
        order = MODELS[rnd % len(MODELS):] + MODELS[:rnd % len(MODELS)]
        rated = 0
        for m in order:
            if m in dead: continue
            try:
                try: res = call(m, payload)
                except RuntimeError as e:
                    if not str(e).startswith('400'): raise
                    p2 = json.loads(json.dumps(payload)); p2['generationConfig'].pop('thinkingConfig'); res = call(m, p2)
                c = res['candidates'][0]
                out = ''.join(x.get('text', '') for x in c['content']['parts']).strip()
                if len(out.split()) < 0.55 * len(text.split()): raise RuntimeError(f'too short ({len(out.split())} vs {len(text.split())})')
                return out, m
            except RuntimeError as e:
                last = e; msg = str(e)
                if msg.startswith('daily'): dead.add(m); print(f'  {m}: daily limit reached', flush=True)
                elif msg.startswith('rate'): rated += 1
                elif msg.startswith('too short'): print(f'  {m}: {msg}', flush=True)
                else: print(f'  {m} failed: {msg[:150]}', flush=True)
        if len(dead) == len(MODELS): raise RuntimeError('daily: all models')
        if not rated: break
        time.sleep(20)
    raise last

def chunks(paras):
    out, cur, w = [], [], 0
    for p in paras:
        cur.append(p); w += len(p.split())
        if w >= CHUNK: out.append(cur); cur, w = [], 0
    if cur:
        if out and w < 400: out[-1] += cur
        else: out.append(cur)
    return out

def job(work, name):
    if state['daily']: return
    src = open(f'{work}/in/{name}').read().split('\n\n')
    title, paras = src[0].strip(), [p for p in src[1:] if p.strip()]
    ref = open(f'{work}/ref/{name}').read() if os.path.exists(f'{work}/ref/{name}') else ''
    parts = chunks(paras); os.makedirs(f'{work}/out/parts', exist_ok=True)
    for i, ch in enumerate(parts, 1):
        pf = f'{work}/out/parts/{name[:-4]}.{i:02d}.txt'
        if os.path.exists(pf): continue
        try:
            txt, m = edit('\n\n'.join(ch), title, ref, i, len(parts))
        except RuntimeError as e:
            if str(e).startswith('daily'): state['daily'] = True; print('Daily Gemini limit reached', flush=True); return
            print(f'{name} part {i}: kept unedited ({str(e)[:150]})', flush=True)
            txt, m = '\n\n'.join(ch), 'unedited'
        open(pf, 'w').write(txt)
        print(f'{time.strftime("%H:%M:%S")} {name} part {i}/{len(parts)} done ({m}, {len(txt.split())} words)', flush=True)
    done = [f'{work}/out/parts/{name[:-4]}.{i:02d}.txt' for i in range(1, len(parts) + 1)]
    if all(os.path.exists(f) for f in done):
        open(f'{work}/out/{name}', 'w').write(title + '\n\n' + '\n\n'.join(open(f).read() for f in done))

if __name__ == '__main__':
    try:
        with urllib.request.urlopen(urllib.request.Request(API+'/v1beta/models?pageSize=200', headers={'x-goog-api-key': KEY})) as r:
            print('models:', ' '.join(m['name'].split('/')[-1] for m in json.loads(r.read())['models'] if 'generateContent' in m.get('supportedGenerationMethods',[])), flush=True)
    except Exception as e: print('model list failed', e)
    work = sys.argv[1]
    names = sorted(f for f in os.listdir(f'{work}/in') if f.endswith('.txt') and not os.path.exists(f'{work}/out/{f}'))
    with cf.ThreadPoolExecutor(int(os.environ.get('GEMINI_THREADS', '5'))) as ex:
        list(ex.map(lambda n: job(work, n), names))
    print('finished', len(os.listdir(f'{work}/out')) - 1, 'transcripts edited', flush=True)
