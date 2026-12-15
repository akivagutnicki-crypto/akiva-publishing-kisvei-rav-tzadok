#!/usr/bin/env python3
"""Keep the Sefaria links between halachic codes and the Talmud (Bavli, Yerushalmi). usage: filter.py in.csv... out.csv.gz"""
import csv, gzip, sys, re, collections
csv.field_size_limit(10**9)
CODE = re.compile(r"^(Shulchan Arukh|Tur,|Mishneh Torah|Kitzur Shulchan Arukh|Arukh HaShulchan|Mishnah Berurah|Magen Avraham|Beit Yosef|Shulchan Arukh HaRav|Chokhmat Adam|Sefer Mitzvot Gadol|Sefer HaChinukh|Be'er HaGolah|Arukh HaShulchan HeAtid)")
TALMUD = re.compile(r"^(Jerusalem Talmud |Berakhot|Shabbat|Eruvin|Pesachim|Yoma|Sukkah|Beitzah|Rosh Hashanah|Taanit|Megillah|Moed Katan|Chagigah|Yevamot|Ketubot|Nedarim|Nazir|Sotah|Gittin|Kiddushin|Bava Kamma|Bava Metzia|Bava Batra|Sanhedrin|Makkot|Shevuot|Avodah Zarah|Horayot|Zevachim|Menachot|Chullin|Bekhorot|Arakhin|Temurah|Keritot|Meilah|Tamid|Niddah) ")
out = gzip.open(sys.argv[-1], 'wt', newline=''); w = csv.writer(out); n = 0; types = collections.Counter(); hdr = None
out2 = gzip.open(sys.argv[-1].replace('code-talmud', 'bavli-yerushalmi'), 'wt', newline=''); w2 = csv.writer(out2); n2 = 0; t2 = collections.Counter()
YER = re.compile(r'^Jerusalem Talmud ')
MISH = re.compile(r'^Mishnah (?!Berurah)')
MCOMM = re.compile(r"^(Bartenura on Mishnah|Tosafot Yom Tov on Mishnah|Rambam on Mishnah|Yachin on Mishnah|Boaz on Mishnah|Tiferet Yisrael|Melekhet Shelomoh on Mishnah|Ikar Tosafot Yom Tov on Mishnah|Tosafot Rabbi Akiva Eiger on Mishnah|Mishnat Eretz Yisrael on Mishnah|Rash on Mishnah|Rosh on Mishnah)")
BH = re.compile(r"^Be'er HaGolah on Shulchan Arukh")
out4 = gzip.open(sys.argv[-1].replace('code-talmud', 'beer-hagolah'), 'wt', newline=''); w4 = csv.writer(out4); n4 = 0
out3 = gzip.open(sys.argv[-1].replace('code-talmud', 'mishnah'), 'wt', newline=''); w3 = csv.writer(out3); n3 = 0; t3 = collections.Counter()
# links of every Bavli, Yerushalmi and Mishneh Torah segment to Tanach, halachah, Mishnah, Talmud, Midrash and Tosefta (for the Halachah Library readers)
MT = re.compile(r'^Mishneh Torah, ')
KEEP = {'Tanakh', 'Halakhah', 'Mishnah', 'Talmud', 'Midrash', 'Tosefta'}
out5 = gzip.open(sys.argv[-1].replace('code-talmud', 'reader'), 'wt', newline=''); w5 = csv.writer(out5); n5 = 0; t5 = collections.Counter()
# Sefaria's own placement of the Talmud commentaries that are stored per amud (Rashba, Ritva, Maharsha ...): commentary -> line
CPL = re.compile(r"^(Rashba|Ritva|Chiddushei Ramban|Chidushei Halachot|Chidushei Agadot|Maharam|Penei Yehoshua|Rashash|Chiddushei Rabbi Akiva Eiger|Rabbeinu Chananel|Rabbeinu Gershom|Tosafot Rid|Shita Mekubetzet|Shita Mekubbetzet|Steinsaltz|Ran|Meiri|Rosh|Nimukei Yosef) on ")
out6 = gzip.open(sys.argv[-1].replace('code-talmud', 'commentary-place'), 'wt', newline=''); w6 = csv.writer(out6); n6 = 0
for f in sys.argv[1:-1]:
    with open(f, newline='', encoding='utf-8') as fh:
        r = csv.reader(fh); h = next(r)
        if hdr is None: hdr = h; w.writerow(h); w2.writerow(h); w3.writerow(h); w4.writerow(h); print('header', h)
        for row in r:
            a, b = row[0], row[1]
            for x, y in ((a, b), (b, a)):
                if CPL.match(x) and TALMUD.match(y): w6.writerow([x, y, row[2] if len(row) > 2 else '']); n6 += 1
            ca, cb = (row[5] if len(row) > 5 else ''), (row[6] if len(row) > 6 else '')
            for x, y, cy in ((a, b, cb), (b, a, ca)):
                if (TALMUD.match(x) or YER.match(x) or MT.match(x)) and cy in KEEP and ' on ' not in y and (row[2] if len(row) > 2 else '') != 'commentary':
                    w5.writerow([x, y, row[2] if len(row) > 2 else '', cy]); n5 += 1; t5[cy] += 1
            if BH.match(a) or BH.match(b):
                w4.writerow(row); n4 += 1
            if (MISH.match(a) and (TALMUD.match(b) or MCOMM.match(b))) or (MISH.match(b) and (TALMUD.match(a) or MCOMM.match(a))):
                w3.writerow(row); n3 += 1; t3[(row[2], (b if MISH.match(a) else a).split(' on ')[0].split(' ')[0])] += 1
            if (CODE.match(a) and TALMUD.match(b)) or (CODE.match(b) and TALMUD.match(a)):
                w.writerow(row); n += 1; types[row[2] if len(row) > 2 else ''] += 1
            elif (YER.match(a) and TALMUD.match(b) and not YER.match(b)) or (YER.match(b) and TALMUD.match(a) and not YER.match(a)) or (YER.match(a) and b.startswith('Mishnah ')) or (YER.match(b) and a.startswith('Mishnah ')):
                w2.writerow(row); n2 += 1; t2[(row[2], 'mishnah' if 'Mishnah ' in a + b else 'bavli')] += 1
out6.close(); print('commentary place', n6); out5.close(); print('reader', n5, t5.most_common()); out.close(); out2.close(); out3.close(); out4.close(); print('beer hagolah', n4); print('mishnah', n3, t3.most_common(30)); print('kept', n, types.most_common(20)); print('bavli-yerushalmi', n2, t2.most_common(20))
