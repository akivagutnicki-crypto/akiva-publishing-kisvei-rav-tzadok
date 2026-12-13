# Find source citations in the Resisei Layla footnotes and map each to its Sefaria ref.
# Title forms were checked against Sefaria's own linker (api/find-refs) and index (api/v2/index).
import re, sys, json
sys.path.insert(0, '/home/claude/rl')

TANAKH = {'Genesis':50,'Exodus':40,'Leviticus':27,'Numbers':36,'Deuteronomy':34,'Joshua':24,'Judges':21,'I Samuel':31,'II Samuel':24,
 'I Kings':22,'II Kings':25,'Isaiah':66,'Jeremiah':52,'Ezekiel':48,'Hosea':14,'Joel':4,'Amos':9,'Obadiah':1,'Jonah':4,'Micah':7,'Nahum':3,
 'Habakkuk':3,'Zephaniah':3,'Haggai':2,'Zechariah':14,'Malachi':3,'Psalms':150,'Proverbs':31,'Job':42,'Song of Songs':8,'Ruth':4,
 'Lamentations':5,'Ecclesiastes':12,'Esther':10,'Daniel':12,'Ezra':10,'Nehemiah':13,'I Chronicles':29,'II Chronicles':36}
TANAKH_ALIAS = {'Deut.':'Deuteronomy','Psalm':'Psalms'}
BAVLI = {'Berakhot':64,'Shabbat':157,'Eruvin':105,'Pesachim':121,'Yoma':88,'Sukkah':56,'Beitzah':40,'Rosh Hashanah':35,'Taanit':31,
 'Megillah':32,'Moed Katan':29,'Chagigah':27,'Yevamot':122,'Ketubot':112,'Nedarim':91,'Nazir':66,'Sotah':49,'Gittin':90,'Kiddushin':82,
 'Bava Kamma':119,'Bava Metzia':119,'Bava Batra':176,'Sanhedrin':113,'Makkot':24,'Shevuot':49,'Avodah Zarah':76,'Horayot':14,
 'Zevachim':120,'Menachot':110,'Chullin':142,'Bekhorot':61,'Arakhin':34,'Temurah':34,'Keritot':28,'Meilah':22,'Tamid':33,'Niddah':73}
LAST_A = {'Berakhot','Eruvin','Yoma','Rosh Hashanah','Taanit','Megillah','Moed Katan','Chagigah','Bava Metzia','Horayot','Menachot','Chullin','Bekhorot','Arakhin','Temurah','Meilah','Niddah'}
BAVLI_ALIAS = {'Berachos':'Berakhot','Berakhos':'Berakhot','Shabbos':'Shabbat','Rosh HaShanah':'Rosh Hashanah','Taanis':'Taanit',
 "Ta'anis":'Taanit','Ta’anis':'Taanit','Yevamos':'Yevamot','Kesubos':'Ketubot','Kesuvos':'Ketubot','Bava Basra':'Bava Batra',
 'Makkos':'Makkot','Shevuos':'Shevuot','Horayos':'Horayot','Menachos':'Menachot','Bechoros':'Bekhorot','Bechorot':'Bekhorot',
 'Arachin':'Arakhin','Kerisos':'Keritot','Beitza':'Beitzah','Chulin':'Chullin'}
YERU = {'Berakhot':'Berakhot','Berachos':'Berakhot','Peah':'Peah','Pe’ah':'Peah',"Pe'ah":'Peah','Terumot':'Terumot','Terumos':'Terumot',
 'Orlah':'Orlah','Kilayim':'Kilayim','Shabbat':'Shabbat','Shabbos':'Shabbat','Rosh Hashanah':'Rosh Hashanah','Taanit':'Taanit',
 'Taanis':'Taanit','Shekalim':'Shekalim','Makkot':'Makkot','Makkos':'Makkot','Shevuot':'Shevuot','Shevuos':'Shevuot',
 'Yevamot':'Yevamot','Yevamos':'Yevamot','Sanhedrin':'Sanhedrin','Megillah':'Megillah','Nedarim':'Nedarim','Sotah':'Sotah',
 'Kiddushin':'Kiddushin','Chagigah':'Chagigah','Yoma':'Yoma','Sukkah':'Sukkah','Pesachim':'Pesachim','Ketubot':'Ketubot'}
MISHNAH_ONLY = {'Avos':'Pirkei Avot','Avot':'Pirkei Avot','Pirkei Avot':'Pirkei Avot','Eduyos':'Mishnah Eduyot','Eduyot':'Mishnah Eduyot',
 'Yadayim':'Mishnah Yadayim','Kelim':'Mishnah Kelim','Tamid':'Mishnah Tamid'}
RABBAH = {'Bereshit Rabbah':'Bereshit Rabbah','Bereishis Rabbah':'Bereshit Rabbah','Bereishit Rabbah':'Bereshit Rabbah','Genesis Rabbah':'Bereshit Rabbah',
 'Shemot Rabbah':'Shemot Rabbah','Shemos Rabbah':'Shemot Rabbah','Vayikra Rabbah':'Vayikra Rabbah','Bamidbar Rabbah':'Bamidbar Rabbah',
 'Devarim Rabbah':'Devarim Rabbah','Shir HaShirim Rabbah':'Shir HaShirim Rabbah','Esther Rabbah':'Esther Rabbah','Eikhah Rabbah':'Eikhah Rabbah',
 'Eichah Rabbah':'Eikhah Rabbah','Kohelet Rabbah':'Kohelet Rabbah','Koheles Rabbah':'Kohelet Rabbah','Ruth Rabbah':'Ruth Rabbah'}
NUMWORKS = {  # title variant -> Sefaria title; numeric address (n or n:m)
 'Midrash Tehillim':'Midrash Tehillim','Pirkei DeRabbi Eliezer':'Pirkei DeRabbi Eliezer','Tanna DeBei Eliyahu Rabbah':'Tanna DeBei Eliyahu Rabbah',
 'Tanna DeBei Eliyahu Zuta':'Tanna DeBei Eliyahu Zuta',"Tanna d'Vei Eliyahu Zuta":'Tanna DeBei Eliyahu Zuta','Sifrei Devarim':'Sifrei Devarim',
 'Sifrei Bamidbar':'Sifrei Bamidbar','Pesikta Rabbati':'Pesikta Rabbati','Pesikta DeRav Kahana':'Pesikta DeRav Kahana','Midrash Mishlei':'Midrash Mishlei',
 'Avot DeRabbi Natan':'Avot DeRabbi Natan',"Avot d'Rabbi Natan":'Avot DeRabbi Natan','Avos DeRabbi Nassan':'Avot DeRabbi Natan',
 'Sefer Yetzirah':'Sefer Yetzirah','Heikhalot Rabbati':'Heikhalot Rabbati','Yalkut Shimoni on Nach':'Yalkut Shimoni on Nach',
 'Yalkut Shimoni on Torah':'Yalkut Shimoni on Torah','Mishnah Berurah':'Mishnah Berurah','Sefer HaChinuch':'Sefer HaChinukh','Sefer HaChinukh':'Sefer HaChinukh',
 'Mesillas Yesharim':'Mesillat Yesharim','Mesillat Yesharim':'Mesillat Yesharim','Akeidas Yitzchak':'Akeidat Yitzchak','Akeidat Yitzchak':'Akeidat Yitzchak',
 'Likutei Moharan':'Likutei Moharan','Derech Chaim':'Derekh Chayyim','Gevuros Hashem':'Gevurot Hashem','Gevurot Hashem':'Gevurot Hashem',
 'Netzach Yisrael':'Netzach Yisrael','Tiferes Yisrael':'Tiferet Yisrael','Orchos Tzaddikim':'Orchot Tzadikim',
 # Rav Tzadok
 'Tzidkas HaTzaddik':'Tzidkat HaTzadik','Tzidkas HaTzadik':'Tzidkat HaTzadik','Tzidkat HaTzadik':'Tzidkat HaTzadik',
 'Takanas HaShavin':'Takanat HaShavin','Takanat HaShavin':'Takanat HaShavin','Machshavos Charutz':'Machshavot Charutz','Machshavot Charutz':'Machshavot Charutz',
 'Divrei Soferim':'Divrei Soferim','Yisrael Kedoshim':'Yisrael Kedoshim','Poked Akarim':'Poked Akarim','Divrei Chalomos':'Divrei Chalomot',
 'Divrei Chalomot':'Divrei Chalomot','Sichas Malachei HaShares':'Sichat Malakhei HaSharet','Sichas Malachei HaShareis':'Sichat Malakhei HaSharet',
 'Sichas Sheidim':'Sichat Shedim','Kometz HaMinchah':'Kometz HaMinchah','Resisei Layla':'Resisei Layla','Dover Tzedek, Miscellany':'Dover Tzedek, Miscellany',
 'Tikkunei Zohar':'Tikkunei Zohar',
 'Dover Tzedek, Kuntres Ner HaMitzvos':'Dover Tzedek, Kuntres Ner HaMitzvot','Dover Tzedek, Kuntres Ner HaMitzvot':'Dover Tzedek, Kuntres Ner HaMitzvot',
 'Dover Tzedek, Kuntres Dover Tzedek, Eruvin':'Dover Tzedek, Kuntres Dover Tzedek, Eruvin','Dover Tzedek, Kuntres Dover Tzedek, Berakhot':'Dover Tzedek, Kuntres Dover Tzedek, Berakhot',
}
TANCHUMA_PARSHA = {'Ki Teitzei':'Ki Teitzei','Ki Seitzei':'Ki Teitzei','Ki Tisa':'Ki Tisa','Ki Sisa':'Ki Tisa','Miketz':'Miketz','Pinchas':'Pinchas',
 'Vayechi':'Vayechi','Vaera':'Vaera','Vayeshev':'Vayeshev','Vayetzei':'Vayetzei','Chukat':'Chukat','Beshalach':'Beshalach',"Ha'Azinu":"Ha'Azinu",
 'Terumah':'Terumah'}
MEKHILTA_TRACT = {'Amalek':'Amalek','Shirah':'Shirah','Pischa':'Pischa','Beshalach':'Beshalach','Vayassa':'Vayassa','Bachodesh':'Bachodesh'}
RAMBAM = {'Teshuvah':'Repentance','Repentance':'Repentance','Shabbos':'Sabbath','Shabbat':'Sabbath','Megillah':'Scroll of Esther and Hanukkah',
 'Gerushin':'Divorce','Divorce':'Divorce','Yesodei HaTorah':'Foundations of the Torah','De’os':'Human Dispositions',"De'os":'Human Dispositions',
 'Deos':'Human Dispositions','Talmud Torah':'Torah Study','Avodah Zarah':'Foreign Worship and Customs of the Nations','Berachos':'Blessings',
 'Sanctification of the New Month':'Sanctification of the New Month','Kiddush HaChodesh':'Sanctification of the New Month'}
PERI = {'Bereishis':'Bereshit','Noach':'Noach','Lech Lecha':'Lech Lecha','Vayeira':'Vayera','Vayera':'Vayera','Chayei Sarah':'Chayei Sara',
 'Toldos':'Toldot','Vayeitzei':'Vayetzei','Vayetzei':'Vayetzei','Vayishlach':'Vayishlach','Vayeishev':'Vayeshev','Vayeshev':'Vayeshev',
 'Miketz':'Miketz','Mikeitz':'Miketz','Vayigash':'Vayigash','Vayechi':'Vayechi','Shemos':'Shemot',"Va'eira":'Vaera','Vaera':'Vaera','Bo':'Bo',
 'Beshalach':'Beshalach','Yisro':'Yitro','Mishpatim':'Mishpatim','Terumah':'Terumah','Tetzaveh':'Tetzaveh','Ki Sisa':'Ki Tisa','Ki Tisa':'Ki Tisa',
 'Vayakhel':'Vayakhel','Pekudei':'Pekudei','Vayikra':'Vayikra','Tzav':'Tzav','Shemini':'Shmini','Tazria':'Tazria','Metzora':'Metzora',
 'Acharei Mos':'Achrei Mot','Kedoshim':'Kedoshim','Emor':'Emor','Behar':'Behar','Bechukosai':'Bechukotai','Bamidbar':'Bamidbar','Naso':'Nasso',
 'Nasso':'Nasso',"Beha'aloscha":"Beha'alotcha",'Shelach':"Sh'lach",'Korach':'Korach','Chukas':'Chukat','Balak':'Balak','Pinchas':'Pinchas',
 'Matos':'Matot','Masei':'Masei','Devarim':'Devarim',"Va'eschanan":'Vaetchanan','Eikev':'Eikev',"Re'eh":"Re'eh",'Shoftim':'Shoftim',
 'Ki Seitzei':'Ki Teitzei','Ki Savo':'Ki Tavo','Nitzavim':'Nitzavim',"Ha'azinu":"Ha'Azinu",
 'Kedushas HaShabbos':'Sefer Kedushat Shabbat','Chanukah':'Chanukah','Purim':'Purim','Purim Katan':'Purim Katan','Shavuos':'Shavuot',
 'Sukkos':'Sukkot','Pesach':'Pesach','Lag BaOmer':'Lag BaOmer','Tu BiShvat':'Tu BiShvat','Rosh Hashanah':'Rosh Hashanah','Rosh HaShanah':'Rosh Hashanah',
 'Parshas Zachor':'Parshat Zachor','Parashas Zachor':'Parshat Zachor','Parshas Parah':'Parshat Parah','Parshas Shekalim':'Parshat Shekalim',
 'Parashas Shekalim':'Parshat Shekalim','Shabbos HaGadol':'Shabbat HaGadol','Motzei Yom Kippur':'Motzei Yom Kippur',
 'Rosh Chodesh Adar':'Rosh Chodesh Adar','Rosh Chodesh Adar II':'Rosh Chodesh Adar II','Rosh Chodesh Av':'Rosh Chodesh Av',
 'Rosh Chodesh Tammuz':'Rosh Chodesh Tammuz','Rosh Chodesh Sivan':'Rosh Chodesh Sivan','Rosh Chodesh Elul':'Rosh Chodesh Elul',
 'Rosh Chodesh Nisan':'Rosh Chodesh Nisan','Rosh Chodesh Kislev':'Rosh Chodesh Kislev','Rosh Chodesh Shvat':'Rosh Chodesh Shvat'}
PERI_DEPTH1 = {'Parshat HaChodesh'}
TANAKH_COMM = {'Rashi':'Rashi','Ramban':'Ramban','Ohr HaChaim':'Or HaChaim','Or HaChaim':'Or HaChaim',
 'Metzudas David':'Metzudat David','Metzudat David':'Metzudat David'}
LIKKUTEI = {'on Samson':'On Shimshon','on Shimshon':'On Shimshon','on the Book of Joshua':'On Book of Joshua','on Sefer Yehoshua':'On Book of Joshua',
 'Compositions on the Festivals':'Compositions on the Festivals','festival discourses':'Compositions on the Festivals','Festivals':'Compositions on the Festivals'}

def alt(keys): return '|'.join(re.escape(k) for k in sorted(keys, key=len, reverse=True))
D = r'(\d+)([ab])'                    # daf
CV = r'(\d+)(?::(\d+))?(?::(\d+))?'    # n[:n[:n]]
RANGE = r'(?:\s?[–-]\s?(\d+)(?!\d|[ab:]))?'

PATTERNS = []  # (regex, builder)
def P(rx, fn): PATTERNS.append((re.compile(rx), fn))

def cv(m, i):  # join numeric groups starting at i
    parts=[g for g in m.groups()[i:i+3] if g]; return ':'.join(parts)

TK = dict(TANAKH, **{k: TANAKH[v] for k, v in TANAKH_ALIAS.items()})
def tanakh(m):
    book = TANAKH_ALIAS.get(m.group(1), m.group(1)); ch=int(m.group(2))
    if ch < 1 or ch > TANAKH[book]: return None
    r = '%s %d' % (book, ch)
    if m.group(3): r += ':' + m.group(3)
    if m.group(4) and m.group(3): r += '-' + m.group(4)
    return r
P(r'\b(' + alt(TK) + r') (\d+)(?::(\d+))?' + RANGE + r'\b', tanakh)

BV = dict({k:k for k in BAVLI}, **BAVLI_ALIAS)
def bavli(m):
    t = BV[m.group(1)]; d=int(m.group(2))
    if d < 2 or d > BAVLI[t] or (d == BAVLI[t] and m.group(3) == 'b' and t in LAST_A): return None
    return '%s %d%s' % (t, d, m.group(3))
P(r'(?<!Jerusalem Talmud )(?<!Yerushalmi )(?<!Rif )(?<!Aggados, )(?<!Aggadot, )(?<!Agadot, )(?<!Anthology, )\b(' + alt(BV) + r') ' + D + r'(?::(\d+))?\b', bavli)

def mishnah(m):
    return '%s %s:%s' % (MISHNAH_ONLY[m.group(2)], m.group(3), m.group(4))
P(r'\b(Mishnah,? )?(' + alt(MISHNAH_ONLY) + r') (\d+):(\d+)\b', mishnah)

def yeru(m):
    return 'Jerusalem Talmud %s %s' % (YERU[m.group(2)], cv(m, 2))
P(r'\b(Jerusalem Talmud,? |Yerushalmi,? )(' + alt(YERU) + r') ' + CV + r'\b', yeru)

def rabbah(m):
    t = RABBAH[m.group(1)]
    if m.group(2): return '%s, Petichta %s' % (t, m.group(3))
    return '%s %s' % (t, cv(m, 3))
P(r'\b(' + alt(RABBAH) + r'),? (?:(Petichta|Pesichta) (\d+)|' + CV + r')\b', rabbah)

def numwork(m):
    t = NUMWORKS[m.group(1)]
    if t == 'Tikkunei Zohar':
        return 'Tikkunei Zohar %s%s' % (m.group(3), m.group(4)) if m.group(4) else None
    if m.group(4): return None
    return '%s %s' % (t, ':'.join(g for g in (m.group(3), m.group(5), m.group(6)) if g))
P(r'\b(' + alt(NUMWORKS) + r'),? (§\s?)?(\d+)([ab])?(?::(\d+))?(?::(\d+))?\b', numwork)

def tanchuma(m):
    return 'Midrash Tanchuma, %s %s' % (TANCHUMA_PARSHA[m.group(1)], cv(m, 1))
P(r'\bMidrash Tanchuma, (' + alt(TANCHUMA_PARSHA) + r') ' + CV + r'\b', tanchuma)

def mekhilta(m): return 'Mekhilta DeRabbi Yishmael, Tractate %s %s' % (MEKHILTA_TRACT[m.group(1)], cv(m, 1))
P(r"\bMekhilta (?:DeRabbi|d'Rabbi) Yishmael, Tractate (" + alt(MEKHILTA_TRACT) + r') ' + CV + r'\b', mekhilta)

def rambam(m):
    return 'Mishneh Torah, %s %s:%s' % (RAMBAM[m.group(1)], m.group(2), m.group(3))
P(r'\b(?:Rambam,? (?:Mishneh Torah,? )?(?:Hilchos|Hilchot|Laws of) |Mishneh Torah,? (?:Laws of |Hilchos )?)(' + alt(RAMBAM) + r') (\d+):(\d+)\b', rambam)

def sa(m): return 'Shulchan Arukh, Orach Chayim %s:%s' % (m.group(1), m.group(2))
P(r'\bShulchan Aruch,? Orach Chaim (\d+):(\d+)\b', sa)
def tur(m): return 'Tur, Orach Chayim %s' % m.group(1)
P(r'\bTur,? Orach Chayim (\d+)\b', tur)

def tcomm(m):
    c = TANAKH_COMM[m.group(1)]; book = m.group(2); ch=int(m.group(3))
    if ch > TANAKH[book]: return None
    r = '%s on %s %d' % (c, book, ch)
    for g in (m.group(4), m.group(5)):
        if g: r += ':' + g
    return r
P(r'\b(' + alt(TANAKH_COMM) + r')(?: on|,) (' + alt(TANAKH) + r') (\d+)(?::(\d+))?(?::(\d+))?\b', tcomm)

def tal_comm(m):
    c = {'Rashi':'Rashi','Tosafot':'Tosafot','Tosafos':'Tosafot'}[m.group(1)]
    t = BV[m.group(2)]; d=int(m.group(3))
    if d > BAVLI[t]: return None
    r = '%s on %s %d%s' % (c, t, d, m.group(4))
    for g in (m.group(5), m.group(6)):
        if g: r += ':' + g
    return r
P(r'\b(Rashi|Tosafot|Tosafos)(?: on|,) (' + alt(BV) + r') ' + D + r'(?::(\d+))?(?::(\d+))?\b', tal_comm)

def onkelos(m): return 'Onkelos %s %s:%s' % (m.group(1), m.group(2), m.group(3))
P(r'\bTargum Onkelos,? (Genesis|Exodus|Leviticus|Numbers|Deuteronomy) (\d+):(\d+)\b', onkelos)

def peri(m):
    node = PERI[m.group(2)]
    if node in PERI_DEPTH1 and m.group(4): return None
    return 'Peri Tzadik, %s %s' % (node, ':'.join(g for g in (m.group(3), m.group(4)) if g))
P(r'\b(Pri Tzaddik|Peri Tzadik), (' + alt(PERI) + r') (\d+)(?::(\d+))?\b', peri)

def likkutei(m): return 'Likkutei Maamarim, %s %s' % (LIKKUTEI[m.group(1)], ':'.join(g for g in (m.group(2), m.group(3)) if g))
P(r"\b(?:Likutei Ma'amarim|Likkutei Maamarim|Likutei Maamarim), (" + alt(LIKKUTEI) + r') §?(\d+)(?::(\d+))?\b', likkutei)

def zohar_named(m): return 'Zohar, %s %s:%s' % (m.group(1), m.group(2), m.group(3))
P(r"\bZohar, (Introduction|Bereshit|Lech Lecha|Terumah|Beshalach|Ki Teitzei|Toldot|Emor) (\d+):(\d+)\b", zohar_named)
def zohar_chadash(m): return 'Zohar Chadash, %s %s' % (m.group(1), m.group(2))
P(r'\bZohar Chadash, (Balak) (\d+)\b', zohar_chadash)
def ozl(m): return 'Ohr Zarua LaTzadik, The Egyptian Exile %s' % m.group(1)
P(r'\bOhr Zarua LaTzaddik, The Egyptian Exile (\d+)\b', ozl)
def kedlevi(m): return 'Kedushat Levi, Exodus, %s %s' % (m.group(1), m.group(2))
P(r'\bKedushat Levi, Exodus, (Tetzaveh) (\d+)\b', kedlevi)
def rif(m): return 'Rif %s %s%s' % (BV[m.group(1)], m.group(2), m.group(3))
P(r'\bRif (' + alt(BV) + r') ' + D, rif)
def tanya(m): return 'Tanya, Part I; Likkutei Amarim %s' % m.group(1)
P(r'\bTanya,? (?:Part I;? )?Likkutei Amarim (\d+)\b', tanya)

COMM_BEFORE = re.compile(r"(Rashi|Tosafot|Tosafos|Maharsha|Ramban|Ritva|Rashba|Ran|Meiri|Chiddushei HaRamban|Rabbeinu Bachya|Anthology|Mei HaShiloach)[^.;\]\)]{0,22}$")
def find_checked(text):
    import sefaria_shapes as SS
    out = []
    for a, b, r in find(text):
        m = COMM_BEFORE.search(text[max(0, a-32):a])
        if m and not re.match(r'(Rashi|Tosafot) on ', r):
            base = re.sub(r' [\d:ab\-]+$', '', r)
            if m.group(1) == 'Rashi' and (base in TANAKH or base in BAVLI):
                r = 'Rashi on ' + r
            elif m.group(1) in ('Tosafot', 'Tosafos') and base in BAVLI and re.search(r'(Tosafot|Tosafos)( write in | \()$', text[max(0, a-32):a]):
                r = 'Tosafot on ' + r
            else:
                continue          # a commentary we do not link to the base text
        r2 = SS.check(r)
        if r2: out.append((a, b, r2))
    return out

def find(text):
    """Return list of (start, end, sefaria_ref), non-overlapping, earliest/longest first."""
    hits = []
    for rx, fn in PATTERNS:
        for m in rx.finditer(text):
            r = fn(m)
            if r: hits.append((m.start(), m.end(), r))
    hits.sort(key=lambda h: (h[0], -(h[1]-h[0])))
    out = []; last = -1
    for h in hits:
        if h[0] >= last: out.append(h); last = h[1]
        elif h[1]-h[0] > out[-1][1]-out[-1][0] and h[0] >= (out[-2][1] if len(out) > 1 else -1) and h[0] <= out[-1][0]:
            out[-1] = h; last = h[1]
    # strip a leading "Mishnah, " etc. from the linked span? keep the whole matched citation
    return out

def url(ref):
    from urllib.parse import quote
    u = ref.replace(' ', '_')
    u = re.sub(r'_(\d+[ab]?)((?::\d+)*)(-\d+)?$', lambda m: '.' + m.group(1) + m.group(2).replace(':', '.') + (m.group(3) or ''), u)
    return 'https://www.sefaria.org/' + quote(u, safe="_.,;'-") + '?lang=bi'
