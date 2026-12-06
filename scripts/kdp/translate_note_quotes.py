"""Translate the Hebrew/Aramaic excerpts quoted in a KDP edition's English footnotes.

Usage: translate_note_quotes.py <items.json> <out.json>   (GEMINI_API_KEY in the environment)
Items: {k, ref, he, kind}; kind "sulam" items are re-pointed to the Zohar paragraph the
Sulam comments on, and that Zohar text is translated instead.
Output: {k: {"ref": display ref, "en": English}}; reruns resume from the existing output.
"""
import json, os, sys, time, urllib.parse, urllib.request

KEY = os.environ['GEMINI_API_KEY']; API = 'https://generativelanguage.googleapis.com'
MODELS = ['gemini-flash-latest', 'gemini-flash-lite-latest', 'gemini-3.1-flash-lite']
dead = set()

def http_json(url, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={'User-Agent': 'akiva-publishing', 'Content-Type': 'application/json', **(headers or {})})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.load(r)

def sefaria(path):
    for i in range(4):
        try: return http_json('https://www.sefaria.org/api/' + path)
        except Exception as e: err = e; time.sleep(3 * (i + 1))
    raise err

def zohar_for(sulam_ref):
    """'Sulam on Zohar, Terumah 648(:1)' -> (Zohar ref, Aramaic text)."""
    base = sulam_ref.split(':')[0]
    links = sefaria('links/' + urllib.parse.quote(base.replace(' ', '_')) + '?with_text=0')
    zr = next((l['ref'] for l in links if l.get('ref', '').startswith('Zohar, ')), None)
    if not zr: return None, None
    t = sefaria('v3/texts/' + urllib.parse.quote(zr.replace(' ', '_')) + '?version=hebrew&return_format=text_only')
    he = t['versions'][0]['text'] if t.get('versions') else ''
    while isinstance(he, list): he = ' '.join(x if isinstance(x, str) else ' '.join(map(str, x)) for x in he)
    return zr, he[:1400]

PROMPT = """You translate excerpts quoted inside the English footnotes of a scholarly English edition of Rav Tzadok HaKohen of Lublin (Akiva Publishing).
For each item, translate the Hebrew/Aramaic excerpt into faithful, fluent English.
Rules:
- Translate only what the excerpt says. If it starts or ends mid-sentence, begin or end the English with "…". Drop a word cut off at either edge.
- Expand abbreviations (e.g. הקב"ה = the Holy One, blessed be He; רז"ל = our Sages of blessed memory; ע"ש = see there).
- Divine names: "Hashem" (for the Tetragrammaton, ה', השם), "God" for אלקים. Use Ashkenazi forms: Shabbos, Bereishis, Shemos, Moshe, Yaakov, Avraham, Yitzchak, Yosef, mitzvah, tzaddik, Torah, Gemara, Mishnah.
- Quoted verses: translate them inside quotation marks; keep any source given in the excerpt, in parentheses, in English (e.g. (Bereishis 1:1), (Berachos 6b)).
- Plain English; no notes, no brackets of your own, no transliterated Hebrew except established terms.
Return only a JSON array: [{"k": <key>, "en": "<English>"}] with one entry per item, same keys.

Items:
"""

def call(model, prompt):
    payload = {'contents': [{'parts': [{'text': prompt}]}], 'generationConfig': {'temperature': 0.2, 'responseMimeType': 'application/json'}}
    r = http_json(f'{API}/v1beta/models/{model}:generateContent', json.dumps(payload).encode(), {'x-goog-api-key': KEY})
    return json.loads(r['candidates'][0]['content']['parts'][0]['text'])

def ask(prompt):
    for attempt in range(8):
        for m in MODELS:
            if m in dead: continue
            try: return call(m, prompt)
            except urllib.error.HTTPError as e:
                if e.code == 429 and attempt >= 2: dead.add(m)
                elif e.code == 404: dead.add(m)
                print(m, e.code, flush=True)
            except Exception as e:
                print(m, 'error', str(e)[:120], flush=True)
        if len(dead) == len(MODELS): raise SystemExit('all models unavailable; rerun to resume')
        time.sleep(20 * (attempt + 1))
    raise SystemExit('gave up')

def main():
    items = json.load(open(sys.argv[1])); out_path = sys.argv[2]
    out = json.load(open(out_path)) if os.path.exists(out_path) else {}
    for it in items:
        it['k'] = str(it['k'])
        if it['kind'] == 'sulam' and it['k'] not in out:
            zr, he = zohar_for(it['ref'])
            it['display'] = zr; it['he'] = he
            print('sulam', it['ref'], '->', zr, flush=True)
    todo = [it for it in items if it['k'] not in out and it.get('he')]
    for i in range(0, len(todo), 15):
        chunk = todo[i:i + 15]
        body = json.dumps([{'k': it['k'], 'source': it.get('display') or it['ref'], 'excerpt': it['he']} for it in chunk], ensure_ascii=False)
        res = ask(PROMPT + body)
        got = {str(r['k']): r['en'] for r in res if isinstance(r, dict) and 'k' in r and 'en' in r}
        for it in chunk:
            if it['k'] in got:
                out[it['k']] = {'ref': it.get('display') or it['ref'], 'en': got[it['k']]}
        json.dump(out, open(out_path, 'w'), ensure_ascii=False, indent=0)
        print(f'{len(out)}/{len(items)}', flush=True)
        time.sleep(4)
    print('done', len(out), 'of', len(items))

if __name__ == '__main__':
    main()
