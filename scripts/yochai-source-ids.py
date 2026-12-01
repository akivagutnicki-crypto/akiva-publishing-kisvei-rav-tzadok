#!/usr/bin/env python3
"""Yochai ids for every source the reader's paragraph connections quote or cite (dist/library/accuracy/connections and
created), plus the edition notes' sources already in sources/mafteach/yochai-source-ids.json.
Writes that file again: ids (Yochai canonical id -> Sefaria ref), per (Sefaria ref -> library passages that cite it).
Only the sources Yochai links densely are mapped: Tanach, Bavli, Midrash Rabbah, Mishnah Berurah (see the yochai-kg skill)."""
import glob, json, re
OUT = 'sources/mafteach/yochai-source-ids.json'
old = json.load(open(OUT))
TANACH = {'Genesis': 'bereishit', 'Exodus': 'shemot', 'Leviticus': 'vayikra', 'Numbers': 'bamidbar', 'Deuteronomy': 'devarim'}
RABBAH = {'Bereshit Rabbah': 'bereishit-rabbah', 'Shemot Rabbah': 'shemot-rabbah', 'Vayikra Rabbah': 'vayikra-rabbah',
          'Bamidbar Rabbah': 'bamidbar-rabbah', 'Devarim Rabbah': 'devarim-rabbah'}
BAVLI = ('Berakhot Shabbat Eruvin Pesachim Rosh_Hashanah Yoma Sukkah Beitzah Taanit Megillah Moed_Katan Chagigah Yevamot Ketubot Nedarim Nazir '
         'Sotah Gittin Kiddushin Bava_Kamma Bava_Metzia Bava_Batra Sanhedrin Makkot Shevuot Avodah_Zarah Horayot Zevachim Menachot Chullin '
         'Bekhorot Arakhin Temurah Keritot Meilah Tamid Niddah').replace('_', ' ').split(' ')
BAVLI = [b.replace('~', ' ') for b in ' '.join(BAVLI).replace('Rosh Hashanah', 'Rosh~Hashanah').replace('Moed Katan', 'Moed~Katan')
         .replace('Bava Kamma', 'Bava~Kamma').replace('Bava Metzia', 'Bava~Metzia').replace('Bava Batra', 'Bava~Batra').replace('Avodah Zarah', 'Avodah~Zarah').split(' ')]
def yid(ref):
    m = re.match(r'^(.+?) (\d+):(\d+)$', ref)
    if m and m[1] in TANACH: return f'{TANACH[m[1]]}_{m[2]}_{m[3]}'
    if m and m[1] in RABBAH: return f'{RABBAH[m[1]]}_{m[2]}_{m[3]}'
    if m and m[1] == 'Mishnah Berurah': return f'mishnah-berurah_{m[2]}_{m[3]}'
    m = re.match(r'^(.+?) (\d+)([ab]):(\d+)$', ref)
    if m and m[1] in BAVLI:
        i = (int(m[2]) - 1) * 2 + (1 if m[3] == 'a' else 2)
        return f"bavli-{m[1].lower().replace(' ', '-')}_{i}_{m[4]}"
    return None
ids, per = dict(old['ids']), {k: set(v) for k, v in old['per'].items()}
for f in glob.glob('dist/library/accuracy/connections/*.json') + glob.glob('dist/library/accuracy/created/*.json'):
    for sec, placed in json.load(open(f)).items():
        for n, items in placed.items():
            if n == '?': continue
            for x in items:
                ref = x[0]; y = yid(ref)
                if not y: continue
                ids[y] = ref; per.setdefault(ref, set()).add(sec)
json.dump({'ids': ids, 'per': {k: sorted(v) for k, v in per.items()},
           'note': 'Sources the reader cites (edition notes and the paragraph connections) that Yochai links densely: Tanach, Bavli, Midrash Rabbah, Mishnah Berurah. ids: Yochai canonical id -> Sefaria ref; per: Sefaria ref -> library passages citing it.'},
          open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
print('ids', len(ids), 'was', len(old['ids']))
