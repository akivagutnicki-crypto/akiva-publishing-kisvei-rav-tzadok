#!/usr/bin/env python3
"""Sod Yesharim maamar headlines and paragraph sub-headlines: drafts -> cleaned, reviewed headings -> reader data source + HaMafteach.

Usage: build_headings.py DRAFTS_DIR   (the drafts-*.json files of .github/workflows/sy-headings.yml, from the embed-data branch)

1. Cleans every draft: Ashkenazi names (Noach, not Noah), no "Examining ..."/"Exploring ..." openers, no quotes or final periods.
2. Applies the reviewed corrections in sources/akiva/emes-yesharim-editions/sod-yesharim-heading-fixes.json
   ({section key: {paragraph n: {"newMaamar": bool, "headline": str, "sub": str}}}); a fix always wins over a draft.
3. Numbers the maamarim of each section and writes sources/akiva/emes-yesharim-editions/sod-yesharim-headings.json,
   which scripts/sod_yesharim_headings.py puts into the live reader (run by the Mafteach release).
4. Files every headline and sub-headline in the HaMafteach concordance (sources/mafteach/concordance.jsonl.gz) as a heading of
   the sefer, under the index topics its words name, so topic search reaches the Sod Yesharim maamarim. Earlier Sod Yesharim
   heading entries (ids ax-sy-*) are replaced, so a re-run is safe.
"""
import gzip, json, re, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
ED = REPO / 'sources/akiva/emes-yesharim-editions'
FIXES = ED / 'sod-yesharim-heading-fixes.json'
OUT = ED / 'sod-yesharim-headings.json'
CONC = REPO / 'sources/mafteach/concordance.jsonl.gz'
GLOSS = REPO / 'sources/mafteach/glossary.json'
BOOK = 'Sod Yesharim'

NAMES = [(r"\bNoah\b", 'Noach'), (r"\bAbraham\b", 'Avraham'), (r"\bAbram\b", 'Avram'), (r"\bIsaac\b", 'Yitzchak'), (r"\bJacob\b", 'Yaakov'),
         (r"\bJoseph\b", 'Yosef'), (r"\bMoses\b", 'Moshe'), (r"\bAaron\b", 'Aharon'), (r"\bSolomon\b", 'Shlomo'), (r"\bShelomo\b", 'Shlomo'),
         (r"\bEsau\b", 'Esav'), (r"\bLaban\b", 'Lavan'), (r"\bRachel\b", 'Rochel'), (r"\bRebecca\b", 'Rivkah'), (r"\bRebekah\b", 'Rivkah'),
         (r"\bSarah\b", 'Sarah'), (r"\bJudah\b", 'Yehudah'), (r"\bBenjamin\b", 'Binyamin'), (r"\bReuben\b", 'Reuven'), (r"\bLevi\b", 'Levi'),
         (r"\bEgypt\b", 'Mitzrayim'), (r"\bEgyptians\b", 'Mitzriyim'), (r"\bSabbath\b", 'Shabbos'), (r"\bShabbat\b", 'Shabbos'),
         (r"\bSukkot\b", 'Sukkos'), (r"\bShavuot\b", 'Shavuos'), (r"\bChanukkah\b", 'Chanukah'), (r"\bHanukkah\b", 'Chanukah'),
         (r"\bteshuva\b", 'teshuvah'), (r"\brepentance\b", 'teshuvah'), (r"\bGod's\b", "Hashem's"), (r"\bGod\b", 'Hashem'), (r"\bthe Lord\b", 'Hashem'),
         (r"\bLord\b", 'Hashem'), (r"\bIsraelites\b", 'Bnei Yisrael'), (r"\bTemple\b", 'Beis HaMikdash'), (r"\bTabernacle\b", 'Mishkan'),
         (r"\bMalkhut\b", 'Malchus'), (r"\bMalchut\b", 'Malchus'), (r"\bda'at\b", "da'as"), (r"\bDa'at\b", "Da'as"), (r"\bShekhinah\b", 'Shechinah'),
         (r"\bTorah's\b", "Torah's"), (r"\bMishkan\b", 'Mishkan'), (r"\bPassover\b", 'Pesach'), (r"\bPharaoh\b", 'Pharaoh'), (r"\bEden\b", 'Eden'),
         (r"\bTzaddik\b", 'tzaddik'), (r"\bYom Kippur\b", 'Yom Kippur'), (r"\bRosh Hashana\b", 'Rosh Hashanah'), (r"\bTishrei\b", 'Tishrei'),
         (r"\bMessiah\b", 'Mashiach'), (r"\bmessianic\b", 'Mashiach'), (r"\bElijah\b", 'Eliyahu'), (r"\bTamar\b", 'Tamar'), (r"\bDinah\b", 'Dinah'),
         (r"\bBalaam\b", 'Bilam'), (r"\bAmalek\b", 'Amalek'), (r"\bHaman\b", 'Haman'), (r"\bMordecai\b", 'Mordechai'), (r"\bEsther\b", 'Esther'),
         (r"\bJerusalem\b", 'Yerushalayim'), (r"\bSinai\b", 'Sinai'), (r"\bAdam\b", 'Adam'), (r"\bEve\b", 'Chavah'), (r"\bCain\b", 'Kayin'), (r"\bAbel\b", 'Hevel')]
OPENERS = r'(?:Examining|Exploring|Explaining|Discussing|Understanding|Analyzing|Analysing|Contrasting|Tracing|Describing|Interpreting|Introducing|Elaborating on|Elaborating|Clarifying|Reflecting on|Reflecting|Investigating|Considering|Detailing|Outlining|Presenting|Highlighting|Illustrating|Establishing|Defining|Connecting|Comparing|Linking|Relating|Revealing|Demonstrating|Addressing|Identifying|Delving into|Unpacking)'
LEADS = r'(?:The (?:concept|idea|notion|meaning|role|significance|nature|theme|teaching|principle|question|purpose|importance) of|An exploration of|A discussion of|An explanation of)'


def tidy(s, sentence=False):
    if not s: return s
    s = re.sub(r'[“”"«»]', '', str(s)).strip()
    s = re.sub(r"^[‘']|[’']$", '', s).strip()
    s = re.sub(r'\s+', ' ', s).rstrip('.;:,')
    s = re.sub(r'^(?:Maamar|Ma\'amar)\s*\d*\s*[:·-]?\s*', '', s, flags=re.I)
    for pat, rep in NAMES: s = re.sub(pat, rep, s)
    for _ in range(2):
        s = re.sub('^' + OPENERS + r'\s+(how|why|what|whether)\b', lambda m: m.group(1).capitalize(), s)
        s = re.sub('^' + OPENERS + r'\s+', '', s)
        s = re.sub('^' + LEADS + r'\s+', '', s, flags=re.I)
    s = re.sub(r'^(?:the|a|an)\s+(?=[A-Z])', lambda m: m.group(0).capitalize(), s)
    if s: s = s[0].upper() + s[1:]
    return s.strip()


def load_drafts(d):
    out = {}
    for f in sorted(Path(d).glob('drafts-*.json')):
        for key, paras in json.loads(f.read_text(encoding='utf-8')).items():
            out.setdefault(key, {}).update(paras)
    return out


def sections():
    secs = []
    for part in (1, 2):
        secs += json.load(gzip.open(ED / f'Sod_Yesharim.part{part}.json.gz'))
    return secs


# --- Where a maamar starts --------------------------------------------------------------------------------------------
# The drafts flag far too many starts (about two paragraphs in three). In the print a maamar opens with the pasuk it
# explains, or with a fresh source (a gemara, a Zohar, a midrash); a paragraph that opens with a connective (ו..., כי,
# אכן, ״(שם״ ...) carries the maamar before it on. So: a paragraph opens a maamar when its first words are the words of
# the pasuk its first source note quotes, or when the draft flags it and it opens with a fresh source.
NIKKUD = re.compile(r'[\u0591-\u05C7]')
FRESH = re.compile(r'^(?:איתא|בזה[ו]?ר|בזוהר|בגמרא|במדרש|במכילתא|בספרי|בתקוני|בתיקוני|בירושלמי|בפסיקתא|בילקוט|בתנחומא|במשנה|בברייתא|אמר רבי|אמר רב|תנו רבנן|תניא|רבן|רבי|במסכת|בפרקי)')

def heb_words(t):
    t = NIKKUD.sub('', t).replace('־', ' ')
    t = re.sub(r'\bה[׳\']|\bהשם\b', 'יהוה', t)
    return re.findall(r'[\u05D0-\u05EA]+', t)

TORAH = re.compile(r'^(?:Source(?: of the quoted words)?: )?(?:Bereishis|Shemos|Vayikra|Bamidbar|Devarim) \d')

def torah_quotes(items):
    """The pesukim of the Chumash that the section's source notes quote, as joined Hebrew letters."""
    out = set()
    for it in items:
        for fn in it.get('footnotes') or []:
            for par in fn.get('paragraphs') or []:
                t = str(par.get('text', '')) if isinstance(par, dict) else str(par)
                m = re.match(r'(?:Source(?: of the quoted words)?: )?(.*?) — “([^”]+)”', t)
                if m and TORAH.match(m.group(1)): out.add(''.join(heb_words(m.group(2))))
    return out

def opens_with_pasuk(it, quotes):
    first = heb_words(' '.join(x[0] for x in it['p'][:3]))[:3]
    if len(first) < 3: return False
    j = ''.join(first)
    return any(j in q for q in quotes)

def opens_maamar(it, flagged, quotes):
    if opens_with_pasuk(it, quotes): return True
    return bool(flagged) and bool(FRESH.match(' '.join(heb_words(' '.join(x[0] for x in it['p'][:2]))[:3])))


def build(drafts):
    fixes = json.loads(FIXES.read_text(encoding='utf-8')) if FIXES.exists() else {}
    heads, missing = {}, []
    for s in sections():
        key = s['key']; items = [it for it in s['items'] if 'p' in it]; paras = [it['n'] for it in items]
        d, fx = drafts.get(key, {}), fixes.get(key, {}); quotes = torah_quotes(items)
        k = 0; rows = {}
        for i, n in enumerate(paras):
            a = dict(d.get(str(n)) or {}); a.update(fx.get(str(n)) or {})
            if not a: missing.append(f'{key} {n}'); continue
            f = fx.get(str(n)) or {}
            new = i == 0 or (bool(f['newMaamar']) if 'newMaamar' in f else opens_maamar(items[i], a.get('newMaamar') or a.get('headline'), quotes))
            sub = tidy(a.get('sub'), sentence=True)
            row = {'maamar': None, 'headline': None, 'sub': sub}
            if new:
                k += 1; row['maamar'] = k
                row['headline'] = tidy(a.get('headline'))
            else:
                row['maamar'] = k
                if a.get('headline'): row['_borrow'] = tidy(a['headline'])   # a title drafted for a paragraph inside the maamar
            rows[str(n)] = row
        # a maamar whose opening paragraph has no drafted title takes the first title drafted inside it, else its sub-headline
        first = {}
        for n, row in rows.items():
            if row['headline'] is not None or row['maamar'] not in first: first.setdefault(row['maamar'], n)
        for m, n0 in first.items():
            if not rows[n0]['headline']:
                b = next((r['_borrow'] for r in rows.values() if r['maamar'] == m and r.get('_borrow')), None)
                rows[n0]['headline'] = b or rows[n0]['sub']
        for row in rows.values():
            row.pop('_borrow', None)
            if row['headline'] and row['sub'] and row['sub'].lower() == row['headline'].lower(): row['sub'] = None
        heads[key] = rows
    return heads, missing


# --- HaMafteach: the headings as headings of the sefer, under the topics they name ---------------------------------------
STOP = {'torah', 'hashem', 'israel', 'yisrael', 'return', 'holiness', 'light', 'world', 'man', 'person', 'life', 'truth', 'heart', 'king',
        'name', 'day', 'days', 'night', 'time', 'good', 'evil', 'fire', 'water', 'sin', 'love', 'fear', 'joy', 'peace', 'soul', 'body', 'land',
        # common English words whose glossary sense is too narrow for a heading (checked against the drafts)
        'the world', 'self', 'essence', 'power', 'order', 'sign', 'impurity', 'doubt', 'opening', 'seasons', 'vineyard',
        'heaven', 'concealment', 'tree', 'earth', 'circles', 'dawn', 'masculine', 'receptivity', 'conception', 'corruption',
        'failure', 'curse', 'fruit', 'distance', 'illusion', 'slavery', 'boundaries', 'uncertainty'}


def topic_matcher():
    G = json.loads(GLOSS.read_text(encoding='utf-8'))
    phr = {}
    for t in G['terms']:
        for f in [t.get('en')] + list(t.get('en_alt') or []) + list(t.get('ashk') or []) + list(t.get('sef') or []):
            f = (f or '').strip().lower()
            f = re.sub(r'\s*\(.*?\)', '', f)
            if len(f) < 4 or f in STOP: continue
            phr.setdefault(f, set()).add((t['id'], t.get('n', 0)))
    keys = sorted(phr, key=len, reverse=True)
    rx = [(k, re.compile(r"(?<![\w'])" + re.escape(k) + r"(?![\w'])")) for k in keys]
    def match(text):
        low = ' ' + text.lower() + ' '; hits = []
        for k, r in rx:
            if r.search(low):
                low = r.sub(' ', low)
                best = max(phr[k], key=lambda x: x[1])[0]
                if best not in hits: hits.append(best)
            if len(hits) >= 2: break
        return hits
    return match


def concordance(heads):
    match = topic_matcher()
    old = [json.loads(l) for l in gzip.open(CONC, 'rt', encoding='utf-8')]
    keep = [e for e in old if not str(e.get('id', '')).startswith('ax-sy-')]
    new = []
    def add(ref, text, tids):
        base = dict(v='axj', c='ir', p=0, ax=1, r=[[BOOK, ref]], x='t', hd=1)
        if tids:
            for t in tids: new.append(dict(base, T=t, t=text, id=f'ax-sy-{len(new) + 1}'))
        else:
            new.append(dict(base, Th='כותרות הספר — headings of the sefer', t=text, id=f'ax-sy-{len(new) + 1}'))
    for key, rows in heads.items():
        for n, h in rows.items():
            ref = f'{BOOK}, {key}:{n}'
            if h.get('headline'): add(ref, h['headline'], match(h['headline']))
            if h.get('sub'): add(ref, h['sub'], match(h['sub']))
    with gzip.open(CONC, 'wt', encoding='utf-8', compresslevel=9) as fo:
        for e in keep + new: fo.write(json.dumps(e, ensure_ascii=False, separators=(',', ':')) + '\n')
    return len(new), sum(1 for e in new if 'T' in e)


if __name__ == '__main__':
    drafts = load_drafts(sys.argv[1])
    heads, missing = build(drafts)
    OUT.write_text(json.dumps(heads, ensure_ascii=False, indent=0), encoding='utf-8')
    n = sum(len(v) for v in heads.values()); m = sum(1 for v in heads.values() for h in v.values() if h.get('headline'))
    print(f'Sod Yesharim headings: {n} paragraphs, {m} maamarim, {len(missing)} without a draft')
    if missing: print('  without a draft:', ', '.join(missing[:40]))
    c, t = concordance(heads)
    print(f'HaMafteach concordance: {c} Sod Yesharim heading entries, {t} filed under index topics')
