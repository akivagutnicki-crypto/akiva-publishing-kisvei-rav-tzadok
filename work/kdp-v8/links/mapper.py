# Map the editions' Ashkenazi source labels to Sefaria refs, and validate them offline.
import re, pickle, json, glob, os
I = pickle.load(open('/tmp/claude-0/links/index.pkl', 'rb'))
S = I['struct']; SRC = I['srcrefs']; GEN = I['genre']
SEGREFS = SRC | GEN

TANACH = {
 'Bereishis':'Genesis','Bereshit':'Genesis','Genesis':'Genesis','Shemos':'Exodus','Shemot':'Exodus','Exodus':'Exodus',
 'Vayikra':'Leviticus','Leviticus':'Leviticus','Bamidbar':'Numbers','Numbers':'Numbers','Devarim':'Deuteronomy','Deuteronomy':'Deuteronomy',
 'Yehoshua':'Joshua','Joshua':'Joshua','Shoftim':'Judges','Judges':'Judges',
 'Shmuel I':'I Samuel','I Shmuel':'I Samuel','I Samuel':'I Samuel','Shmuel II':'II Samuel','II Shmuel':'II Samuel','II Samuel':'II Samuel',
 'Melachim I':'I Kings','I Kings':'I Kings','Melachim II':'II Kings','II Kings':'II Kings',
 'Yeshayah':'Isaiah','Yeshayahu':'Isaiah','Isaiah':'Isaiah','Yirmeyah':'Jeremiah','Yirmiyahu':'Jeremiah','Yirmiyah':'Jeremiah','Jeremiah':'Jeremiah',
 'Yechezkel':'Ezekiel','Ezekiel':'Ezekiel','Hoshea':'Hosea','Hosea':'Hosea','Yoel':'Joel','Joel':'Joel','Amos':'Amos',
 'Ovadiah':'Obadiah','Ovadyah':'Obadiah','Obadiah':'Obadiah','Yonah':'Jonah','Jonah':'Jonah','Michah':'Micah','Micah':'Micah',
 'Nachum':'Nahum','Chavakuk':'Habakkuk','Tzefaniah':'Zephaniah','Tzephaniah':'Zephaniah','Chaggai':'Haggai',
 'Zechariah':'Zechariah','Zecharyah':'Zechariah','Malachi':'Malachi',
 'Tehillim':'Psalms','Psalms':'Psalms','Mishlei':'Proverbs','Proverbs':'Proverbs','Iyov':'Job','Job':'Job',
 'Shir HaShirim':'Song of Songs','Song of Songs':'Song of Songs','Rus':'Ruth','Ruth':'Ruth','Eichah':'Lamentations','Eicha':'Lamentations','Lamentations':'Lamentations',
 'Koheles':'Ecclesiastes','Kohelet':'Ecclesiastes','Ecclesiastes':'Ecclesiastes','Esther':'Esther','Daniel':'Daniel','Ezra':'Ezra',
 'Nechemiah':'Nehemiah','Yirmeyahu':'Jeremiah','I Divrei HaYamim':'I Chronicles','II Divrei HaYamim':'II Chronicles','Deut.':'Deuteronomy','Gen.':'Genesis','Ex.':'Exodus','Lev.':'Leviticus','Num.':'Numbers','Ps.':'Psalms','Prov.':'Proverbs','Isa.':'Isaiah','Jer.':'Jeremiah','Ezek.':'Ezekiel','Psalm':'Psalms','Nehemiah':'Nehemiah','Divrei HaYamim I':'I Chronicles','I Chronicles':'I Chronicles','Divrei HaYamim II':'II Chronicles','II Chronicles':'II Chronicles',
}
MAS = {
 'Berachos':'Berakhot','Berakhot':'Berakhot','Brachos':'Berakhot','Shabbos':'Shabbat','Shabbat':'Shabbat','Eruvin':'Eruvin','Pesachim':'Pesachim',
 'Shekalim':'Shekalim','Yoma':'Yoma','Sukkah':'Sukkah','Beitzah':'Beitzah','Rosh Hashanah':'Rosh Hashanah','Rosh HaShanah':'Rosh Hashanah',
 'Taanis':'Taanit','Ta’anis':'Taanit',"Ta'anis":'Taanit','Taanit':'Taanit','Megillah':'Megillah','Moed Katan':'Moed Katan','Chagigah':'Chagigah',
 'Yevamos':'Yevamot','Yevamot':'Yevamot','Kesubos':'Ketubot','Ketubot':'Ketubot','Kesuvos':'Ketubot','Nedarim':'Nedarim','Nazir':'Nazir','Sotah':'Sotah',
 'Gittin':'Gittin','Kiddushin':'Kiddushin','Bava Kamma':'Bava Kamma','Bava Metzia':'Bava Metzia','Bava Basra':'Bava Batra','Bava Batra':'Bava Batra',
 'Sanhedrin':'Sanhedrin','Makkos':'Makkot','Makkot':'Makkot','Shevuos':'Shevuot','Shevuot':'Shevuot','Avodah Zarah':'Avodah Zarah',
 'Horayos':'Horayot','Horayot':'Horayot','Zevachim':'Zevachim','Menachos':'Menachot','Menachot':'Menachot','Chullin':'Chullin',
 'Bechoros':'Bekhorot','Bekhorot':'Bekhorot','Arachin':'Arakhin','Arakhin':'Arakhin','Temurah':'Temurah','Kerisos':'Keritot','Keritot':'Keritot',
 'Meilah':'Meilah','Berakhos':'Berakhot','Bechorot':'Bekhorot','Bekhoros':'Bekhorot','Menahot':'Menachot','Me’ilah':'Meilah','Tamid':'Tamid','Niddah':'Niddah',
}
# Mishnah / Yerushalmi-only tractates
MISH_EXTRA = {"Ma'aser Sheni":'Maaser Sheni','Peah':'Peah','Pe’ah':'Peah','Demai':'Demai','Kilayim':'Kilayim','Shevi’is':'Sheviit',"Shevi'is":'Sheviit','Sheviis':'Sheviit','Sheviit':'Sheviit',
 'Terumos':'Terumot','Terumot':'Terumot','Maasros':'Maasrot','Maaser Sheni':'Maaser Sheni','Challah':'Challah','Orlah':'Orlah','Bikkurim':'Bikkurim',
 'Eduyos':'Eduyot','Eduyot':'Eduyot','Avos':'Avot','Kelim':'Kelim','Keilim':'Kelim','Ohalos':'Oholot','Negaim':'Negaim','Parah':'Parah','Taharos':'Tahorot',
 'Mikvaos':'Mikvaot','Machshirin':'Makhshirin','Zavim':'Zavim','Tevul Yom':'Tevul Yom','Yadayim':'Yadayim','Uktzin':'Oktzin','Middos':'Middot','Kinnim':'Kinnim'}
MID = {
 'Bereishis Rabbah':'Bereshit Rabbah','Bereshit Rabbah':'Bereshit Rabbah','Bereishit Rabbah':'Bereshit Rabbah','Genesis Rabbah':'Bereshit Rabbah',
 'Shemos Rabbah':'Shemot Rabbah','Shemot Rabbah':'Shemot Rabbah','Vayikra Rabbah':'Vayikra Rabbah','Bamidbar Rabbah':'Bamidbar Rabbah',
 'Devarim Rabbah':'Devarim Rabbah','Shir HaShirim Rabbah':'Shir HaShirim Rabbah','Rus Rabbah':'Ruth Rabbah','Ruth Rabbah':'Ruth Rabbah',
 'Esther Rabbah':'Esther Rabbah','Eichah Rabbah':'Eikhah Rabbah','Eikhah Rabbah':'Eikhah Rabbah','Eicha Rabbah':'Eikhah Rabbah',
 'Koheles Rabbah':'Kohelet Rabbah','Kohelet Rabbah':'Kohelet Rabbah',
 'Midrash Tehillim':'Midrash Tehillim','Midrash Mishlei':'Midrash Mishlei','Pirkei DeRabbi Eliezer':'Pirkei DeRabbi Eliezer','Pirkei D’Rabbi Eliezer':'Pirkei DeRabbi Eliezer',
 'Tanna DeBei Eliyahu Rabbah':'Tanna DeBei Eliyahu Rabbah','Tanna DeVei Eliyahu Rabbah':'Tanna DeBei Eliyahu Rabbah','Tanna DeBei Eliyahu Zuta':'Tanna DeBei Eliyahu Zuta','Tanna DeVei Eliyahu Zuta':'Tanna DeBei Eliyahu Zuta',
 'Avos DeRabbi Nasan':'Avot DeRabbi Natan','Avos DeRabbi Nassan':'Avot DeRabbi Natan','Avot DeRabbi Natan':'Avot DeRabbi Natan','Avos D’Rabbi Nosson':'Avot DeRabbi Natan',
 'Pesikta Rabbati':'Pesikta Rabbati','Pesikta Rabbasi':'Pesikta Rabbati',"Pirkei D'Rabbi Eliezer":'Pirkei DeRabbi Eliezer',"Tanna D'vei Eliyahu Rabbah":'Tanna DeBei Eliyahu Rabbah','Tanna Devei Eliyahu Rabbah':'Tanna DeBei Eliyahu Rabbah',"Avos D'Rabbi Nasan":'Avot DeRabbi Natan',"Avos D'Rabbi Nosson":'Avot DeRabbi Natan','Seder Olam':'Seder Olam Rabbah',"Avot D'Rabbi Natan":'Avot DeRabbi Natan',"Avos D'Rabbi Natan":'Avot DeRabbi Natan',"Avos d'Rabbi Natan":'Avot DeRabbi Natan',"Tanna D'Vei Eliyahu Zuta":'Tanna DeBei Eliyahu Zuta',"Tanna D'vei Eliyahu Zuta":'Tanna DeBei Eliyahu Zuta',"Tanna D'Vei Eliyahu Rabbah":'Tanna DeBei Eliyahu Rabbah',"Avot d'Rabbi Natan":'Avot DeRabbi Natan',"Avos d'Rabbi Nasan":'Avot DeRabbi Natan','Semachos':'Tractate Semachot','Sefer Chasidim':'Sefer Chasidim','Mechilta DeRabbi Shimon bar Yochai':'Mekhilta DeRabbi Shimon Ben Yochai','Pesikta DeRav Kahana':'Pesikta DeRav Kahana','Sifrei Devarim':'Sifrei Devarim','Sifrei, Devarim':'Sifrei Devarim',
 'Sifrei Bamidbar':'Sifrei Bamidbar','Sifrei, Bamidbar':'Sifrei Bamidbar','Midrash Shmuel':'Midrash Shmuel','Seder Olam Rabbah':'Seder Olam Rabbah',
 'Yalkut Shimoni on Nach':'Yalkut Shimoni on Nach','Yalkut Shimoni on Torah':'Yalkut Shimoni on Torah',
 'Mishnah Berurah':'Mishnah Berurah','Derush al HaTorah':'Derush al HaTorah','Akeidas Yitzchak, Sha\'ar':'Akeidat Yitzchak','Heikhalot Rabbati':'Heikhalot Rabbati','Sefer Yetzirah':'Sefer Yetzirah','Kuzari':'Kuzari','Mesillas Yesharim':'Mesillat Yesharim','Mesillat Yesharim':'Mesillat Yesharim',
 'Netzach Yisrael':'Netzach Yisrael','Gevuros Hashem':'Gevurot Hashem','Gevurot Hashem':'Gevurot Hashem','Tiferes Yisrael':'Tiferet Yisrael','Tiferet Yisrael':'Tiferet Yisrael',
 'Derech Chaim':'Derekh Chayyim','Derech Chaim on Avot':'Derekh Chayyim','Derech Chaim on Avos':'Derekh Chayyim','Derekh Chayyim':'Derekh Chayyim',
 'Ner Mitzvah':'Ner Mitzvah','Sefer HaChinuch':'Sefer HaChinukh','Sefer HaChinukh':'Sefer HaChinukh','Chinuch':'Sefer HaChinukh',
 'Tikkunei Zohar':'Tikkunei Zohar','Shenei Luchos HaBris':'Shenei Luchot HaBerit',
 # Rav Tzadok (Sefaria titles)
 'Tzidkas HaTzaddik':'Tzidkat HaTzadik','Tzidkat HaTzadik':'Tzidkat HaTzadik','Machshavos Charutz':'Machshavot Charutz','Machshavot Charutz':'Machshavot Charutz',
 'Takanas HaShavin':'Takanat HaShavin','Takanat HaShavin':'Takanat HaShavin','Tikkun HaShavin':'Takanat HaShavin','Divrei Soferim':'Divrei Soferim',
 'Yisrael Kedoshim':'Yisrael Kedoshim','Divrei Chalomos':'Divrei Chalomot','Divrei Chalomot':'Divrei Chalomot','Es HaOchel':'Et HaOchel','Eis HaOchel':'Et HaOchel',
 'Sichas Malachei HaShareis':'Sichat Malakhei HaSharet','Sichas Malachei HaShares':'Sichat Malakhei HaSharet','Sichas Sheidim':'Sichat Shedim','Sichas Shedim':'Sichat Shedim',
 'Resisei Layla':'Resisei Layla','Resisei Laylah':'Resisei Layla','Poked Akarim':'Poked Akarim','Sefer HaZichronos':'Sefer HaZikhronot',
 'Meishiv HaTaanah':"Meshiv HaTa'anah",'Meshiv HaTaanah':"Meshiv HaTa'anah",
}
RAMBAM = {
 'Teshuvah':'Repentance','Yesodei HaTorah':'Foundations of the Torah','Deos':'Human Dispositions','De’os':'Human Dispositions',"De'os":'Human Dispositions','Deyos':'Human Dispositions',
 'Issurei Bi’ah':'Forbidden Intercourse',"Issurei Bi'ah":'Forbidden Intercourse','Issurei Biah':'Forbidden Intercourse',
 'Geirushin':'Divorce','Gerushin':'Divorce','Megillah':'Scroll of Esther and Hanukkah','Megillah uChanukah':'Scroll of Esther and Hanukkah','Chanukah':'Scroll of Esther and Hanukkah',
 'Melachim':'Kings and Wars','Melachim uMilchamos':'Kings and Wars','Avodah Zarah':'Foreign Worship and Customs of the Nations','Avodas Kochavim':'Foreign Worship and Customs of the Nations',
 'Talmud Torah':'Torah Study','Shabbos':'Sabbath','Berachos':'Blessings','Kiddush HaChodesh':'Sanctification of the New Month','Tefillah':'Prayer and the Priestly Blessing',
 'Ishus':'Marriage','Mamrim':'Rebels','Sanhedrin':'The Sanhedrin and the Penalties within Their Jurisdiction','Chametz uMatzah':'Leavened and Unleavened Bread',
 'Shofar':'Shofar, Sukkah and Lulav','Lulav':'Shofar, Sukkah and Lulav','Sukkah':'Shofar, Sukkah and Lulav','Tzitzis':'Fringes','Tefillin':'Tefillin, Mezuzah and the Torah Scroll',
 'Krias Shema':'Reading the Shema','Kriyas Shema':'Reading the Shema','Yom Tov':'Rest on a Holiday','Shevisas Yom Tov':'Rest on a Holiday','Shevisas Asor':'Rest on the Tenth of Tishrei',
 'Taaniyos':'Fasts','Matnos Aniyim':'Gifts to the Poor','Avel':'Mourning','Aveilus':'Mourning','Beis HaBechirah':'The Chosen Temple','Nezirus':'Nazariteship','Nedarim':'Vows',
 'Shevuos':'Oaths','Ma’achalos Asuros':'Forbidden Foods','Maachalos Asuros':'Forbidden Foods','Rotzeach':'Murderer and the Preservation of Life','Edus':'Testimony',
 'Me’ilah':'Trespass','Meilah':'Trespass','Klei HaMikdash':'Vessels of the Sanctuary and Those who Serve Therein','Terumos':'Heave Offerings','Kilayim':'Diverse Species',
 'Bikkurim':'First Fruits and other Gifts to Priests Outside the Sanctuary','Shemittah veYovel':'Sabbatical Year and the Jubilee','Issurei Mizbe’ach':'Things Forbidden on the Altar',
 'Ma’aseh HaKorbanos':'Sacrificial Procedure','Temidin uMusafin':'Daily Offerings and Additional Offerings','Arachin':'Appraisals and Devoted Property','Mechirah':'Sales',
 'Sechirus':'Hiring','Nizkei Mammon':'Damages to Property','Geneivah':'Theft','Gezeilah va’Aveidah':'Robbery and Lost Property','Malveh veLoveh':'Creditor and Debtor',
 'To’en veNit’an':'Plaintiff and Defendant','Nachalos':'Inheritances','Na’arah Besulah':'Virgin Maiden','Yibum vaChalitzah':'Levirate Marriage and Release','Sotah':'Woman Suspected of Infidelity',
 'Tum’as Mes':'Defilement by a Corpse','Mikva’os':'Immersion Pools','Shechitah':'Ritual Slaughter','Ma’aser':'Tithes','Ma’aser Sheni':'Second Tithes and Fourth Year\'s Fruit',
 'Korban Pesach':'Paschal Offering','Chagigah':'Festival Offering','Bias HaMikdash':'Entering the Sanctuary','Avodas Yom HaKippurim':'Service on the Day of Atonement',
 'Shekalim':'Sheqel Dues','Tumas Meis':'Defilement by a Corpse','Tumas Mes':'Defilement by a Corpse','Chametz UMatzah':'Leavened and Unleavened Bread','Shemitah VeYovel':'Sabbatical Year and the Jubilee','Shemittah VeYovel':'Sabbatical Year and the Jubilee','Bechoros':'Firstlings','Kiddush Hachodesh':'Sanctification of the New Month','Milah':'Circumcision','Sefer Torah':'Tefillin, Mezuzah and the Torah Scroll','Mezuzah':'Tefillin, Mezuzah and the Torah Scroll',
}
SA = {'Orach Chaim':'Orach Chayim','Orach Chayim':'Orach Chayim','OC':'Orach Chayim','Yoreh De’ah':"Yoreh De'ah","Yoreh De'ah":"Yoreh De'ah",'Yoreh Deah':"Yoreh De'ah",
      'Even HaEzer':'Even HaEzer','Choshen Mishpat':'Choshen Mishpat'}
# Chumash parsha names -> Sefaria node names (Midrash Tanchuma, Zohar, Peri Tzadik use these)
PARSHA = {
 'Bereishis':'Bereshit','Bereshit':'Bereshit','Noach':'Noach','Lech Lecha':'Lech Lecha','Vayeira':'Vayera','Vayera':'Vayera','Chayei Sarah':'Chayei Sara','Chayei Sara':'Chayei Sara',
 'Toldos':'Toldot','Toldot':'Toldot','Vayeitzei':'Vayetzei','Vayetzei':'Vayetzei','Vayishlach':'Vayishlach','Vayeishev':'Vayeshev','Vayeshev':'Vayeshev',
 'Mikeitz':'Miketz','Miketz':'Miketz','Vayigash':'Vayigash','Vayechi':'Vayechi','Shemos':'Shemot','Shemot':'Shemot','Va’eira':'Vaera','Vaeira':'Vaera','Vaera':'Vaera','Va’era':'Vaera',
 'Bo':'Bo','Beshalach':'Beshalach','Yisro':'Yitro','Yitro':'Yitro','Mishpatim':'Mishpatim','Terumah':'Terumah','Tetzaveh':'Tetzaveh','Ki Sisa':'Ki Tisa','Ki Tisa':'Ki Tisa',
 'Vayakhel':'Vayakhel','Pekudei':'Pekudei','Vayikra':'Vayikra','Tzav':'Tzav','Shemini':'Shmini','Shmini':'Shmini','Tazria':'Tazria','Metzora':'Metzora',
 'Acharei Mos':'Achrei Mot','Acharei Mot':'Achrei Mot','Achrei Mot':'Achrei Mot','Kedoshim':'Kedoshim','Emor':'Emor','Behar':'Behar','Bechukosai':'Bechukotai','Bechukotai':'Bechukotai',
 'Bamidbar':'Bamidbar','Naso':'Nasso','Nasso':'Nasso','Beha’aloscha':"Beha'alotcha","Beha'aloscha":"Beha'alotcha",'Behaaloscha':"Beha'alotcha",'Shelach':"Sh'lach","Sh'lach":"Sh'lach",
 'Korach':'Korach','Chukas':'Chukat','Chukat':'Chukat','Balak':'Balak','Pinchas':'Pinchas','Matos':'Matot','Matot':'Matot','Masei':'Masei','Devarim':'Devarim',
 'Va’eschanan':'Vaetchanan','Vaeschanan':'Vaetchanan','Vaetchanan':'Vaetchanan','Eikev':'Eikev','Re’eh':"Re'eh","Re'eh":"Re'eh",'Shoftim':'Shoftim',
 'Ki Seitzei':'Ki Teitzei','Ki Teitzei':'Ki Teitzei','Ki Savo':'Ki Tavo','Ki Tavo':'Ki Tavo','Nitzavim':'Nitzavim','Vayeilech':'Vayeilech',
 'Ha’azinu':"Ha'Azinu","Ha'Azinu":"Ha'Azinu",'Ha’Azinu':"Ha'Azinu","Ha'azinu":"Ha'Azinu",'Haazinu':"Ha'Azinu",'Vezos HaBerachah':"V'Zot HaBerachah",
}
PT_EXTRA = {'Kedushas HaShabbos':'Sefer Kedushat Shabbat','Kedushas Shabbos':'Sefer Kedushat Shabbat','Shevisas Shabbos':'Kuntres Shvitat Shabbat',
 'Chanukah':'Chanukah','Purim':'Purim','Pesach':'Pesach','Shavuos':'Shavuot','Rosh Hashanah':'Rosh Hashanah','Rosh HaShanah':'Rosh Hashanah','Sukkos':'Sukkot',
 'Pidyon HaBen':'Pidyon Haben','Pidyon Haben':'Pidyon Haben','Amalah shel Torah':'Kuntres Amalah shel Torah','Tu BiShvat':'Tu BiShvat','Lag BaOmer':'Lag BaOmer',
 'Parshas Zachor':'Parshat Zachor','Parashas Zachor':'Parshat Zachor','Parshas Shekalim':'Parshat Shekalim','Parashas Shekalim':'Parshat Shekalim',
 'Parshas Parah':'Parshat Parah','Parashas Parah':'Parshat Parah','Parshas HaChodesh':'Parshat HaChodesh','Shabbos HaGadol':'Shabbat HaGadol',
 'Rosh Chodesh Adar':'Rosh Chodesh Adar','Rosh Chodesh Adar II':'Rosh Chodesh Adar II','Rosh Chodesh Tammuz':'Rosh Chodesh Tammuz','Rosh Chodesh Av':'Rosh Chodesh Av',
 'Rosh Chodesh Elul':'Rosh Chodesh Elul','Rosh Chodesh Nisan':'Rosh Chodesh Nisan','Rosh Chodesh Sivan':'Rosh Chodesh Sivan','Rosh Chodesh Iyar':'Rosh Chodesh Iyar',
 'Rosh Chodesh Kislev':'Rosh Chodesh Kislev','Rosh Chodesh Shvat':'Rosh Chodesh Shvat','Rosh Chodesh Cheshvan':'Rosh Chodesh Cheshvan','Purim Katan':'Purim Katan',
 'Shushan Purim':'Shushan Purim','Pesach Sheni':'Pesach Sheni','Motzei Yom Kippur':'Motzei Yom Kippur','Erev Yom Kippur':'Erev Yom Kippur','Chamishah Asar BeAv':'The Fifteenth of Av',
 'Shabbos Shuvah':'Vayeilech and Shabbat Shuvah','Vayeilech and Shabbos Shuvah':'Vayeilech and Shabbat Shuvah','Kuntres Amalah shel Torah':'Kuntres Amalah shel Torah','Vayeilech':'Vayeilech and Shabbat Shuvah'}
SOD = {'Hoshana Rabba':'Hoshana Rabba','Night of Shabbos Chol HaMoed Pesach':'The Night of Shabbat Chol HaMoed Pesach','Rosh Hashanah':'Rosh Hashanah','Rosh HaShanah':'Rosh Hashanah','Shabbos Chol HaMoed Pesach':'Shabbat Chol HaMoed Pesach','Yom Kippur':'Yom Kippur','Sukkos':'Sukkot','Shabbos Chol HaMoed Sukkos':'Shabbat Chol HaMoed Sukkot','Hoshana Rabbah':'Hoshana Rabba',
 'Shemini Atzeres':'Shemini Atzeret','Simchas Torah':'Simchat Torah','Parashas Shekalim':'Parashat Shekalim','Parashas Zachor':'Parashat Zakhor','Zachor':'Parashat Zakhor',
 'Purim':'Purim','Parashas Parah':'Parashat Parah','Parashas HaChodesh':'Parashat HaChodesh','Shabbos HaGadol':'Shabbat HaGadol','First Night of Pesach':'The First Night of Pesach',
 'Seventh Night of Pesach':'The Seventh Night of Pesach','Seventh Day of Pesach':'The Seventh Day of Pesach','Eighth Day of Pesach':'The Eighth Day of Pesach',
 'First Day of Pesach':'The First Day of Pesach','Second Day of Pesach':'The Second Day of Pesach'}

def daf_index(a):
    m = re.fullmatch(r'(\d+)([ab])', a)
    if not m: return None
    return (int(m[1]) - 1) * 2 + (0 if m[2] == 'a' else 1)

def addr_ok(title, addr):
    """addr: list of address tokens (strings). Check against the offline struct of `title`."""
    s = S.get(title)
    if not s: return None          # unknown offline
    at = s['addr'] or []; idx = []
    for i, tok in enumerate(addr):
        if i >= len(at): return False
        if at[i] == 'Talmud':
            d = daf_index(tok)
            if d is None: return False
            idx.append(d)
        else:
            if not tok.isdigit(): return False
            idx.append(int(tok) - 1)
    sec = s['sec']
    if len(idx) == 0: return True
    if len(idx) <= (s['depth'] or 0) - 1:
        return tuple(idx) in sec
    # segment level: parent section must exist with enough children
    parent = tuple(idx[:-1])
    n = sec.get(parent)
    return n is not None and 0 <= idx[-1] < n
def addr_ok_strict(title, addr):
    r = addr_ok(title, addr)
    return r

def seg_ok(ref):
    """Validate a ref against the segment-ref sets (Zohar, Tanya, Mishnah, Tosefta...)."""
    if ref in SEGREFS: return True
    p = ref + ':'
    for r in SEGREFS:
        if r.startswith(p): return True
        # ranged entries like 'X 41:10-20'
    m = re.match(r'^(.*) (\d+):(\d+)$', ref)
    if m:
        t, a, b = m[1], int(m[2]), int(m[3])
        for r in SEGREFS:
            mm = re.match(re.escape(t) + r' (\d+):(\d+)(?:-(\d+))?$', r)
            if mm and int(mm[1]) == a and int(mm[2]) <= b <= int(mm[3] or mm[2]): return True
    return False

# ---------------- Rav Tzadok exports (offline structure) ----------------
RTX = {}
for f in glob.glob('/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/sefaria/*.json'):
    j = json.load(open(f)); RTX[j['title']] = j['text']
def rt_ok(title, nodes, addr):
    t = RTX.get(title)
    if t is None: return None
    for n in nodes:
        if not isinstance(t, dict) or n not in t: return False
        t = t[n]
    if isinstance(t, dict):
        if '' in t: t = t['']
        else: return False
    for a in addr:
        if not a.isdigit() or not isinstance(t, list): return False
        i = int(a) - 1
        if i < 0 or i >= len(t) or t[i] in ('', None, []): return False
        t = t[i]
    return True

ROMAN = {'I':'1','II':'2','III':'3','IV':'4','1':'1','2':'2','3':'3'}
NEFESH = {'1':'Gate I','2':'Gate II','3':'Gate III','4':'Gate IV'}
MECH = {'Shirah':'Shirah','Amalek':'Amalek','Pischa':'Pischa','Bo':'Pischa','Beshalach':'Vayehi Beshalach','Vayehi Beshalach':'Vayehi Beshalach','Bachodesh':'Bachodesh',
        'Yisro':'Bachodesh','Nezikin':'Nezikin','Mishpatim':'Nezikin','Kaspa':'Kaspa','Shabbata':'Shabbata','Vayassa':'Vayassa','Tractate Amalek':'Amalek','Tractate Shirah':'Shirah'}
TORAH5 = {'Genesis','Exodus','Leviticus','Numbers','Deuteronomy'}
COMM = {'Rashi':'Rashi on','Ramban':'Ramban on','Ibn Ezra':'Ibn Ezra on','Sforno':'Sforno on','Ohr HaChaim':'Or HaChaim on','Or HaChaim':'Or HaChaim on',
        'Kli Yakar':'Kli Yakar on','Radak':'Radak on','Metzudas David':'Metzudat David on','Metzudat David':'Metzudat David on','Malbim':'Malbim on',
        'Tosafos':'Tosafot on','Tosafot':'Tosafot on','Maharsha':'Chidushei Agadot on','Ran':'Ran on','Ritva':'Ritva on','Rashba':'Rashba on',
        'Rabbeinu Yonah':'Rabbeinu Yonah on','Bartenura':'Bartenura on','Rambam':'Rambam on','Tiferes Yisrael':'Tiferet Yisrael on','Rashbam':'Rashbam on','Rosh':'Rosh on','Meiri':'Meiri on','Maharam':'Maharam on','Maharshal':'Maharshal on'}

def norm(s):
    return s.replace('’', "'").replace('‘', "'").strip(' ,;')

def splitaddr(a):
    """'33b–34a' -> (['33b'], ['34a']) ; '9:22–23' -> (['9','22'],['9','23']); '1:31-2:3' -> ..."""
    a = a.replace('–', '-').replace('—', '-').strip()
    if '-' in a:
        x, y = a.split('-', 1)
        X = x.strip().split(':'); Y = y.strip().split(':')
        if len(Y) < len(X): Y = X[:len(X) - len(Y)] + Y
        return X, Y
    X = a.split(':'); return X, None

def mkref(title, X, Y=None):
    r = title + (' ' + ':'.join(X) if X else '')
    if Y and Y != X:
        # Sefaria range syntax: shared prefix only once
        k = 0
        while k < len(X) - 1 and X[k] == Y[k]: k += 1
        r += '-' + ':'.join(Y[k:])
    return r

def check(title, X, Y, nodes=None, rt=None):
    """Returns 'ok', 'bad', or 'live' (cannot check offline)."""
    if rt:
        r1 = rt_ok(rt, nodes or [], X); r2 = True if not Y else rt_ok(rt, nodes or [], Y)
        if r1 is None: return 'live'
        return 'ok' if (r1 and r2) else 'bad'
    r1 = addr_ok(title, X)
    if r1 is None:
        if title in SEGREFS or any(x.startswith(title + ' ') or x.startswith(title + ',') for x in ()): pass
        ok1 = seg_ok(mkref(title, X)) if X else any(r.startswith(title + ' ') for r in SEGREFS)
        ok2 = True if not Y else seg_ok(mkref(title, Y))
        if ok1 and ok2: return 'ok'
        return 'live'
    r2 = True if not Y else addr_ok(title, Y)
    return 'ok' if (r1 and r2) else 'bad'

def _t(t):  # tidy a title fragment
    t = norm(t)
    t = re.sub(r'^(?:Compare|See|Cf\.|Source|also|and|Rav Tzadok|R\. Tzadok|Halachah|Halakhah|Chassidus|Machshavah|Mussar|Kabbalah|Midrash|Talmud Bavli|Meforshei HaShas|Meforshei Tanach|Parallels —)\b[,:]?\s*', '', t)
    return t.strip(' ,')

def resolve(t, a, after=''):
    """t: title text, a: address text, after: text right after the address. Returns (ref, status) or (None, reason)."""
    t = norm(t); a = a.strip()
    X, Y = splitaddr(a)
    talmud = bool(re.fullmatch(r'\d+[ab]', X[0]))
    # ---- Zohar by volume and daf
    m = re.fullmatch(r'Zohar,? (I|II|III|1|2|3)', t)
    vol = daf = None
    if m and talmud: vol, daf = m[1], X[0]
    if t == 'Zohar' and len(X) == 2 and X[0] in ('1','2','3') and re.fullmatch(r'\d+[ab]', X[1]): vol, daf = X[0], X[1]
    if vol:
        pm = re.match(r"\s*(?:\(|,\s*)(?:Ra'aya Me(?:h|he)imna,?\s*)?([A-Z][\w' ]+?)(?:\)|[,;.:]|\s—|$)", after.replace('’', "'"))
        P = (PARSHA.get(norm(pm[1])) if pm else None)
        Z = zohar_parsha(vol, daf)
        if P and Z and P != Z and not (P == 'Bereshit' and Z == 'Introduction'): return (None, 'zohar-parsha-conflict')
        P = Z or P
        if P and any(r.startswith('Zohar, ' + P + ' ') for r in SEGREFS): return ('Zohar, ' + P, 'ok-parsha')
        return (None, 'zohar-daf-no-parsha')
    m = re.fullmatch(r"Zohar,? (.+)", t)
    if m and talmud and len(X) == 1 and PARSHA.get(m[1]):
        P = PARSHA[m[1]]
        V = '1' if P in ('Bereshit','Noach','Lech Lecha','Vayera','Chayei Sara','Toldot','Vayetzei','Vayishlach','Vayeshev','Miketz','Vayigash','Vayechi') else '2' if P in ('Shemot','Vaera','Bo','Beshalach','Yitro','Mishpatim','Terumah','Tetzaveh','Ki Tisa','Vayakhel','Pekudei') else '3'
        Z = zohar_parsha(V, X[0])
        if Z and Z != P: return (None, 'zohar-parsha-conflict')
        if any(r.startswith('Zohar, ' + P + ' ') for r in SEGREFS): return ('Zohar, ' + P, 'ok-parsha')
    m = re.fullmatch(r"(?:Zohar,? )?(?:Ra'aya|Raaya|Ra'ya) Me(?:h|he)(?:i|e)mna,? (.+)", t)
    if m and talmud and len(X) == 1 and PARSHA.get(m[1]):
        P = PARSHA[m[1]]
        if any(r.startswith('Zohar, ' + P + ' ') for r in SEGREFS): return ('Zohar, ' + P, 'ok-parsha')
    m = re.fullmatch(r"Ra'aya Me(?:h|he)imna,? (.+)", t)
    if m and not talmud and PARSHA.get(m[1]): t = 'Zohar, ' + m[1]
    # ---- Zohar, Parsha a:b
    m = re.fullmatch(r'Zohar,? (.+)', t)
    if m and not talmud:
        P = PARSHA.get(m[1]) or ({'Introduction':'Introduction','Hakdamah':'Introduction','Idra Rabba':'Idra Rabba','Idra Zuta':'Idra Zuta'}.get(m[1]))
        if P:
            ref = mkref('Zohar, ' + P, X, Y)
            if seg_ok(mkref('Zohar, ' + P, X[:1])): return (ref, 'live' if len(X) > 1 else 'ok')
            return (None, 'zohar-bad-addr')
    # ---- Tikkunei Zohar
    m = re.fullmatch(r'Tikkunei Zohar(?:,? (?:Introduction|introduction|Tikkunim))?', t)
    if m and talmud: return (mkref('Tikkunei Zohar', X, Y), 'live')
    if re.fullmatch(r'(?:Tikkunei Zohar,? )?Tikkun', t) and not talmud:
        dm = re.match(r'\s*\((\d+[ab])\)', after)
        if dm: return ('Tikkunei Zohar ' + dm[1], 'live')
        return (None, 'tikkun-no-daf')
    m = re.fullmatch(r"Zohar Chadash,? (.+)", t)
    if m and talmud and PARSHA.get(m[1]):
        node = 'Zohar Chadash, ' + PARSHA[m[1]]
        if any(r.startswith(node + ' ') for r in SEGREFS): return (node, 'ok-parsha')
    if m and not talmud:
        node = 'Zohar Chadash, ' + m[1]
        if any(r.startswith(node + ' ') for r in SEGREFS): return (mkref(node, X, Y), 'live')
    if t == 'Sefer Yetzirah' and not talmud and re.match(r"\s*\(Gra", after):
        return (mkref('Sefer Yetzirah Gra Version', X, Y), 'ok' if any(r.startswith('Sefer Yetzirah Gra Version ' + X[0]) for r in SEGREFS) else 'live')
    # ---- Tanach
    if t in TANACH and not talmud: return _fin(TANACH[t], X, Y)
    # ---- Bavli
    if t in MAS and talmud: return _fin(MAS[t], X, Y)
    if t in MAS and not talmud: return (None, 'tractate-without-daf')
    # ---- Mishnah
    m = re.fullmatch(r'Mishnah,? (.+)', t)
    if m and not talmud:
        n = m[1]
        if n in ('Avos','Avot'): return _fin('Pirkei Avot', X, Y)
        nm = MAS.get(n) or MISH_EXTRA.get(n)
        if nm: return _fin('Mishnah ' + nm, X, Y)
    if t in ('Eduyos','Eduyot','Uktzin','Kelim','Keilim','Yadayim','Ohalos','Negaim','Mikvaos','Machshirin','Zavim','Tevul Yom','Middos','Kinnim','Taharos') and not talmud:
        return _fin('Mishnah ' + MISH_EXTRA[t], X, Y)
    if t in ('Avos', 'Avot', 'Pirkei Avos', 'Pirkei Avot', 'Pirkei Avoth') and not talmud: return _fin('Pirkei Avot', X, Y)
    # ---- Yerushalmi
    m = re.fullmatch(r'(?:Yerushalmi|Jerusalem Talmud),? (.+)', t)
    if m:
        nm = MAS.get(m[1]) or MISH_EXTRA.get(m[1])
        if nm and not talmud: return _fin('Jerusalem Talmud ' + nm, X, Y)
        return (None, 'yerushalmi-form')
    m = re.fullmatch(r'Tosefta,? (.+)', t)
    if m:
        nm = MAS.get(m[1]) or MISH_EXTRA.get(m[1])
        if nm and not talmud: return _fin('Tosefta ' + nm, X, Y)
    m = re.fullmatch(r"(Eichah Rabbah|Eikhah Rabbah|Esther Rabbah),? (?:Pesichta|Petichta|Pesichasa)", t)
    if m and not talmud: return _fin(('Eikhah Rabbah' if 'ah Rabbah' in m[1] and 'Esther' not in m[1] else 'Esther Rabbah') + ', Petichta', X, Y)
    m = re.fullmatch(r"Sifrei,? (.+)", t)
    if m and not talmud and len(X) == 1 and PARSHA.get(m[1]) in ('Devarim','Vaetchanan','Eikev',"Re'eh",'Shoftim','Ki Teitzei','Ki Tavo','Nitzavim','Vayeilech',"Ha'Azinu","V'Zot HaBerachah"): return _fin('Sifrei Devarim', X, Y)
    if m and not talmud and len(X) == 1 and PARSHA.get(m[1]) in ('Nasso',"Beha'alotcha","Sh'lach",'Korach','Chukat','Balak','Pinchas','Matot','Masei'): return _fin('Sifrei Bamidbar', X, Y)
    m = re.fullmatch(r"Yalkut Shimoni,? (.+)", t)
    if m and not talmud and len(X) == 1 and PARSHA.get(m[1]): return _fin('Yalkut Shimoni on Torah', X, Y)
    m = re.fullmatch(r"(Taz|Turei Zahav|Shach|Siftei Kohen|Magen Avraham|Mishnah Berurah|Be'er Heitev|Ba'er Heitev),? (.+)", t)
    if m and not talmud and m[2] in SA:
        c = {'Taz':'Turei Zahav','Turei Zahav':'Turei Zahav','Shach':'Siftei Kohen','Siftei Kohen':'Siftei Kohen','Magen Avraham':'Magen Avraham',"Be'er Heitev":"Ba'er Hetev","Ba'er Heitev":"Ba'er Hetev"}.get(m[1])
        if c: return (mkref(c + ' on Shulchan Arukh, ' + SA[m[2]], X, Y), 'live')
    m = re.fullmatch(r"(Kesef Mishneh|Mishneh LaMelech|Maggid Mishneh|Lechem Mishneh|Raavad),? (?:Hilchos )?(.+)", t)
    if m and not talmud and RAMBAM.get(m[2]):
        c = {'Raavad':'Hasagot HaRaavad'}.get(m[1], m[1])
        return (mkref(c + ' on Mishneh Torah, ' + RAMBAM[m[2]], X, Y), 'live')
    # ---- Midrash Tanchuma
    m = re.fullmatch(r'(?:Midrash )?Tanchuma,? (.+)', t)
    if m and not talmud:
        P = PARSHA.get(m[1])
        if P: return _fin('Midrash Tanchuma, ' + P, X, Y)
    # ---- Mechilta
    m = re.fullmatch(r"(?:Mekhilta DeRabbi Yishmael|Mechilta DeRabbi Yishmael|Mekhilta deRabbi Yishmael|Mekhilta d'Rabbi Yishmael|Mechilta d'Rabbi Yishmael|Mekhilta D'Rabbi Yishmael|Mechilta|Mekhilta),? (?:Beshalach, |Bo, |Yisro, |Mishpatim, )?(?:Tractate )?(.+)", t)
    if m and not talmud and m[1] in MECH: return _fin('Mekhilta DeRabbi Yishmael, Tractate ' + MECH[m[1]], X, Y)
    # ---- Yalkut Shimoni
    m = re.fullmatch(r'Yalkut Shimoni,? (?:on )?(.+)', t)
    if m and not talmud and len(X) == 1:
        b = TANACH.get(m[1])
        if b: return _fin('Yalkut Shimoni on ' + ('Torah' if b in TORAH5 else 'Nach'), X, Y)
    # ---- Rambam
    m = re.fullmatch(r"(?:Rambam,? )?(?:Hilchos|Hilkhot|Hil\.) (.+)", t)
    if m and not talmud:
        e = RAMBAM.get(m[1])
        if e: return _fin('Mishneh Torah, ' + e, X, Y)
        return (None, 'rambam-hilchos-unknown:' + m[1])
    m = re.fullmatch(r'Mishneh Torah,? (?:Laws of |Hilchos )?(.+)', t)
    if m and not talmud: return _fin('Mishneh Torah, ' + (RAMBAM.get(m[1]) or m[1]), X, Y)
    m = re.fullmatch(r"(?:Rambam,? )?(?:Moreh Nevuchim|Guide for the Perplexed|Guide of the Perplexed)(?:,? (I|II|III))?", t)
    if m and not talmud:
        if m[1]: return _fin('Guide for the Perplexed, Part ' + ROMAN[m[1]], X, Y)
        if len(X) == 2: return _fin('Guide for the Perplexed, Part ' + X[0], X[1:], Y[1:] if Y else None)
    # ---- Shulchan Aruch / Rema / Tur / Mishnah Berurah
    m = re.fullmatch(r"(?:Shulchan Aruch|Shulchan Arukh|Rema|Rama|Mechaber),? (.+)", t)
    if m and not talmud and m[1] in SA: return _fin('Shulchan Arukh, ' + SA[m[1]], X, Y)
    m = re.fullmatch(r"Tur,? (.+)", t)
    if m and not talmud and m[1] in SA: return _fin('Tur, ' + SA[m[1]], X, Y)
    # ---- Tanya
    m = re.fullmatch(r"Tanya(?:,? (?:Likkutei Amarim|Part I))?", t)
    if m and not talmud and len(X) == 1: return _fin('Tanya, Part I; Likkutei Amarim', X, Y)
    m = re.fullmatch(r"(?:Tanya,? )?(Iggeres HaKodesh|Iggeres HaTeshuvah|Shaar HaYichud VehaEmunah|Kuntres Acharon)", t)
    if m and not talmud:
        part = {'Iggeres HaKodesh':'Part IV; Iggeret HaKodesh','Iggeres HaTeshuvah':'Part III; Iggeret HaTeshuvah','Shaar HaYichud VehaEmunah':'Part II; Shaar HaYichud VehaEmunah','Kuntres Acharon':'Part V; Kuntres Acharon'}[m[1]]
        return _fin('Tanya, ' + part, X, Y)
    if t in ('Nefesh HaChaim', 'Nefesh HaChayim') and len(X) >= 2 and X[0] in NEFESH:
        return _fin('Nefesh HaChayim, ' + NEFESH[X[0]], X[1:], Y[1:] if Y else None)
    m = re.fullmatch(r"(?:Maharal,? )?(?:Nesivos Olam|Netivot Olam)?,? ?(?:Nesiv|Netiv) (.+)", t)
    if m and not talmud:
        n = NESIV.get(norm(m[1]))
        return (mkref('Netivot Olam, Netiv ' + n, X, Y), 'live') if n else (None, 'nesiv-unknown:' + m[1])
    m = re.fullmatch(r"Be'er HaGolah,? Be'er", t)
    if m and not talmud: return (mkref("Be'er HaGolah, Well " + X[0], X[1:], None), 'ok' if any(r.startswith("Be'er HaGolah, Well " + X[0]) for r in SEGREFS) else 'live')
    m = re.fullmatch(r"(?:Ohr Chadash|Or Chadash)(?:,? Esther)?", t)
    if m: return (None, 'not-on-sefaria:Or Chadash')
    # ---- Torah commentaries / Talmud commentaries
    m = re.fullmatch(r"(Rashi|Rashbam|Rosh|Meiri|Ramban|Ibn Ezra|Sforno|Ohr HaChaim|Or HaChaim|Kli Yakar|Radak|Metzudas David|Metzudat David|Malbim|Tosafos|Tosafot|Maharsha|Ran|Ritva|Rashba|Rabbeinu Yonah|Bartenura|Rambam|Tiferes Yisrael)(?:,? Chiddushei Aggados)?(?: on|,) (?:the )?(.+)", t)
    if m:
        c, b = m[1], m[2]
        if c == 'Ran' and b.startswith('Rif, '): return (None, 'ran-on-rif')
        if talmud and b in MAS: return _fin(COMM[c] + ' ' + MAS[b], X, Y)
        if c == 'Rosh' and not talmud and b in MAS: return (mkref('Rosh on ' + MAS[b], X, Y), 'live')
        if not talmud and b in TANACH: return _fin(COMM[c] + ' ' + TANACH[b], X, Y)
        mm = re.fullmatch(r'Mishnah,? (.+)', b)
        if mm and not talmud:
            nm = MAS.get(mm[1]) or MISH_EXTRA.get(mm[1])
            if nm == 'Avot' or mm[1] in ('Avos','Avot'): nm = 'Pirkei Avot'
            elif nm: nm = 'Mishnah ' + nm
            if nm: return _fin(COMM[c] + ' ' + nm, X, Y)
        if not talmud and b in ('Avos', 'Avot', 'Pirkei Avot'): return _fin(COMM[c] + ' Pirkei Avot', X, Y)
    m = re.fullmatch(r"(?:Targum )?Onkelos,? (?:on )?(.+)", t)
    if m and not talmud and m[1] in TANACH: return _fin('Onkelos ' + TANACH[m[1]], X, Y)
    # ---- Rav Tzadok and other titled works
    return rt_resolve(t, X, Y, talmud)

def _fin(title, X, Y):
    if title in ('Mishnah Berurah', 'Sefer HaChinukh', 'Sefer Chasidim', 'Tractate Semachot', 'Seder Olam Rabbah', 'Mekhilta DeRabbi Shimon Ben Yochai'): return (mkref(title, X, Y), 'live')
    st = check(title, X, Y)
    if st == 'bad' and len(X) > 1 and not title.split(' ')[0] in ('Genesis',) and title not in set(TANACH.values()) and check(title, X[:-1], None) == 'ok' and not re.fullmatch(r'\d+[ab]', X[0]):
        return (mkref(title, X[:-1]), 'ok-section')
    if st == 'bad':
        # a segment that is out of range: fall back to the section if the section exists
        return (None, 'bad-address')
    return (mkref(title, X, Y), st)

def rt_resolve(t, X, Y, talmud):
    if talmud: return (None, 'unknown-title-daf')
    m = re.fullmatch(r"(?:Pri Tzaddik|Peri Tzadik|Pri Tzadik),? (.+)", t)
    if m:
        n = m[1]; n = re.sub(r'^(?:Parshas|Parashas) (?!Zachor|Shekalim|Parah|HaChodesh)', '', n)
        P = PT_EXTRA.get(n) or PARSHA.get(n)
        if P == 'Vayeilech': P = 'Vayeilech and Shabbat Shuvah'
        if P: return _rt('Peri Tzadik', [P], X, Y)
        return (None, 'pt-node-unknown:' + n)
    if t in ('Amalah shel Torah', 'Kuntres Amalah shel Torah'): return _rt('Peri Tzadik', ['Kuntres Amalah shel Torah'], X, Y)
    m = re.fullmatch(r"Sha'ar HaEmunah(?: VeYesod HaChasidut)?,? (?:the )?(Entrance to the Gate|Introduction to Beis Yaakov|Introduction to Beit Yaakov)", t)
    if m and len(X) == 1:
        k = {'Entrance to the Gate': 'Entrance to the Gate of Beit Yaakov'}.get(m[1], 'Introduction to Beit Yaakov')
        return _kvref("Sha'ar HaEmunah VeYesod HaChasidut", k + ' ' + X[0]) or (None, 'kisvei-missing')
    if t in ('Kedushas HaShabbos', 'Kedushas Shabbos'): return _rt('Peri Tzadik', ['Sefer Kedushat Shabbat'], X, Y)
    m = re.fullmatch(r"Kometz HaMinchah(?:,? (?:part |Part |Vol\. )?(I|II|1|2))?", t)
    if m:
        if m[1]: return _rt('Kometz HaMinchah', [], [ROMAN[m[1]]] + X, ([ROMAN[m[1]]] + Y) if Y else None)
        if len(X) >= 2: return _rt('Kometz HaMinchah', [], X, Y)
        return (None, 'kometz-no-part')
    m = re.fullmatch(r"(?:Ohr Zarua LaTzaddik|Ohr Zarua LaTzadik|Or Zarua LaTzaddik),? (.+)", t)
    if m: return _rt('Ohr Zarua LaTzadik', [{'Egyptian Exile':'The Egyptian Exile','Large Aleph Small Aleph':'Large Aleph; Small Aleph','Large Beis Small Beis':'Large Beth; Small Beth','Large Beth Small Beth':'Large Beth; Small Beth'}.get(m[1], m[1])], X, Y)
    m = re.fullmatch(r"Dover Tzedek,? (.+)", t)
    if m:
        n = m[1]
        D = {'Miscellany':['Miscellany'],'Likkutim':['Miscellany'],'Kuntres Ner HaMitzvos':['Kuntres Ner HaMitzvot'],'Ner HaMitzvos':['Kuntres Ner HaMitzvot'],
             'Kuntres Dover Tzedek, Eruvin':['Kuntres Dover Tzedek','Eruvin'],'Kuntres Dover Tzedek, Berakhot':['Kuntres Dover Tzedek','Berakhot'],
             'Kuntres Dover Tzedek, Berachos':['Kuntres Dover Tzedek','Berakhot'],'Berachos':['Kuntres Dover Tzedek','Berakhot'],'Berakhot':['Kuntres Dover Tzedek','Berakhot'],'Eruvin':['Kuntres Dover Tzedek','Eruvin'],'Mishlei Commentary':['Mishlei Commentary']}.get(n)
        if D: return _rt('Dover Tzedek', D, X, Y)
        return (None, 'dover-node-unknown:' + n)
    m = re.fullmatch(r"(?:Likkutei Maamarim|Likutei Ma'amarim|Likkutei Ma'amarim),? (.+)", t)
    if m:
        n = m[1].lower()
        D = 'Compositions on the Festivals' if ('festival' in n) else 'On Shimshon' if ('samson' in n or 'shimshon' in n) else 'On Book of Joshua' if ('joshua' in n or 'yehoshua' in n) else 'Upon Completion of Talmud' if ('completion' in n or 'completing' in n or 'siyum' in n) else None
        if D: return _rt('Likkutei Maamarim', [D], X, Y)
    m = re.fullmatch(r"(?:Beis Yaakov|Beit Yaakov)(?:,? (?:Bereishis|Shemos|Vayikra|Bamidbar|Devarim))?,? (.+)", t)
    if m and PARSHA.get(m[1]) in ('Bereshit','Noach','Lech Lecha','Vayera','Chayei Sara','Toldot','Vayetzei','Vayishlach','Vayeshev','Miketz','Vayigash','Vayechi') and not re.match(r"(?:Beis|Beit) Yaakov,? (?:Shemos|Vayikra|Bamidbar|Devarim|Moadim)", t):
        return (mkref('Beit Yaakov on Torah, ' + PARSHA[m[1]], X, Y), 'live')
    if t in ('Likkutei Maamarim', "Likutei Ma'amarim") and X and X[0].isdigit() and int(X[0]) <= 16: return _rt('Likkutei Maamarim', ['Compositions on the Festivals'], X, Y)
    if t in ('Inyan Shimshon',): return _rt('Likkutei Maamarim', ['On Shimshon'], X, Y)
    # Tiferes Yosef (on Sefaria; checked against the full export held in the repository)
    m = re.fullmatch(r"(?:Tiferes Yosef|Tiferet Yosef),? (?:the )?(.+)", t)
    if m:
        n = m[1]; mm = re.fullmatch(r"Talmud Anthology,? (.+)", n)
        if mm:
            node = ['Talmud Anthology', MAS.get(norm(mm[1])) or MAS.get(mm[1]) or mm[1]]
        else:
            node = [TY_NODE.get(norm(n)) or PARSHA.get(norm(n)) or n]
        r = ty_ok(node, X)
        if r: return (mkref('Tiferet Yosef, ' + ', '.join(node), X, Y), 'ok')
        return (None, 'tiferes-yosef-bad:' + n)
    # Akiva library works that Sefaria lacks: link to the Kisvei Rav Tzadok reader (with its Mafteach connections)
    kv = kisvei(t, X)
    if kv: return kv
    m = re.fullmatch(r"Sod Yesharim,? (?:the )?(.+)", t)
    if m and m[1] in SOD: return _rt('Sod Yesharim', [SOD[m[1]]], X, Y)
    m = re.fullmatch(r"(?:Sichas Malachei HaShareis|Sichas Malachei HaShares|Sichat Malakhei HaSharet)", t)
    if m: return _rt('Sichat Malakhei HaSharet', [''], X, Y)
    m = re.fullmatch(r"(?:Sichas Malachei HaShareis|Sichas Malachei HaShares|Sichat Malakhei HaSharet),? (?:[Ff]rom )?(?:the )?(Yerushalmi|Tanchuma|Zohar)", t)
    if m: return _rt('Sichat Malakhei HaSharet', ['From ' + m[1]], X, Y)

    G = {'Kedushas Levi, Shemos, Bo':'Kedushat Levi, Exodus, Bo','Kedushat Levi, Exodus, Tetzaveh':'Kedushat Levi, Exodus, Tetzaveh',
         'Toldos Yaakov Yosef, Ki Seitzei':'Toldot Yaakov Yosef, Ki Teitzei','Likkutei Torah of the Baal HaTanya, Tzav':'Likkutei Torah, Tzav',
         'Yismach Moshe, Vayechi':'Yismach Moshe, Vayechi','Kesser Shem Tov':'Keter Shem Tov','Sefer Chasidim':'Sefer Chasidim'}
    for k, v in G.items():
        if t.endswith(k): return (mkref(v, X, Y), 'live')
    if t in MID:
        T = MID[t]
        if T in RTX: return _rt(T, [], X, Y)
        return _fin(T, X, Y)
    return (None, 'unknown-title:' + t)

def _rt(T, nodes, X, Y):
    st = check(None, X, Y, nodes=[n for n in nodes if n != ''] if nodes != [''] else [''], rt=T)
    title = T + (', ' + ', '.join(n for n in nodes if n) if any(nodes) else '')
    if st == 'bad' and len(X) > 1 and check(None, X[:-1], None, nodes=[n for n in nodes if n != ''] if nodes != [''] else [''], rt=T) == 'ok':
        return (mkref(title, X[:-1]), 'ok-section')
    if st == 'bad': return (None, 'bad-address')
    return (mkref(title, X, Y), st)

for _d in (TANACH, MAS, MISH_EXTRA, MID, RAMBAM, SA, PARSHA, PT_EXTRA, SOD, MECH, COMM):
    for _k in list(_d): _d[norm(_k)] = _d[_k]
NESIV = {'HaAvodah':"Ha'Avodah",'HaTeshuvah':'Hatshuva','HaTorah':'Hatorah','HaPerishus':'Haprishut','HaAnavah':'Haanava','HaTzedek':'Hatzedek','Ahavas Hashem':'Ahavat Hashem',
 'Koach HaYetzer':'Koach Hayeitzer','HaLashon':'Halashon',"Ahavas Re'a":'Ahavat Reia','Ahavas Rei’a':'Ahavat Reia','HaYissurin':'Hayisurin','HaTzeniyus':'Hatzniut','HaTzenius':'Hatzniut',
 'HaShalom':'Hashalom','Yiras Hashem':'Yirat Hashem','HaBushah':'Habusha','HaBitachon':'Habitachon',"HaKa'as":'Hakaas','HaTochacha':'Hatochacha','HaTochachah':'Hatochacha',
 'HaEmes':'Haemet','HaEmunah':'Haemuna','HaDin':'Hadin','HaShtikah':'Hashtika','HaTemimus':'Hatmimut','HaTzedakah':'Hatzdaka','HaZerizus':'Hazrizut','HaNedivus':'Hanedivut',
 'Sheim Tov':'Sheim Tov','Shem Tov':'Sheim Tov','Lev Tov':'Lev Tov','Ayin Tov':'Ayin Tov','HaOsher':'Haosher','HaLeitzanus':'Haleitzanut','Derech Eretz':'Derech Eretz','Gemilus Chasadim':'Gmilut Chasadim'}
ZD = json.load(open('/tmp/claude-0/links/zh/zdaf.json'))
def zohar_parsha(vol, daf):
    """Parsha of a Zohar amud from the running heads of the Matok MiDvash print: the nearest observed amud
    before and after must both show one and the same parsha (12 amudim at most each way)."""
    v = ROMAN.get(vol, vol); a = daf_index(daf)
    if a is None: return None
    obs = {int(k.split(':')[1]): p for k, p in ZD.items() if k.startswith(v + ':')}
    b = next((obs[i] for i in range(a, a - 13, -1) if i in obs), None)
    c = next((obs[i] for i in range(a, a + 13) if i in obs), None)
    if not b or not c or len(b) != 1 or len(c) != 1 or b[0] != c[0]: return None
    return b[0]
import collections

TYX = json.load(open('/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/held/Tiferet_Yosef.json'))['text']
TY_NODE = {'Rosh HaShanah':'Rosh Hashanah','Rosh Hashanah':'Rosh Hashanah','Shemini Atzeres':'Shemini Atzeret','Simchas Torah':'Simchat Torah','Sukkos':'Sukkot',
 'Seventh Day of Pesach':'The Seventh Day of Pesach','Eighth Day of Pesach':'The Eighth Day of Pesach','Shavuos':'Shavuot','Pesach':'Pesach','Purim':'Purim',
 'Hoshana Rabbah':'Hoshana Rabba','Hoshana Rabba':'Hoshana Rabba','Shabbos HaGadol':'Shabbat HaGadol','Erev Yom Kippur':'Erev Yom Kippur'}
def ty_ok(node, X):
    t = TYX
    for n in node:
        if not isinstance(t, dict) or n not in t: return False
        t = t[n]
    for a in X:
        if not a.isdigit() or not isinstance(t, list): return False
        i = int(a) - 1
        if i < 0 or i >= len(t) or not t[i]: return False
        t = t[i]
    return True

# ---- Kisvei Rav Tzadok reader (books Sefaria does not carry), validated against the repository's edition sources
import gzip as _gz
def _keys(path):
    j = json.load(open(path)); s = j.get('sections')
    if s is None and j.get('sectionsFiles'):
        s = [x for p in j['sectionsFiles'] for x in json.loads(_gz.decompress(open('/home/claude/akiva-publishing-kisvei-rav-tzadok/' + p, 'rb').read()))]
    out = set()
    for x in s or []:
        k = x.get('key') or (str(x['n']) if x.get('n') is not None else None)
        if k: out.add(k)
    return j['title'], out
_SRC = '/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
KV = {}
for f in ['Sha_ar_HaEmunah_VeYesod_HaChasidut','Beit_Yaakov_Shemos','Beit_Yaakov_Vayikra','Beit_Yaakov_Bamidbar','Beit_Yaakov_Devarim','Beit_Yaakov_Moadim','Torat_Emet','Sefer_HaZikhronot','Otzar_HaMelekh','Imrei_Emet']:
    try: T, K = _keys(_SRC + f + '.json'); KV[T] = K
    except Exception as e: pass
BY_VOL = {'Shemos':'Beit Yaakov, Shemos','Vayikra':'Beit Yaakov, Vayikra','Bamidbar':'Beit Yaakov, Bamidbar','Devarim':'Beit Yaakov, Devarim','Moadim':'Beit Yaakov, Moadim'}
def _kvref(T, key):
    if T in KV and key in KV[T]:
        return ('KV:' + T + (' ' + key if T == 'Sefer HaZikhronot' else ', ' + key), 'kisvei')
    return None
def kisvei(t, X):
    if len(X) != 1 or not X[0].isdigit(): 
        if not (len(X) == 2 and all(x.isdigit() for x in X)): return None
    a = X[0]
    m = re.fullmatch(r"(?:Beis Yaakov|Beit Yaakov),? (Shemos|Vayikra|Bamidbar|Devarim|Moadim),? (?:Parshas )?(.+)", t)
    if m:
        T = BY_VOL[m[1]]
        for k in (m[2], m[2].replace("'", "’")):
            r = _kvref(T, k + ' ' + a)
            if r: return r
    if t in ('Sefer HaZichronos', 'Sefer HaZikhronot'): return _kvref('Sefer HaZikhronot', a)
    m = re.fullmatch(r"(?:Toras Emes|Torat Emet),? (.+)", t)
    if m:
        for k in (m[1], 'Parshas ' + m[1]):
            r = _kvref('Torat Emet', k + ' ' + a)
            if r: return r
    m = re.fullmatch(r"(?:Otzar HaMelech|Otzar HaMelekh),? (.+)", t)
    if m: return _kvref('Otzar HaMelekh', m[1] + ' ' + a)
    return None
