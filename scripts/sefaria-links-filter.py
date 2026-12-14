#!/usr/bin/env python3
"""Keep the Sefaria links between halachic codes and the Talmud (Bavli, Yerushalmi). usage: filter.py in.csv... out.csv.gz"""
import csv, gzip, sys, re, collections
csv.field_size_limit(10**9)
CODE = re.compile(r"^(Shulchan Arukh|Tur,|Mishneh Torah|Kitzur Shulchan Arukh|Arukh HaShulchan|Mishnah Berurah|Magen Avraham|Beit Yosef|Shulchan Arukh HaRav|Chokhmat Adam|Sefer Mitzvot Gadol|Sefer HaChinukh|Be'er HaGolah|Arukh HaShulchan HeAtid)")
TALMUD = re.compile(r"^(Jerusalem Talmud |Berakhot|Shabbat|Eruvin|Pesachim|Yoma|Sukkah|Beitzah|Rosh Hashanah|Taanit|Megillah|Moed Katan|Chagigah|Yevamot|Ketubot|Nedarim|Nazir|Sotah|Gittin|Kiddushin|Bava Kamma|Bava Metzia|Bava Batra|Sanhedrin|Makkot|Shevuot|Avodah Zarah|Horayot|Zevachim|Menachot|Chullin|Bekhorot|Arakhin|Temurah|Keritot|Meilah|Tamid|Niddah) ")
out = gzip.open(sys.argv[-1], 'wt', newline=''); w = csv.writer(out); n = 0; types = collections.Counter(); hdr = None
for f in sys.argv[1:-1]:
    with open(f, newline='', encoding='utf-8') as fh:
        r = csv.reader(fh); h = next(r)
        if hdr is None: hdr = h; w.writerow(h); print('header', h)
        for row in r:
            a, b = row[0], row[1]
            if (CODE.match(a) and TALMUD.match(b)) or (CODE.match(b) and TALMUD.match(a)):
                w.writerow(row); n += 1; types[row[2] if len(row) > 2 else ''] += 1
out.close(); print('kept', n, types.most_common(20))
