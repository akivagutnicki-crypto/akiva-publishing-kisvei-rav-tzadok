"""Build the running-head plan for a KDP docx: ordered [heading text, label] pairs.
usage: runheads.py <book key> <docx> <out.json>
Labels: "<Work> · Siman Gimmel" (Os for Likkutei Maamarim and Eis HaOchel)."""
import sys, re, json, zipfile
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
NIK = re.compile(r'[֑-ׇ]')
ONES = {'א': 'Aleph', 'ב': 'Beis', 'ג': 'Gimmel', 'ד': 'Daled', 'ה': 'Hei', 'ו': 'Vav', 'ז': 'Zayin', 'ח': 'Ches', 'ט': 'Tes',
        'י': 'Yud', 'כ': 'Kaf', 'ך': 'Kaf', 'ל': 'Lamed', 'מ': 'Mem', 'ם': 'Mem', 'נ': 'Nun', 'ן': 'Nun', 'ס': 'Samech', 'ע': 'Ayin', 'פ': 'Pei', 'ף': 'Pei',
        'צ': 'Tzadi', 'ץ': 'Tzadi', 'ק': 'Kuf', 'ר': 'Reish', 'ש': 'Shin', 'ת': 'Tav'}
VAL = {'א': 1, 'ב': 2, 'ג': 3, 'ד': 4, 'ה': 5, 'ו': 6, 'ז': 7, 'ח': 8, 'ט': 9, 'י': 10, 'כ': 20, 'ל': 30, 'מ': 40, 'נ': 50, 'ס': 60, 'ע': 70, 'פ': 80, 'צ': 90, 'ק': 100, 'ר': 200, 'ש': 300, 'ת': 400}
def heb_name(letters):
    letters = re.sub(r'[^א-ת]', '', NIK.sub('', letters))
    return '-'.join(ONES[c] for c in letters) if letters else None
def heb_from_int(n):
    out = ''
    for v, c in sorted(((v, c) for c, v in VAL.items()), reverse=True):
        while n >= v:
            if n in (15, 16): out += 'ט' + ('ו' if n == 15 else 'ז'); n = 0; break
            out += c; n -= v
    return out
WORDNUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10}
SECTION_NAMES = {'alef': 'Aleph', 'aleph': 'Aleph', 'beit': 'Beis', 'beis': 'Beis', 'gimel': 'Gimmel', 'gimmel': 'Gimmel'}

key, src, out = sys.argv[1:4]
root = etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
ps = list(root.iter(q('p')))
st = [(p.find('.//' + q('pStyle')).get(q('val')) if p.find('.//' + q('pStyle')) is not None else '') for p in ps]
tx = [''.join(x.text or '' for x in p.iter(q('t'))).strip() for p in ps]
start = max(k for k in range(len(ps)) if st[k] == 'PubTOC') + 1
WORKS = {'ds': ['Divrei Soferim', 'Sefer HaZichronos HaKatzar', 'Sefer HaZichronos HaAruch'],
         'mc': ['Machshavos Charutz', 'Poked Akarim'],
         'yk': ['Yisrael Kedoshim', 'Sichas Malachei HaShareis', 'Sichas Sheidim', 'Kuntres Eis HaOchel'],
         'lm1': [], 'lm2': []}[key]
work = 'Likkutei Maamarim' if key.startswith('lm') else (WORKS[0] if WORKS else '')
plan = []; maamar = ''; part = ''; last_k = -9
HEBR = re.compile(r'[\u05D0-\u05EA]')
for k in range(start, len(ps)):
    s, t = st[k], tx[k]
    if not t: continue
    if s not in ('PubChapter', 'PubTopic', 'PubOis'): last_k = -9; continue
    plain = NIK.sub('', t); label = None
    noun = 'Os' if key.startswith('lm') or work == 'Kuntres Eis HaOchel' else ('Seif' if key == 'ds' else 'Siman')
    m = re.search(r'\[([א-ת]{1,3})\]', plain) if len(plain) < 12 else None                 # [כה]
    m2 = re.search(r'(?:^|\s)או?ת\s+([א-ת]{1,3})(?:[\s\'׳״"]|$)', plain)                                           # אוֹת ג׳
    m3 = re.match(r'^(?:Ois|Os|Siman|Section)\s+(\d+)\b', t)                                  # Ois 4 / Section 1
    m4 = re.match(r'^Section\s+(Alef|Aleph|Beit|Beis|Gimel|Gimmel)\b', t)
    m5 = re.search(r'(?:^|— )Chapter\s+(One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|\d+)\b', t)
    m6 = re.search(r'(?:^|— |\. )Parashas\s+([A-Z][A-Za-z’\' ]+?)(?:[:,.—–]|$)', t)
    if s == 'PubChapter' and t in WORKS:
        work = t; part = ''; label = work
    elif key.startswith('lm') and s == 'PubChapter':
        maamar = re.sub(r':.*$', '', t).strip(); label = f'Likkutei Maamarim · {maamar}'
    elif key.startswith('lm') and s == 'PubTopic' and not HEBR.search(t):
        if plan and ' · Os ' in plan[-1][1] and last_k >= 0: plan.append([t, plan[-1][1]]); last_k = k; continue   # the os's own title
        maamar = t; label = f'Likkutei Maamarim · {maamar}'
    elif m6:
        part = 'Parashas ' + m6.group(1).strip(); label = f'{work} · {part}'
        ms = re.search(r'\bSiman\s+(\d+)', t)
        if ms: label += f' · Siman {heb_name(heb_from_int(int(ms.group(1))))}'
    elif m or m2 or m3 or m4:
        if m: name = heb_name(m.group(1))
        elif m2: name = heb_name(m2.group(1))
        elif m4: name = SECTION_NAMES[m4.group(1).lower()]
        else: name = heb_name(heb_from_int(int(m3.group(1))))
        base = f'Likkutei Maamarim · {maamar}' if key.startswith('lm') else work
        label = f'{base} · {noun} {name}'
    elif m5 and s in ('PubChapter', 'PubTopic'):
        n = WORDNUM.get(m5.group(1).lower()) or int(m5.group(1))
        base = f'{work} · {part}' if part else work
        label = f'{base} · Perek {heb_name(heb_from_int(n))}'
    if label: plan.append([t, label]); last_k = k
json.dump(plan, open(out, 'w'), ensure_ascii=False, indent=0)
print(key, len(plan), 'running-head marks;', plan[:2], plan[len(plan) // 2:len(plan) // 2 + 2])
