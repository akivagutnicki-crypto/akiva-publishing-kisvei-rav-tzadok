#!/usr/bin/env python3
"""Edit machine transcripts of shiurim with Gemini: clean garbled text, Hebrew in Hebrew letters, add headings.

Usage: gemini-edit.py <work_dir>   (reads <work_dir>/in/*.txt and ref/*.txt, writes <work_dir>/out/*.txt; GEMINI_API_KEY in the environment)
"""
import json, os, sys, time, re, urllib.request, urllib.error, concurrent.futures as cf, threading

KEY = os.environ['GEMINI_API_KEY']
API = 'https://generativelanguage.googleapis.com'
MODELS = [m for m in os.environ.get('GEMINI_MODELS', 'gemini-flash-latest,gemini-flash-lite-latest').split(',') if m]
CHUNK = 2200
PROMPT = """You are editing a machine transcript of a recorded Torah shiur given by Rabbi Akiva Gutnicki, in English mixed with Hebrew and Aramaic, on the writings of Rav Tzadok HaKohen of Lublin. The shiur is titled: {title}.
This is part {i} of {n} of the transcript.

Rewrite this part as a clean, readable transcript:
- Keep the speaker's own words, order, voice and content. Do not summarize, shorten, add ideas or explain. Keep his examples, stories and asides.
- Remove only stutters, false starts, repeated filler words and recording chatter.
- Where the speech recognizer garbled a word or phrase, write what he most likely said, using the context and the reference text below. If you cannot tell, write your best reading followed by [?].
- Write every Hebrew or Aramaic word, term, name or quotation in Hebrew letters WITHOUT nikkud (for example פרשה, תורה, השם, רבי צדוק, מדרש רבה). Transliterated Hebrew in the transcript must become Hebrew letters.
- When he reads from the sefer or quotes a pasuk, Gemara or Midrash, write the quotation exactly as it appears in the reference text or the source, in Hebrew letters.
- Keep English as English. Keep his dedications and blessings.
- Add structure: a line beginning "## " for each major section heading and a line beginning "### " for each subheading, in English (a short Hebrew phrase may be included). Every part should have at least one "## " heading at its start{cont}.
- No timestamps. Separate paragraphs with a blank line. Output only the edited transcript text.

Reference text from the sefer being taught (unvocalized):
<<<
{ref}
>>>

Transcript part {i} of {n}:
<<<
{text}
>>>"""

lock = threading.Lock(); state = {'daily': False}

def call(model, payload):
    req = urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', method='POST', data=json.dumps(payload).encode(),
                                 headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'})
    for attempt in range(7):
        try:
            with urllib.request.urlopen(req, timeout=900) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:400]
            if e.code == 429 and ('PerDay' in body or 'per day' in body): raise RuntimeError('daily:' + body)
            if e.code in (429, 500, 503) and attempt < 6:
                time.sleep(30 * (attempt + 1)); continue
            raise RuntimeError(f'{e.code}: {body}')
        except Exception as e:
            if attempt < 6: time.sleep(20); continue
            raise

def edit(text, title, ref, i, n):
    p = PROMPT.format(title=title, i=i, n=n, ref=ref or '(none)', text=text,
                      cont='' if i == 1 else ' (continue the structure of the earlier parts; the first heading may continue the previous section)')
    payload = {'contents': [{'parts': [{'text': p}]}], 'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 32768}}
    last = None
    for m in MODELS:
        try:
            res = call(m, payload); c = res['candidates'][0]
            out = ''.join(x.get('text', '') for x in c['content']['parts']).strip()
            if len(out.split()) < 0.6 * len(text.split()): raise RuntimeError(f'too short ({len(out.split())} vs {len(text.split())}), finish={c.get("finishReason")}')
            return out, m
        except RuntimeError as e:
            last = e; print(f'  {m} failed: {str(e)[:200]}', flush=True)
    raise last

def chunks(paras):
    out, cur, w = [], [], 0
    for p in paras:
        cur.append(p); w += len(p.split())
        if w >= CHUNK: out.append(cur); cur, w = [], 0
    if cur:
        if out and w < 500: out[-1] += cur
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
            if str(e).startswith('daily'): state['daily'] = True; print('Daily Gemini limit reached', flush=True)
            else: print(f'{name} part {i} skipped: {str(e)[:200]}', flush=True)
            return
        open(pf, 'w').write(txt)
        print(f'{name} part {i}/{len(parts)} done ({m}, {len(txt.split())} words)', flush=True)
    done = [f'{work}/out/parts/{name[:-4]}.{i:02d}.txt' for i in range(1, len(parts) + 1)]
    if all(os.path.exists(f) for f in done):
        open(f'{work}/out/{name}', 'w').write(title + '\n\n' + '\n\n'.join(open(f).read() for f in done))

if __name__ == '__main__':
    work = sys.argv[1]
    names = sorted(f for f in os.listdir(f'{work}/in') if f.endswith('.txt') and not os.path.exists(f'{work}/out/{f}'))
    with cf.ThreadPoolExecutor(int(os.environ.get('GEMINI_THREADS', '3'))) as ex:
        list(ex.map(lambda n: job(work, n), names))
    print('finished', len(os.listdir(f'{work}/out')) - 1, 'transcripts edited', flush=True)
