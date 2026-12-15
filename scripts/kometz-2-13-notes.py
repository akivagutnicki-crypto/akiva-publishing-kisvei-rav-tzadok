#!/usr/bin/env python3
"""Kometz HaMinchah 2:13: full English source notes with parallels (notes 486-498 of the KDP v8 Kometz notes).

Each note: the source in English (translated from the Hebrew/Aramaic, not copied from a published translation),
how Rav Tzadok uses it here, and parallels in his other sefarim and in the Ishbitz-Radzin works, every one read
in the Kisvei library before it was cited. Library passages link to the Reader; other sources to Sefaria.
usage: kometz-2-13-notes.py   (rewrites sources/akiva/overlays/kdp-v8-notes/kh.json.gz in place)"""
import gzip, json
from pathlib import Path

P = Path(__file__).resolve().parent.parent / 'sources/akiva/overlays/kdp-v8-notes/kh.json.gz'
READER = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/#/read/'

def sef(ref):
    t, _, a = ref.rpartition(' ')
    return 'https://www.sefaria.org/' + t.replace(' ', '_') + '.' + a.replace(':', '.') + '?lang=bi'
def kis(ref):
    return READER + ref.replace(' ', '_')

# every link used: label -> (ref, url, library)
L = {}
def link(label, ref, lib='sefaria'):
    url = sef(ref) if lib == 'sefaria' else kis(ref)
    L[label] = (ref, url, lib)
    return label

def note(*paras):
    """paras: lists of strings / (label,) tuples; a tuple is a linked, bold label from L"""
    out, refs = [], []
    for p in paras:
        runs = []
        for x in p:
            if isinstance(x, tuple):
                ref, url, lib = L[x[0]]
                runs.append({'text': x[0], 'bold': True, 'href': url})
                if ref not in [r[0] for r in refs]: refs.append((ref, url, lib))
            elif isinstance(x, list):          # bold, unlinked heading
                runs.append({'text': x[0], 'bold': True, 'href': None})
            else:
                runs.append({'text': x, 'bold': False, 'href': None})
        out.append(runs)
    src = [{'ref': r, 'url': u, 'connectionsUrl': (u + '&with=all') if lib == 'sefaria' else u, 'library': lib} for r, u, lib in refs]
    return out, src

link('Avos 4:21', 'Pirkei Avot 4:21')
link('Dover Tzedek, Berachos 3:27', 'Dover Tzedek, Kuntres Dover Tzedek, Berakhot 3:27', 'kisvei')
link('Tzidkas HaTzaddik 206', 'Tzidkat HaTzadik 206', 'kisvei')
link('Tzidkas HaTzaddik 233', 'Tzidkat HaTzadik 233', 'kisvei')
link('Kometz HaMinchah 2:12', 'Kometz HaMinchah 2:12', 'kisvei')
link('Pri Tzaddik, Pesach 29', 'Peri Tzadik, Pesach 29', 'kisvei')
link('Vayikra 19:2', 'Leviticus 19:2')
link('Rashi', 'Rashi on Leviticus 19:2')
link('Ramban', 'Ramban on Leviticus 19:2')
link('Yisrael Kedoshim 10', 'Yisrael Kedoshim 10', 'kisvei')
link('Sotah 22b', 'Sotah 22b')
link('Michah 6:8', 'Micah 6:8')
link('Sukkah 49b', 'Sukkah 49b')
link('Shabbos 33b', 'Shabbat 33b')
link('Berachos 46b–47a', 'Berakhot 46b')
link('Kiddushin 32b', 'Kiddushin 32b')
link('Resisei Layla 44:2', 'Resisei Layla 44:2', 'kisvei')
link('Sotah 22a', 'Sotah 22a')
link('Rashi on Sotah 22a', 'Rashi on Sotah 22a')
link('Avos 1:2', 'Pirkei Avot 1:2')
link('Bereishis 6:16', 'Genesis 6:16')
link('Bereishis Rabbah 31:11', 'Bereshit Rabbah 31:11')
link('Rashi on Bereishis 6:16', 'Rashi on Genesis 6:16')
link('Michah 7:8', 'Micah 7:8')
link('Eruvin 13b', 'Eruvin 13b')
link('Dover Tzedek, Eruvin 3:27–28', 'Dover Tzedek, Kuntres Dover Tzedek, Eruvin 3:27', 'kisvei')
link('Likkutei Maamarim, Festivals 13', 'Likkutei Maamarim, Compositions on the Festivals 13', 'kisvei')
link('Mei HaShiloach, Eruvin 1', 'Mei HaShiloach, Mei HaShiloach Anthology, Shas, Eruvin 1', 'kisvei')
link('Tehillim 145:17', 'Psalms 145:17')
link('Tzidkas HaTzaddik 101', 'Tzidkat HaTzadik 101', 'kisvei')
link('Shabbos 120a', 'Shabbat 120a')

N = {}
N[486] = note(
    [('Avos 4:21',), '. Rabbi Elazar HaKappar says: “Envy, lust and honor drive a person out of the world.” These are the three roots of the bad traits that Rav Tzadok returns to again and again. Here his question is not whether a person has fenced himself off from them, but why he did it.'],
    [['Rav Tzadok elsewhere: '], 'In ', ('Dover Tzedek, Berachos 3:27',), ' he explains David’s words “Am I not a chasid?” (Berachos 4a): a chasid is one who has separated himself from envy, lust and honor, which drive a person from the world; set against them are the three things the world stands on, and Torah is the repair of lust. In ',
     ('Tzidkas HaTzaddik 206',), ' all of a person’s imaginings are rooted in these three, and in ', ('Tzidkas HaTzaddik 233',), ' he writes that almost no one is entirely clean of them. In ',
     ('Pri Tzaddik, Pesach 29',), ' they are the three husks that drive a person from the world, the opposite of life. The section just before this one, ', ('Kometz HaMinchah 2:12',),
     ', reads the birds, beasts and cattle of Noach’s ark as these three, and the ark’s length, breadth and height as the fences against them; this section continues that picture.'])
N[487] = note(
    [('Vayikra 19:2',), ' with ', ('Rashi',), ' and ', ('Ramban',), '. Rashi: “Be holy: be separated from forbidden relations and from sin, for wherever you find a fence against immorality, you find holiness.” The Ramban disagrees: the separation meant is what the Talmud calls perishus, separating even from what is permitted, for otherwise “a lustful person will find room to be a degenerate with the Torah’s permission.” So after listing the prohibitions, the Torah adds a general command: keep apart from excess in what is allowed.'],
    ['Rav Tzadok joins both readings: “separated” (perushim) is the Ramban, “fenced” (gedurim) is Rashi’s fence. His point comes next: the verse itself gives the reason, “for I am holy,” and only separation for that reason is holiness.'],
    [['Parallel: '], ('Yisrael Kedoshim 10',), ' makes the same point at length: “the essence of holiness is when it is for Hashem and for the sake of Heaven,” which excludes the seven kinds of hypocritical perushim in ', ('Sotah 22b',),
     ', who also withdraw from lust and look holy from the outside, but act not for Hashem.'])
N[488] = note(
    [['Sifra, Shemini 12:3'], ' (quoted by the ', ('Ramban',), ' on this verse): “As I am holy, so you shall be holy; as I am separate, so you shall be separate.” The reason in the verse, “for I, Hashem, am holy,” is part of the command: the separation is holiness because it imitates Him and is done for Him.'],
    [['The next verse he brings: '], ('Michah 6:8',), ', “He has told you, man, what is good and what Hashem asks of you: only to do justice, to love kindness, and to walk humbly with your God.” The Gemara in ', ('Sukkah 49b',),
     ' explains “walk humbly” as escorting the dead and bringing a bride to the chuppah, and reasons: if things usually done in public call for modesty, how much more things done in private. Rav Tzadok reads hatznea as the fence itself, and puts the weight on the last words, “with your God”: the fence counts only when it is for Him.'])
N[489] = note(
    [('Shabbos 33b',), '. Rabbi Yehudah, Rabbi Yossi and Rabbi Shimon bar Yochai were sitting together. Rabbi Yehudah opened and said: “How fine are the works of this nation [Rome]: they set up marketplaces, they set up bridges, they set up bathhouses.” Rabbi Yossi was silent. Rabbi Shimon bar Yochai answered: “Everything they set up, they set up only for their own needs: marketplaces, to seat harlots in them; bathhouses, to pamper themselves; bridges, to collect tolls.” His words reached the government, and he had to hide with his son in a cave for twelve years.'],
    ['Rav Tzadok reads the three institutions as the three fences: the marketplace, where everything is to be had, is kindness, the opposite of envy; the bridge over the water stands against lust (water is the element of lust, as in ', ('Kometz HaMinchah 2:12',), '); the bathhouse, where no honor is shown, stands against honor.'])
N[490] = note(
    [('Berachos 46b–47a',), ': “One does not defer to another [to let him go first] on roads, on bridges, or with soiled hands.” The bathhouse itself is in ', ('Kiddushin 32b',),
     ': “Might one rise before a Torah scholar in a lavatory or a bathhouse? The verse says ‘You shall rise and show honor’: I spoke only of rising where it is an honor.”'],
    ['The citation printed in the text, “Berachos 47a,” is to the passage on roads and bridges; the rule that no honor is shown in a bathhouse is in Kiddushin 32b. Either way Rav Tzadok’s point stands: the bathhouse is a place outside the realm of honor, and so it counters the pursuit of honor.'])
N[491] = note(
    [('Shabbos 33b',), '. Rabbi Shimon bar Yochai: “Everything they set up, they set up only for their own needs.” Rav Tzadok draws the lesson: the same marketplaces, bridges and bathhouses could have been kindness and fences against envy, lust and honor; built for oneself, they are nothing.'],
    [['Parallel: '], ('Resisei Layla 44:2',), ' says this of Balaam: “although he knew his Master and outwardly conducted himself in the way of Torah, guarding against envy, lust and honor, inwardly he was immersed in those very traits.” ',
     ('Yisrael Kedoshim 10',), ' adds that the charity and kindness of the nations is counted against them because they do it to boast (Bava Basra 10b).'])
N[492] = note(
    [('Sotah 22a',), '. The Rabbis taught: “A maiden given to prayer, a widow who goes about, and a child whose months were not completed: these destroy the world.” The Gemara objects: Rabbi Yochanan said he learned fear of sin from a maiden who prayed that no one should stumble through her, and the reward of steps from a widow who walked past her own synagogue to pray in his study hall. It answers: the baraita means a woman like Yochani bas Retivi, a sorceress who made herself look pious. And “a child whose months were not completed” is a Torah scholar who rebels against his teachers.'],
    [('Rashi on Sotah 22a',), ' explains that such women “are nothing but adulteresses and witches who show themselves as righteous so that no one will look into them.” Rav Tzadok’s reading follows from this: each one has the outward form of real service, prayer, kindness and Torah, but not for the sake of Hashem.'])
N[493] = note(
    [('Avos 1:2',), '. Shimon HaTzaddik: “On three things the world stands: on Torah, on the service [of Hashem] and on acts of kindness.” The three figures of ', ('Sotah 22a',), ' are these very three: the praying maiden is service, the widow who goes about is kindness, the scholar is Torah. Done truly for Hashem they hold up the world; done for oneself, the same three destroy it.'],
    [['Rav Tzadok elsewhere: '], 'In ', ('Dover Tzedek, Berachos 3:27',), ' the three things the world stands on are set against envy, lust and honor, the three things that drive a person from the world. Here he adds: a fence against those three that is not for Hashem is as if there were no fence at all.'])
N[494] = note(
    [('Bereishis 6:16',), ': “Make a tzohar for the ark.” ', ('Bereishis Rabbah 31:11',), ': Rabbi Abba bar Kahana says it was a window; Rabbi Levi says it was a precious stone. Rabbi Pinchas in Rabbi Levi’s name: all twelve months Noach was in the ark he needed neither sun nor moon; he hung up a gem, and when it was dim he knew it was day, and when it shone he knew it was night. ',
     ('Rashi on Bereishis 6:16',), ' brings both: “some say a window, some say a precious stone that gave them light.”'],
    ['For Rav Tzadok the ark is the fence (', ('Kometz HaMinchah 2:12',), '), and the tzohar is the light inside the fence. If it was a stone, the light shines from the fence itself, the level of the tzaddik; if it was a window, the light comes from beyond the fence, the level of the chasid.'])
N[495] = note(
    [('Michah 7:8',), ': “Do not rejoice over me, my enemy: though I fell, I rose; though I sit in darkness, Hashem is a light to me.” Rav Tzadok joins it to the tzohar: even while a person is sitting in the darkness of the world of deeds, busy with the details of action, he must not forget the inner service of the heart, which is the light Hashem gives him there.'])
N[496] = note(
    [('Eruvin 13b',), '. The Rabbis taught: “For two and a half years Beis Shammai and Beis Hillel disputed. One said: it would be easier for a person not to have been created than to have been created; the other said: easier to have been created than not. They counted and concluded: easier not to have been created. Now that he has been created, let him search through (yefashpesh) his deeds; and some say, let him examine (yemashmesh) his deeds.”'],
    ['Rav Tzadok reads the two sides as the two rungs: “created” is the tzaddik, set apart from his Creator, and every separation is a boundary; “not created” is where all is one and returns to its source, with no separation. The conclusion, “easier not to have been created,” tells where the light must come from even for the tzaddik; and the closing words, search and examine, are the boundary in deeds that a created being still needs.'],
    [['Rav Tzadok elsewhere: '], ('Dover Tzedek, Eruvin 3:27–28',), ': from the side of creation there are limits, “this you shall do and this you shall not do”; from the side of “before he was created” there is no boundary and no scrutiny of deeds. There “search” is the level of the baal teshuvah, who looks back at the past, and “examine” is the complete tzaddik, who examines the present; the two are Yosef and David. In ',
     ('Likkutei Maamarim, Festivals 13',), ' the two words are the negative and the positive commandments, and the two days of Rosh Hashanah.'],
    [['From the Izhbitz-Radzin works: '], ('Mei HaShiloach, Eruvin 1',), ' (from Sod Yesharim, Rosh Hashanah 28) asks why the Sages said “easier” (noach) and not “better” (tov): in truth it is better for a person to have been created, since it is Hashem’s will; only the soul, pure where it was, is afraid to enter this world, the place of doubt and concealment.'])
N[497] = note(
    [('Tehillim 145:17',), ': “Hashem is righteous (tzaddik) in all His ways, and kind (chasid) in all His deeds.” Both rungs of the dispute are His, and so both are true.'],
    [('Tzidkas HaTzaddik 101',), ' explains the verse: “His ways” are the words of Torah, for Hashem conducts Himself according to the Torah; but when it comes to deeds He is chasid, going beyond the letter of the law (', ('Shabbos 120a',), ' with Rashi).'])
N[498] = note(
    [('Tzidkas HaTzaddik 101',), '. Rav Tzadok develops this there. In deed no one can avoid straying a little from strict justice, as it says, “there is no righteous man on earth who does good and does not sin” (Koheles 7:20); the tzaddik is the one careful not to stray. But in thought and the desire of the heart a person can be wholly pure; and when one rises to the level of thought, even what strayed is seen as part of the order, as in “at first it arose in Thought to create the world with the attribute of justice.” Here he calls the two rungs, the bounded and the all-is-one, the Holy One, blessed be He, and His Shechinah.'])

d = json.loads(gzip.decompress(P.read_bytes()))
done = 0
for n in d['notes']:
    if n['n'] in N:
        n['paragraphs'], n['sources'] = N[n['n']]; done += 1
assert done == len(N) == 13, done
P.write_bytes(gzip.compress(json.dumps(d, ensure_ascii=False, separators=(',', ':')).encode(), mtime=0))
print('Kometz HaMinchah 2:13: rewrote notes', sorted(N), 'with', sum(len(v[1]) for v in N.values()), 'linked sources')
