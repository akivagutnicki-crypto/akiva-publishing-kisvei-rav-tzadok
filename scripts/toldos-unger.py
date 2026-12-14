#!/usr/bin/env python3
"""Toldos HaKohen on the live Reader: keep only Shmuel Unger's 1923 text.
The 1966 Jerusalem edition marks its own additions with asterisk notes ("כל ההערות הבאות בציון כוכב וחצי סוגר כזה (*)
המה מהמו"ל החדש"). This removes the new publisher's title page, his notes and their markers, and his full list of
printed works (Chapter 10), adds a plain list of the works printed by 1923, and renumbers the row-keyed links.
usage: toldos-unger.py <site dir> [--dry-run]"""
import json, re, sys, pathlib
site = pathlib.Path(sys.argv[1]); dry = '--dry-run' in sys.argv
D = site / 'library/data/toldos-hakohen'
KEYS = ['Title Page', 'Author’s Preface', 'Original Contents'] + [f'Chapter {i}' for i in range(1, 12)] + ['Thirteen Teachings and Guidance', 'Responsum']
DROP = {'Author’s Preface': [6], 'Chapter 2': [18], 'Chapter 3': [11], 'Chapter 4': [11, 12, 17], 'Chapter 6': [17],
        'Chapter 7': [10, 17], 'Chapter 8': [8, 12, 15], 'Chapter 9': [3, 8, 10, 19], 'Chapter 10': list(range(4, 29)),
        'Thirteen Teachings and Guidance': [0]}
STRIP_HE = [r'<br><br>\*\) קדושין \(מ&quot;ט ע&quot;ב\)\.', r'<br><br>\(\*\) מגילה \(כ&quot;ט\)\.',
            r'\s*\(\)', r'\s*\(\*\*?\)', r'\s*\*\*?\)', r'(?<=הגמרא)\*', r'\s*\*(?=\.)']
STRIP_EN = [r'\s*\(\*\*?\)', r'\s*\(\)']
TITLE = [{'p': [['ספר תולדות הכהן מלובלין<br><br>ימי חייו, קורותיו וספריו של רבי צדוק הכהן מלובלין<br><br>חובר ע&quot;י הר&quot;ר שמואל אונגר<br><br>לובלין, תרפ&quot;ג',
                 'Toldos HaKohen of Lublin<br><br>The life, history and works of Rabbi Tzadok HaKohen of Lublin<br><br>by Shmuel Unger<br><br>Lublin, 5683 (1923)']]}]
BOOKS = [('[הוספה במהדורה זו] ספרי רבינו שנדפסו עד זמן כתיבת הספר (אלול תרפ&quot;ג):', '[Added in this edition.] The works of Rav Tzadok HaKohen that had been printed by the time this biography was written (Elul 5683):'),
         ('פרי צדיק, על התורה, ימים נוראים ומועדים, ובראש חלק א׳ קדושת שבת וקונטרס שביתת שבת (לובלין, משנת תרס&quot;א)', 'Pri Tzaddik, on the Torah, the Yamim Nora’im and the festivals, with Kedushas HaShabbos and Kuntres Shevisas Shabbos at the head of the first volume (Lublin, from 5661 / 1901)'),
         ('צדקת הצדיק (לובלין, תרס&quot;ב)', 'Tzidkas HaTzaddik (Lublin, 5662 / 1902)'),
         ('רסיסי לילה, עם קונטרס דברי חלומות (לובלין, תרס&quot;ג)', 'Resisei Layla, with Kuntres Divrei Chalomos (Lublin, 5663 / 1903)'),
         ('תפארת צבי, שו&quot;ת על יורה דעה, חלק א׳ וחלק ב׳ (בילגורייא, תרס&quot;ט)', 'Tiferes Tzvi, responsa on Yoreh De’ah, Parts I and II (Biłgoraj, 5669 / 1909)'),
         ('דובר צדק (פיעטרקוב, תרע&quot;א)', 'Dover Tzedek (Piotrków, 5671 / 1911)'),
         ('מחשבות חרוץ (פיעטרקוב, תרע&quot;ב)', 'Machshavos Charutz (Piotrków, 5672 / 1912)'),
         ('דברי סופרים, עם ספר הזכרונות ולקוטי מאמרים (לובלין, תרע&quot;ג)', 'Divrei Soferim, with Sefer HaZichronos and Likkutei Maamarim (Lublin, 5673 / 1913)'),
         ('משיב צדק, עם ד׳ הדרושים לבר מצוה שלו (פיעטרקוב, תרפ&quot;א)', 'Meshiv Tzedek, with the four derashos of his bar mitzvah (Piotrków, 5681 / 1921)'),
         ('פוקד עקרים, עם אגרת הקודש (פיעטרקוב, תרפ&quot;ב)', 'Poked Akarim, with Iggeres HaKodesh (Piotrków, 5682 / 1922)')]
remap = {}; report = {}
for n, key in enumerate(KEYS):
    f = D / f'{n}.json'; rows = json.loads(f.read_text())
    if key == 'Title Page':
        new = TITLE; remap[key] = {0: 0}
    else:
        drop = set(DROP.get(key, [])); new = []; m = {}
        for i, r in enumerate(rows):
            if i in drop: continue
            m[i] = len(new)
            for p in r.get('p', []):
                for pat in STRIP_HE: p[0] = re.sub(pat, '', p[0])
                if len(p) > 1:
                    for pat in STRIP_EN: p[1] = re.sub(pat, '', p[1])
            new.append(r)
        remap[key] = m
        if key == 'Chapter 10': new += [{'p': [[h, e]]} for h, e in BOOKS]
    left = [s[:80] for r in new for p in r.get('p', []) for s in p if re.search(r'\*|\(\)', re.sub(r'<[^>]+>', '', s))]
    report[key] = (len(rows), len(new), left)
    if not dry: f.write_text(json.dumps(new, ensure_ascii=False, separators=(',', ':')))
for k, v in report.items(): print(f'{k}: {v[0]} -> {v[1]} rows', 'LEFT MARKERS ' + str(v[2]) if v[2] else '')
assert not any(v[2] for v in report.values()), 'asterisk markers left'
# row-keyed data: "<Book>, <Section> <row>" (1-based)
def move(sec, row1):
    m = remap.get(sec); return None if m is None or (row1 - 1) not in m else m[row1 - 1] + 1
L = json.loads((D / 'links.json').read_text()); kept = dropped = 0
for sec_ref, items in list(L.items()):
    sec = sec_ref.split(', ', 1)[1]; out = []
    for it in items:
        a = it['a']; k, _, num = a.rpartition(' '); nr = move(sec, int(num))
        if nr is None: dropped += 1; continue
        it['a'] = f'{k} {nr}'; out.append(it); kept += 1
    if out: L[sec_ref] = out
    else: del L[sec_ref]
print('links kept', kept, 'dropped (on removed notes)', dropped)
A = site / 'library/accuracy/created/toldos-hakohen.json'
if A.is_file():
    C = json.loads(A.read_text()); a_k = a_d = 0
    for sec_ref, rows in list(C.items()):
        sec = sec_ref.split(', ', 1)[1]; nrows = {}
        for r, v in rows.items():
            nr = move(sec, int(r))
            if nr is None: a_d += 1; continue
            nrows[str(nr)] = v; a_k += 1
        C[sec_ref] = nrows
    print('accuracy rows kept', a_k, 'dropped', a_d)
T = json.loads((D / 'toc.json').read_text())
T.setdefault('version', {})['title'] = 'Shmuel Unger’s text (Lublin, 1923) with Akiva Publishing’s English translation; the 1966 publisher’s additions removed'
T['version']['source'] = 'Hebrew: Toldos HaKohen MiLublin by Shmuel Unger (preface dated Lublin, 11 Elul 5683). The notes, title page and book list added in the Jerusalem 1966 edition are omitted. English: Akiva Publishing translation.'
if not dry:
    (D / 'links.json').write_text(json.dumps(L, ensure_ascii=False, separators=(',', ':')))
    if A.is_file(): A.write_text(json.dumps(C, ensure_ascii=False, separators=(',', ':')))
    (D / 'toc.json').write_text(json.dumps(T, ensure_ascii=False, separators=(',', ':')))
print('dry run' if dry else 'written')
