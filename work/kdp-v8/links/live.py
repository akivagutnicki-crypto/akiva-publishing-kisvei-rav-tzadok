# Verdicts for refs that could not be checked against the offline packs, from Sefaria's own API (bulktext / shape), 13 Dec 2026.
import re
TZ = [9,7,10,7,7,10,8,9,8,9,9,11,11,12,9,5,11,11,10,8,10,11,10,10,7,9,7,8,8,11,7,4,22,23,22,16,20,19,21,23,18,21,22,18,21,21,19,15,21,22,21,21,21,24,20,24,20,22,18,18,22,26,17,26,35,24,23,21,29,19,18,27,23,30,15,18,23,24,26,24,18,24,25,25,26,20,17,24,27,23,24,25,22,25,23,25,28,23,23,22,25,18,22,18,20,18,17,17,19,21,23,20,20,18,16,18,17,19,17,22,23,15,18,22,18,7,7,8,7,7,7,7,7,6,7,7,6,9,7,7,5,7,9,7,6,9,8,7,6,9,8,7,5,6,8,7,7,8,7,6,8,5,8,6,5,6,6,6,6,6,6,6,5,7,6,6,7,6,8,5,6,6,7,7,5,7,4,4,6,5,6,8,5,6,6,5,6,9,8,7,8,6,5,5,8,3,5,6,6,7,5,5,6,9,5,6,5,9,6,7,8,6,16,3,4,4,6,7,3,4,7,8,7,7,7,6,4,8,8,8,5,4,7,7,6,8,7,6,5,7,8,6,7,4,7,8,5,7,5,8,7,5,6,8,7,6,7,8,5,8,3,3,3,6,3,4,8,7,7,9,7,7,5,7,5,7,6,7,5,6,8,7,7,6,3]
RL = [1,1,1,1,1,2,1,3,1,2,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,2,1,1,1,1,1,2,2,1,1,1,2,1,1,1,2,4,1,3,4,5,2,2,3,9,5,12,8,28,4,7]
POKED = [3,8,3,21,12,9]
BY = {'Bereshit':77,'Noach':55,'Lech Lecha':57,'Vayera':63,'Chayei Sara':40,'Toldot':52,'Vayetzei':76,'Vayishlach':48,'Vayeshev':48,'Miketz':40,'Vayigash':35,'Vayechi':86}
DC = [[19,19,7,5,13,4,3,4,2,7,5,5,6,2,6,5,9,35],[26,16,2,11,15,6,15,15,43,11,3,2,9,26,6,11],[27,30,19,12,7,20,12,4,14,15,10,7,27,32,20,9,21,12],[22,12,4,37,21,6,8,7,13,9,17,9,31,17,14,10,16,4,12,17,25,32],[26,16,15,22,17,31,8,15,21,6,5,3,7,9,16,20,10,12,18,15,23,5,18],[43,15,10,6,8,86,17,14,23,28,48]]
NO = {'Netiv Hatorah':18,"Netiv Ha'Avodah":19,'Netiv Gmilut Chasadim':5,'Netiv Hatzdaka':6,'Netiv Hadin':2,'Netiv Haemet':3,'Netiv Haemuna':2,'Netiv Hashalom':3,'Netiv Ahavat Reia':3,'Netiv Haanava':8,'Netiv Yirat Hashem':6,'Netiv Halashon':11,'Netiv Ahavat Hashem':2,'Netiv Hashtika':1,'Netiv Haprishut':3,'Netiv Hatzniut':4,'Netiv Koach Hayeitzer':4,'Netiv Hatzedek':3,'Netiv Hatshuva':8,'Netiv Hayisurin':3,'Netiv Hazrizut':2,'Netiv Hatochacha':3,'Netiv Habusha':2,'Netiv Hatmimut':2,'Netiv Lev Tov':1,'Netiv Ayin Tov':1,'Netiv Haleitzanut':2,'Netiv Haosher':2,'Netiv Habitachon':1,'Netiv Hakaas':2,'Netiv Hanedivut':1,'Netiv Sheim Tov':1,'Netiv Derech Eretz':1}
GUIDE = {'1':76,'2':48,'3':54}
API_OK = set('''Derush al HaTorah 5|Heikhalot Rabbati 31:5|Akeidat Yitzchak 11|Beit Elohim, Shaar HaTeshuvah 5|Be'er HaGolah, Well 7 6|Likutei Moharan 54|Pri Etz Chaim, Gate of Passover 1|Pri Etz Chaim, Gate of Lulav 8|Sifra, Bechukotai, Chapter 4|Sifra, Bechukotai, Section 1:3|Bartenura on Mishnah Beitzah 2:1|Bartenura on Mishnah Kelim 17:13|Bartenura on Mishnah Kiddushin 1:10|Bartenura on Mishnah Sheviit 4:10|Bartenura on Mishnah Yevamot 4:6|Kedushat Levi, Exodus, Bo 31|Kedushat Levi, Exodus, Tetzaveh 8|Likkutei Torah, Tzav 6|Maggid Mishneh on Mishneh Torah, Sabbath 8:4|Mekhilta DeRabbi Shimon Ben Yochai 17:16|Mishnah Taanit 4:2|Mishnah Taanit 2:4|Rabbeinu Yonah on Pirkei Avot 2:8|Rosh on Berakhot 1:1|Rosh on Kiddushin 1:41|Seder Olam Rabbah 30|Sefer Chasidim 231|Sefer HaChinukh 345|Sefer HaChinukh 306|Siftei Kohen on Shulchan Arukh, Choshen Mishpat 43:45|Tractate Semachot 3:4|Toldot Yaakov Yosef, Ki Teitzei 3|Tur, Orach Chayim 5|Tur, Orach Chayim 242|Tur, Yoreh De'ah 29|Turei Zahav on Shulchan Arukh, Orach Chayim 127|Yismach Moshe, Vayechi 27|Zohar Chadash, Balak 124|Zohar Chadash, Yitro 3|Mishnah Berurah 239:9|Mishnah Berurah 422:12|Mishnah Berurah 167:1|Mishnah Berurah 695:4|Mishnah Berurah 675:10|Mishnah Berurah 693:7'''.split('|'))
ZOK = set('''Beha'alotcha 13:71|Beha'alotcha 15:87|Bereshit 22:255|Bereshit 24:264|Bereshit 17:187|Beshalach 4:52|Beshalach 5:63|Beshalach 1:12|Bo 14:202|Bo 15:214|Bo 1:1|Bo 2:8|Eikev 1:12|Eikev 2:20|Introduction 28:232|Introduction 30:241|Introduction 13:120|Introduction 13:123|Ki Teitzei 25:121|Lech Lecha 33:378|Lech Lecha 35:390|Lech Lecha 34:383|Pinchas 126:877|Pinchas 53:332|Terumah 47:517|Tetzaveh 10:83|Tetzaveh 11:92|Tetzaveh 14:118|Tetzaveh 14:127|Toldot 4:25|Toldot 7:60|Toldot 6:56|Vaera 1:16|Vaera 2:26|Vaetchanan 7:35|Vaetchanan 8:45|Vayikra 24:160|Vayikra 24:170|Vayishlach 21:218|Vayishlach 22:229|Yitro 33:537|Yitro 33:549'''.split('|'))
def _amud(d):
    m = re.fullmatch(r'(\d+)([ab])', d); return (int(m[1]) - 1) * 2 + (m[2] == 'b')
def ends(ref):
    m = re.match(r'^(.*) ([\d:ab]+)(?:-([\d:ab]+))?$', ref)
    if not m: return ref, [], None
    t, a, b = m[1], m[2].split(':'), m[3]
    if b:
        bb = b.split(':'); b = a[:len(a) - len(bb)] + bb
    return t, a, b
def ok1(t, a):
    if t == 'Tikkunei Zohar':
        i = _amud(a[0]); return i < len(TZ) and (len(a) < 2 or int(a[1]) <= TZ[i])
    if t == 'Resisei Layla': return int(a[0]) <= len(RL) and (len(a) < 2 or int(a[1]) <= RL[int(a[0]) - 1])
    if t == 'Poked Akarim': return int(a[0]) <= len(POKED) and (len(a) < 2 or int(a[1]) <= POKED[int(a[0]) - 1])
    if t.startswith('Beit Yaakov on Torah, '): n = BY.get(t[22:]); return bool(n) and int(a[0]) <= n
    if t == 'Derekh Chayyim': return int(a[0]) <= 6 and int(a[1]) <= len(DC[int(a[0]) - 1])
    if t.startswith('Netivot Olam, '): n = NO.get(t[14:]); return bool(n) and int(a[0]) <= n
    if t.startswith('Guide for the Perplexed, Part '): return int(a[0]) <= GUIDE[t[-1]]
    if t.startswith('Zohar, ') and len(a) == 2: return (t[7:] + ' ' + ':'.join(a)) in ZOK
    return (t + ' ' + ':'.join(a)) in API_OK
def verdict(ref):
    t, a, b = ends(ref)
    if not a: return False
    try:
        return ok1(t, a) and (b is None or ok1(t, b))
    except Exception:
        return False
