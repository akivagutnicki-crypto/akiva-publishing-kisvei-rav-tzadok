# hand-written replacements for notes checked against Otzaria, Sefaria and the print
import re,glob
R={
 880:  "[('Berachos 58a; Eruvin 18b.', 'When Bavel was cursed her neighbors were cursed; when Shomron was cursed her neighbors were blessed.')],   # was Megillah 6a",
 1861: "[('Eruvin 18b; Berachos 58a.', 'When Shomron was cursed her neighbors were blessed.')],",
 1661: "[('Berachos 60a; Gittin 55b.', '“Happy is the man who always fears” is said of words of Torah; Gittin reads the verse of Kamtza and bar Kamtza.')],",
 1865: "[('Yoma 38b–39a.', 'One who sells naphtha and balsam: measure the naphtha yourself; wait, and I will measure the balsam with you.')],   # was Yoma 39a; Eruvin 17b",
 1581: "[('Bereishis Rabbah 53:15; 86:6.', 'Throw a stick into the air and it falls back to its root.')],",
 31:   "[('Bava Metzia 118a; Eruvin 65a.', 'We are day laborers; a guard of ownerless property is told, “Take what you guarded as your wage.”')],",
 1062: "[('Eruvin 14b; 48a.', 'A person’s body is three cubits, and a cubit to stretch out: four cubits.')],",
 1426: "[('Horayos 10b.', 'If the righteous enjoy both worlds, is that bad for them?')],   # was Sanhedrin 101a",
 2029: "[('Chullin 91a.', 'Rabbi Yehudah: the sinew of the right thigh, as one who embraces his fellow.')],",
 1227: "[('Yevamos 102b.', '“He will strengthen your bones”: the vigor of the limbs.')],",
 1248: "[('Berachos 5a–b.', 'One who engages in Torah and kindness: “through kindness and truth iniquity is atoned.”')],",
 1271: "[('Berachos 62a.', 'Only one who is modest in the privy is called modest.')],",
 1324: "[('Zohar I 112a.', 'The time of prayer is the time of battle.')],",
 1334: "[('Bava Basra 16a.', 'He is the Satan, he is the evil inclination, he is the Angel of Death.')],",
 1343: "[('Tosafos, Berachos 39b.', 'Salt and fire.')],",
 1366: "[('Shabbos 118a–b.', 'The inheritance of Yaakov, without bounds.')],",
 1371: "[('Eruvin 18b.', 'Since the Temple was destroyed, it is enough for the world to use two letters.')],",
 1402: "[('Yoma 72b.', '“He has no heart”: Torah without the fear of Heaven.')],",
 1404: "[('Bava Basra 25a.', 'The Shechinah is in the west.')],",
 1406: "[('Shabbos 92a.', 'The Levites stood ten cubits tall.')],",
 1437: "[('Berachos 7b.', 'Avraham was the first to call the Holy One “Master.”')],",
 1449: "[('Shabbos 63a; 88b.', 'Those who go to the right of the Torah, and those who go to the left.')],   # was Sanhedrin 88b",
 1455: "[('Zohar I 80a.', '“Journeying toward the south”: to his own level.')],",
 1459: "[('Berachos 61a.', 'The evil inclination sits at the two openings of the heart.')],",
 1472: "[('Sotah 3a.', 'No one sins unless a spirit of folly enters him.')],",
 1474: "[('Bava Kamma 79b.', 'He treats the Eye above as though it does not see.')],   # was Sotah 9a",
 1478: "[('Bereishis Rabbah 41:7.', '“Lot lifted his eyes”: he was full of lewdness.')],",
 1482: "[('Zohar I 163b.', 'Gid hanasheh: a word of forgetting.')],",
 1529: "[('Berachos 24a.', 'A man’s wife is like his own body.')],",
 1538: "[('Yoma 80a.', 'The gullet holds the volume of an egg.')],",
 1550: "[('Chullin 88a; Gittin 22b.', 'With a deaf-mute, a fool or a minor, the intent of an adult standing over him counts.')],",
 1629: "[('Shabbos 89b.', 'Yitzchak will show them the Holy One before their eyes.')],",
 1637: "[('Yoma 38b.', 'One who comes to defile himself, the way is opened for him.')],   # text cites 39b",
 1638: "[('Yevamos 63a.', 'A man without a wife is not complete.')],",
 1695: "[('Sanhedrin 106a.', 'The camel went to ask for horns, and its ears were cut off.')],   # text cites 106b",
 1684: "[('Shabbos 63a.', 'For those who go to the right of it, length of days; for those who go to the left, wealth and honor.')],   # was Shabbos 88b",
 1760: "[('Bava Metzia 33b; Avodah Zarah 8b.', '“The house of Yaakov”: the unlearned; “let my lord pass before his servant.”')],",
 1762: "[('Bava Basra 16b.', 'Esav on the day he sold the birthright.')],   # was Bava Metzia 16b",
 540:  "[('Zohar I, Midrash HaNe’elam.', 'Lavan: the evil inclination after the resurrection, kept for procreation but no longer repulsive.')],",
 1776: "[('Bereishis Rabbah 64:3.', 'They decreed against living in the land of Gerar, an evil dwelling.')],",
 570:  "[('Taz, Orach Chaim 127, end; Ramban on Shemos 22:15.', 'Enticement (pituy) is always through untruth.')],",
 1871: "[('Bereishis Rabbah 70:11.', 'There they were fenced off from immorality.')],",
 1950: "[('Berachos 10a.', 'The soul resembles the Holy One in five ways.')],",
 2165: "[('Bereishis Rabbah 74:4.', 'Rachel’s death through Yaakov’s word.')],",
 733:  "[('Shach, Choshen Mishpat 43:45.', '“Until this day” means until the time of writing, as in the gid hanasheh.')],",
 734:  "[('Abarbanel, Introduction to Yehoshua.', 'On “until this day” as the time the Torah was written.')],",
 1975: "[('Tikkunei Zohar, Tikkun 18 (25b).', 'The reason of the gid hanasheh.')],",
 1980: "[('Avodah Zarah 36a.', 'A prohibition that has spread through all Israel.')],   # was Chullin 33b",
 1981: "[('Tur, Yoreh De’ah 109.', 'Rav Tzadok refers to the Tur there.')],",
 748:  "[('Zohar I 170b.', 'There it does not seem so.')],",
 2037: "[('Berachos 5a.', 'A bird is nothing but Torah.')],",
 773:  "[('Zohar II 168b (Terumah).', 'Netzach and the right thigh.')],",
 775:  "[('Tikkunei Zohar, Tikkun 13.', 'Yaakov limping on his thigh.')],",
 2059: "[('Shemos Rabbah 32.', 'The angels are nourished from the radiance of the Shechinah.')],",
}
done=set()
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/kh/k*.py')):
    L=open(f).read().split('\n')
    for i,l in enumerate(L):
        m=re.match(r'\s*(\d+):\s',l)
        if m and int(m.group(1)) in R:
            k=int(m.group(1)); assert k not in done,k
            L[i]=' %d: %s'%(k,R[k]); done.add(k)
    open(f,'w').write('\n'.join(L))
print('missing',set(R)-done)
