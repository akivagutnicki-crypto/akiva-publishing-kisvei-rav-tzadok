#!/usr/bin/env python3
"""Replace the Reader's notes in the KDP v8 books with the hand-vetted notes of the KDP Word editions.

Input: sources/akiva/overlays/kdp-v8-notes/<book>.json.gz, made from the linked KDP Word files: the Word edition's
Hebrew word stream and every note (label, body, verified Sefaria / Kisvei links) with the Hebrew word it follows.
Each note is placed on the Reader's own Hebrew by aligning the two word streams (consonants only; vav and yud,
nikkud, punctuation and inline source brackets ignored), then anchored after that word in its phrase.

usage: kdp-v8-notes.py <site root> [--dry-run] [--report out.json]
"""
import json, gzip, re, sys, html, difflib
from pathlib import Path

PAYLOAD = Path(__file__).resolve().parent.parent / 'sources/akiva/overlays/kdp-v8-notes'
BOOKS = [  # code, payload keys (in order), reader slug(s), leaf filter
    ('KH', ['kh'], ['kometz-haminchah'], None),
    ('OZ', ['oz'], ['ohr-zarua-latzadik'], None),
    ('MC', ['mc'], ['machshavot-charutz'], None),
    ('PA', ['pa'], ['poked-akarim'], None),
    ('DC', ['dc'], ['divrei-chalomot'], None),
    ('IH', ['ih'], ['iggeret-hakodesh'], None),
    ('LT', ['lt'], ['likkutei-torah-on-shabbat'], None),
    ('RL', ['rl1', 'rl2'], ['resisei-layla'], None),
    ('PH', ['pid'], ['peri-tzadik'], r'Pidyon HaBen — Maamar'),
    ('AT', ['am'], ['peri-tzadik'], r'Kuntres Amalah Shel Torah, \d'),
]
# Hand-checked placements where the Reader's wording differs from the Word edition (13 Dec 2026):
# OZ 23 sits on the heading of os 1 in the Word edition; the Reader has no phrase there, so it goes on the os's first phrase.
# PA 325 (formerly MC 437) and RL 568 follow a citation that the Reader writes differently; the note goes after the whole citation.
OVERRIDES = {('OZ', 1, 23): 'next-row', ('PA', 1, 325): 'phrase-end', ('RL', 1, 568): 'phrase-end'}
# The Reader's inline citation for this Bereishis Rabbah passage reads 46:4; "דַּיָּהּ לָעָרְלָה עַד כָּאן" is 46:3
# (Sefaria, Bereshit Rabbah 46:3). Same length, so no note offset moves.
TEXTFIX = [('PA', 'לערלה עד כאן', '[מ״ו:ד׳]', '[מ״ו:ג׳]')]
EDITION = 'Akiva Publishing KDP edition (December 2026): hand-vetted English source notes'
HEB = re.compile(r'[א-ת]')
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
def norm(w):
    w = re.sub(r'[^א-ת]', '', w).translate(FIN)
    return w.replace('ו', '').replace('י', '') or w
def plain(s):  # the Reader anchors on DOM textContent
    return html.unescape(re.sub(r'<[^>]*>', '', str(s)))
def words_with_ends(text):
    return [(norm(m.group(0)), m.end()) for m in re.finditer(r'\S+', text) if HEB.search(m.group(0)) and norm(m.group(0))]

def toc_ids(node, out):
    if isinstance(node, dict):
        if 'id' in node: out.append(str(node['id']))
        for c in node.get('children', []) or []: toc_ids(c, out)
    elif isinstance(node, list):
        for c in node: toc_ids(c, out)
    return out

def leaves(site, slug, pattern):
    d = site / 'library/data' / slug
    toc = json.loads((d / 'toc.json').read_text())
    ids = [i for i in toc_ids(toc.get('toc', toc), []) if (d / (i + '.json')).is_file()]
    seen = set(); out = []
    for i in ids:
        if i in seen: continue
        seen.add(i); rows = json.loads((d / (i + '.json')).read_text())
        if pattern:
            heads = ' '.join(r.get('h', '') for r in rows[:3] if isinstance(r, dict))
            if not re.search(pattern, heads): continue
        out.append((d / (i + '.json'), rows))
    return out

def place(payload_words, lib_words):
    sm = difflib.SequenceMatcher(None, payload_words, lib_words, autojunk=False)
    mp = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): mp[a + k] = b + k
    return mp, sm.ratio()

def build_note(code, number, printed, vol, src, row, pi):
    he, en = plain(row['p'][pi][0]), plain(row['p'][pi][1])
    return {}

def run(site, dry=False):
    report = {}
    for code, keys, slugs, pattern in BOOKS:
        L = []
        for slug in slugs: L += leaves(site, slug, pattern)
        assert L, 'No Reader leaves for ' + code
        for c, where, old, new in TEXTFIX:
            if c != code: continue
            bare = lambda x: re.sub(r'[\u0591-\u05c7]', '', plain(x))
            hits = [(row, i) for path, rows in L for row in rows if isinstance(row, dict) and row.get('p') for i, pair in enumerate(row['p']) if where in bare(pair[0]) and old in bare(pair[0])]
            if not hits:
                done = [1 for path, rows in L for row in rows if isinstance(row, dict) and row.get('p') for pair in row['p'] if where in bare(pair[0]) and new in bare(pair[0])]
                assert len(done) == 1, f'{code}: text fix target found 0 times'
                print('  text fix', code, 'already applied', flush=True)
                continue
            assert len(hits) == 1, f'{code}: text fix target found {len(hits)} times'
            row, i = hits[0]
            assert row['p'][i][0].count(old) == 1, 'raw text differs: ' + repr(row['p'][i][0][-120:])
            row['p'][i][0] = row['p'][i][0].replace(old, new)
            en = row['p'][i][1]
            if en.count('46:4') == 1: row['p'][i][1] = en.replace('46:4', '46:3')
            print('  text fix', code, '->', plain(row['p'][i][0])[-60:], '|', plain(row['p'][i][1])[-80:], flush=True)
        lw, loc = [], []
        for li, (path, rows) in enumerate(L):
            for ri, row in enumerate(rows):
                if not isinstance(row, dict) or not row.get('p'): continue
                for pi, pair in enumerate(row['p']):
                    for w, e in words_with_ends(plain(pair[0])):
                        lw.append(w); loc.append((li, ri, pi, e))
        placed = []; stats = {'exact': 0, 'near': 0, 'context': 0, 'approximate': 0}
        number = 0
        for vol, key in enumerate(keys, 1):
            P = json.loads(gzip.decompress((PAYLOAD / (key + '.json.gz')).read_bytes()))
            mp, ratio = place(P['words'], lw)
            stats['ratio' + str(vol)] = round(ratio, 4)
            for note in P['notes']:
                w = note['w']; k = w
                while k >= 0 and k not in mp: k -= 1
                if w in mp: target = mp[w]; how = 'exact'
                elif k >= 0 and w - k <= 8: target = mp[k]; how = 'near'
                else:
                    target = None
                    ctx = note['ctx'][-3:]
                    guess = mp[k] if k >= 0 else 0
                    for j in range(max(0, guess - 400), min(len(lw) - len(ctx), guess + 800)):
                        if lw[j:j + len(ctx)] == ctx: target = j + len(ctx) - 1; how = 'context'; break
                    if target is None: target = guess; how = 'approximate'
                stats[how] += 1; number += 1
                placed.append((number, vol, note, target, how))
        total = len(placed)
        assert stats['approximate'] <= max(2, total * 0.02), f'{code}: too many unplaced notes {stats}'
        # clear the old notes and insert the vetted ones
        for path, rows in L:
            for row in rows:
                if isinstance(row, dict) and 'footnotes' in row: row['footnotes'] = []
        for number, vol, note, target, how in placed:
            li, ri, pi, end = loc[target]
            rows = L[li][1]; row = rows[ri]
            ov = OVERRIDES.get((code, vol, note['n']))
            if ov == 'phrase-end':
                end = len(plain(row['p'][pi][0]).rstrip()); how = 'checked'
            elif ov == 'next-row':
                li, ri = next((a, j) for a in range(li, len(L)) for j in range(ri + 1 if a == li else 0, len(L[a][1]))
                              if isinstance(L[a][1][j], dict) and L[a][1][j].get('p'))
                rows = L[li][1]; pi = 0; row = rows[ri]; end = len(plain(row['p'][0][0]).rstrip()); how = 'checked'
            if ov: print('  checked placement', code, vol, note['n'], '->', L[li][0].name, 'after:', plain(row['p'][pi][0])[:end][-80:], flush=True)
            he, en = plain(row['p'][pi][0]), plain(row['p'][pi][1])
            paragraphs = []
            for para in note['paragraphs']:
                rich = []
                for r in para:
                    x = {'text': r['text']}
                    if r.get('bold'): x['bold'] = True
                    if r.get('href'): x['href'] = r['href']
                    rich.append(x)
                paragraphs.append({'text': ''.join(r['text'] for r in rich), 'rich': rich})
            label = ''.join(r['text'] for r in note['paragraphs'][0] if r.get('bold')).strip() if note['paragraphs'] else ''
            sid = f'KDP8-{code}-{number:04d}'
            fn = {'number': number, 'sourceId': sid, 'placementId': sid + '-1', 'phraseIndex': pi,
                  'kind': 'parallel' if re.match(r'(Compare|Parallel)', label) else 'source',
                  'paragraphs': paragraphs,
                  'sources': [{'ref': s['ref'], 'url': s['url'], 'connectionsUrl': s['connectionsUrl'], 'role': 'source'} for s in note['sources']],
                  'heWord': len(re.findall(r'\S+', he[:end])), 'heCharOffset': end, 'heAnchorPrefix': he[:end],
                  'enCharOffset': len(en), 'enAnchorPrefix': en,
                  'verificationStatus': 'verified', 'verificationNote': EDITION,
                  'provenance': {'edition': EDITION, 'volume': vol if len(keys) > 1 else None, 'printedNumber': note['n'], 'placement': how}}
            row.setdefault('footnotes', []).append(fn)
        for path, rows in L:
            for row in rows:
                if isinstance(row, dict) and 'footnotes' in row:
                    row['footnotes'].sort(key=lambda f: f['number'])
                    if not row['footnotes']: del row['footnotes']
        # verify every anchor against the Reader text
        n = 0
        for path, rows in L:
            for row in rows:
                for fn in (row.get('footnotes') or []) if isinstance(row, dict) else []:
                    he = plain(row['p'][fn['phraseIndex']][0])
                    assert he[:fn['heCharOffset']] == fn['heAnchorPrefix'] and fn['heCharOffset'] >= 1
                    assert all(s['url'].startswith('https://') for s in fn['sources'])
                    n += 1
        assert n == total, f'{code}: placed {n} of {total}'
        stats['notes'] = total; stats['leaves'] = len(L); report[code] = stats
        if not dry:
            for path, rows in L: path.write_text(json.dumps(rows, ensure_ascii=False, separators=(',', ':')))
        print(code, json.dumps(stats), flush=True)
    return report

if __name__ == '__main__':
    site = Path(sys.argv[1]); dry = '--dry-run' in sys.argv
    rep = run(site, dry)
    if '--report' in sys.argv: Path(sys.argv[sys.argv.index('--report') + 1]).write_text(json.dumps(rep, indent=1))
