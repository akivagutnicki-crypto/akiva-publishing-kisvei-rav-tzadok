#!/usr/bin/env python3
"""Send shiur recordings (already in R2) to Gemini and save Hebrew-English draft transcripts.

Usage: gemini-transcribe.py <out_dir> <r2-key> [<r2-key> ...]   (GEMINI_API_KEY in the environment)
"""
import json, os, sys, time, urllib.request, urllib.error

KEY = os.environ['GEMINI_API_KEY']
API = 'https://generativelanguage.googleapis.com'
AUDIO = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
MODELS = [m for m in os.environ.get('GEMINI_MODELS', 'gemini-flash-latest').split(',') if m]
PROMPT = """You are transcribing a recorded Torah shiur (lecture) given in English mixed with Hebrew and Aramaic, mostly on the writings of Rav Tzadok HaKohen of Lublin.

Write a complete, verbatim transcript of the whole recording, from the first word to the last. Do not summarize, shorten or skip anything.
- Write every Hebrew or Aramaic word or quotation in Hebrew letters with full nikkud (vowel points), exactly as said. Write English in English.
- When the speaker reads from a sefer, give the full quoted passage in Hebrew letters.
- Do not include timestamps.
- Mark questions or comments from the audience on their own line beginning "Audience:".
- Start a new paragraph at each change of topic.
- Where a word is unclear, write your best reading followed by [?].
Output plain text only."""

def call(req, timeout=600):
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            body = e.read().decode('utf-8', 'replace')[:500]
            if e.code in (429, 500, 503) and attempt < 5:
                wait = 60 * (attempt + 1)
                print(f'  Gemini busy or rate-limited ({e.code}); waiting {wait}s', flush=True)
                time.sleep(wait); continue
            raise SystemExit(f'Gemini error {e.code}: {body}')

def transcribe(r2key, out_dir):
    with urllib.request.urlopen(urllib.request.Request(AUDIO + r2key, headers={'User-Agent': 'akiva-gemini-transcribe/1.0'}), timeout=300) as r:
        audio = r.read()
    print(f'{r2key}: {len(audio)} bytes', flush=True)
    start = urllib.request.Request(API + '/upload/v1beta/files', method='POST', data=json.dumps({'file': {'display_name': r2key}}).encode(),
        headers={'x-goog-api-key': KEY, 'X-Goog-Upload-Protocol': 'resumable', 'X-Goog-Upload-Command': 'start',
                 'X-Goog-Upload-Header-Content-Length': str(len(audio)), 'X-Goog-Upload-Header-Content-Type': 'audio/mpeg', 'Content-Type': 'application/json'})
    _, h, _ = call(start)
    up = urllib.request.Request(h['X-Goog-Upload-URL'], method='POST', data=audio,
        headers={'X-Goog-Upload-Command': 'upload, finalize', 'X-Goog-Upload-Offset': '0', 'Content-Length': str(len(audio))})
    _, _, body = call(up)
    f = json.loads(body)['file']
    while f.get('state') == 'PROCESSING':
        time.sleep(10)
        _, _, body = call(urllib.request.Request(API + '/v1beta/' + f['name'], headers={'x-goog-api-key': KEY}))
        f = json.loads(body)
    assert f.get('state') == 'ACTIVE', f
    payload = {'contents': [{'parts': [{'file_data': {'mime_type': 'audio/mpeg', 'file_uri': f['uri']}}, {'text': PROMPT}]}],
               'generationConfig': {'temperature': 0.2, 'maxOutputTokens': 65536}}
    last = None
    for model in MODELS:
        try:
            _, _, body = call(urllib.request.Request(f'{API}/v1beta/models/{model}:generateContent', method='POST', data=json.dumps(payload).encode(),
                                                     headers={'x-goog-api-key': KEY, 'Content-Type': 'application/json'}), timeout=1800)
            res = json.loads(body); break
        except SystemExit as e:
            last = e; print(f'  {model} failed: {e}', flush=True)
    else:
        raise last
    cand = res['candidates'][0]
    text = ''.join(p.get('text', '') for p in cand['content']['parts'])
    base = os.path.join(out_dir, r2key[:-4])
    open(base + '.txt', 'w').write(text)
    json.dump({'key': r2key, 'model': res.get('modelVersion', model), 'finishReason': cand.get('finishReason'), 'usage': res.get('usageMetadata'),
               'words': len(text.split())}, open(base + '.json', 'w'), indent=1)
    try: call(urllib.request.Request(API + '/v1beta/' + f['name'], method='DELETE', headers={'x-goog-api-key': KEY}))
    except SystemExit: pass
    print(f'  done: {len(text.split())} words, finish={cand.get("finishReason")}', flush=True)

if __name__ == '__main__':
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for k in sys.argv[2:]:
        if os.path.exists(os.path.join(out, k[:-4] + '.txt')): print('already transcribed', k); continue
        try: transcribe(k, out)
        except SystemExit as e:
            if 'per day' in str(e) or 'PerDay' in str(e):
                print('Daily Gemini limit reached; finished drafts are kept. Run again after midnight Pacific.', flush=True); break
            print(f'  skipped {k}: {e}', flush=True)
