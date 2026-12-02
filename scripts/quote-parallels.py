#!/usr/bin/env python3
"""Outside passages (Chassidus, Kabbalah, Machshava, Mussar) that quote the same source a library passage quotes or cites.
Our own quotation matcher, for every source the paragraph connections hold (not only those Yochai links densely).
usage: quote-parallels.py source-texts.jsonl.gz genre-corpus.jsonl.gz  -> sources/mafteach/quote-parallels.json
A match needs five words in a row of the source (after normalizing spelling), made of phrases that are rare in the
outside corpus (a 4-word phrase found in more than 20 outside passages does not count)."""
import glob, gzip, json, re, sys, collections
SRC, CORPUS = sys.argv[1], sys.argv[2]
OUT = 'sources/mafteach/quote-candidates.json'   # not shown until the meaning check passes (see embeddings/)
GENRE = {'Chasidut': 'Chassidus', 'Chassidus': 'Chassidus', 'Musar': 'Mussar', 'Mussar': 'Mussar', 'Jewish Thought': 'Machshava', 'Machshava': 'Machshava', 'Kabbalah': 'Kabbalah'}
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
def words(s):
    s = re.sub(r'[֑-ׇ]', '', s or '')
    s = re.sub(r'<[^>]+>', ' ', s)
    w = re.sub(r'[^א-ת ]', ' ', s.translate(FIN)).split()
    return [x.replace('ו', '').replace('י', '') or x for x in w if len(x) > 1]   # ו/י spelling ignored
K = 4
# editors' footnote apparatus and modern introductions quote sources as references, not as teachings
SKIP = re.compile(r'^(Notes by Rabbi Yehoshua Hartman|Sources and References on|What is the Talmud|BePardes HaChasidut|Talks of Yeshayahu Leibowitz|'
                  r'Celebrating Life|Ceremony and Celebration|Future Tense|Morality;|Not in God.s Name|Radical Then|The Dignity of Difference|'
                  r'The Great Partnership|The Home We Build Together|To Heal a Fractured World|Dirshuni|Halakhah and Aggadah|Bein HaShitin|'
                  r'Talmud Series|Justice in the Jewish State|Moreh Nevukhei HaZeman|Words of Peace and Truth)')
# modern, academic and reference works: they quote sources as references or in a different world of discourse
# 1. which library passages quote or cite which source
per = collections.defaultdict(set)
for f in glob.glob('dist/library/accuracy/connections/*.json') + glob.glob('dist/library/accuracy/created/*.json'):
    for sec, placed in json.load(open(f)).items():
        for n, items in placed.items():
            if n != '?':
                for x in items: per[x[0]].add(sec)
# 2. the cited sources' text, as 4-word phrases
text, tanakh = {}, set()
for l in gzip.open(SRC):
    d = json.loads(l)
    if d['ref'] in per:
        text[d['ref']] = words(d['he'])
        if d.get('cat', '').startswith('Tanakh'): tanakh.add(d['ref'])
phr = collections.defaultdict(set)
for ref, w in text.items():
    for i in range(len(w) - K + 1): phr[tuple(w[i:i + K])].add(ref)
print('sources cited', len(per), 'with text', len(text), 'phrases', len(phr), flush=True)
# 3. the outside corpus: phrase frequency, and each passage's hits
docs, hits, df = [], [], collections.Counter()
for l in gzip.open(CORPUS):
    d = json.loads(l)
    if d.get('genre') not in GENRE or SKIP.match(d['ref']): continue
    w = words(d['he']); pos = collections.defaultdict(list)
    for i in range(len(w) - K + 1):
        t = tuple(w[i:i + K])
        if t in phr: pos[t].append(i)
    for t in pos: df[t] += 1
    if pos: docs.append((d['ref'], d.get('he_title') or d['title'], GENRE[d['genre']])); hits.append(pos)
print('outside passages with any shared phrase', len(docs), flush=True)
# 4. a source is quoted when two consecutive rare phrases of it (five words in a row) appear in the passage
quoted = collections.defaultdict(list)   # source ref -> [(run length, doc index)]
for j, pos in enumerate(hits):
    bysrc = collections.defaultdict(set)
    for t, ii in pos.items():
        if df[t] > 20: continue
        for ref in phr[t]:
            for i in ii: bysrc[ref].add(i)
    for ref, ii in bysrc.items():
        ii = sorted(ii); best = run = 1
        for a, b in zip(ii, ii[1:]):
            run = run + 1 if b == a + 1 else 1; best = max(best, run)
        if best + K - 1 >= (8 if ref in tanakh else 5): quoted[ref].append((best + K - 1, j))   # a pasuk needs 8 words in a row
print('sources quoted outside', len(quoted), flush=True)
# 5. per library passage: up to 4, the longest quotations first, one per outside book
out, stats = {}, collections.Counter()
for ref, lst in quoted.items():
    lst.sort(reverse=True)
    for lib in per[ref]:
        out.setdefault(lib, []).extend((n, docs[j], ref) for n, j in lst[:12])
final = {}
for lib, cand in out.items():
    cand.sort(key=lambda x: -x[0]); seen, books, keep = set(), set(), []
    for n, (dref, he, genre), via in cand:
        if dref in seen or he in books: continue
        seen.add(dref); books.add(he); keep.append([dref, he, genre, via, 'quotes', n])
        if len(keep) == 10: break   # candidates; the meaning check keeps the best 4
    final[lib] = keep; stats['links'] += len(keep)
stats['passages'] = len(final)
json.dump({'version': '2026-12-01', 'source': 'Our own quotation matching: outside passages quoting five or more words in a row of a source the passage quotes or cites',
           'stats': dict(stats, sources=len(per), sources_with_text=len(text), sources_quoted=len(quoted)), 'passages': final},
          open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print(json.dumps(stats))
