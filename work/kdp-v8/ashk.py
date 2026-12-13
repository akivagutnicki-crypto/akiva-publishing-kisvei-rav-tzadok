"""House spellings in notes (Ashkenazi forms). usage: ashk.py in.docx out.docx"""
import sys, re, zipfile
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
M = [('Song of Songs','Shir HaShirim'),('Bereshit Rabbah','Bereishis Rabbah'),('Shemot Rabbah','Shemos Rabbah'),('Peri Tzadik','Pri Tzaddik'),('Jerusalem Talmud','Yerushalmi'),
 ('Genesis','Bereishis'),('Exodus','Shemos'),('Leviticus','Vayikra'),('Numbers','Bamidbar'),('Deuteronomy','Devarim'),('Psalms','Tehillim'),('Psalm','Tehillim'),('Proverbs','Mishlei'),
 ('Ecclesiastes','Koheles'),('Isaiah','Yeshayah'),('Jeremiah','Yirmeyah'),('Ezekiel','Yechezkel'),('Job','Iyov'),('Lamentations','Eichah'),('Joshua','Yehoshua'),('Judges','Shoftim'),
 ('I Samuel','Shmuel I'),('II Samuel','Shmuel II'),('I Kings','Melachim I'),('II Kings','Melachim II'),('I Chronicles','Divrei HaYamim I'),('II Chronicles','Divrei HaYamim II'),
 ('Hosea','Hoshea'),('Zechariah','Zechariah'),('Malachi','Malachi'),('Micah','Michah'),('Habakkuk','Chavakuk'),('Obadiah','Ovadiah'),
 ('Shabbat','Shabbos'),('Berakhot','Berachos'),('Menachot','Menachos'),('Ketubot','Kesubos'),('Taanit','Taanis'),('Yevamot','Yevamos'),('Makkot','Makkos'),('Shevuot','Shevuos'),
 ('Bava Batra','Bava Basra'),('Tosafot','Tosafos'),('Bekhorot','Bechoros'),('Hilkhot','Hilchos'),('Sefat Emet','Sefas Emes'),('Beit Yaakov','Beis Yaakov'),('Kedushat','Kedushas'),
 ('Gevurot','Gevuros'),('Toldot','Toldos'),("Beha'alotcha",'Beha’aloscha'),('Yitro','Yisro'),('Bereshit','Bereishis'),('Shemot','Shemos'),('Vaera','Va’eira'),('Machashavos','Machshavos'),
 ('Tehilim','Tehillim'),('Yeshayahu','Yeshayah'),('Yirmiyahu','Yirmeyah'),('Chullin','Chullin'),('Sukkot','Sukkos'),('Megilla ','Megillah '),('Kiddushin','Kiddushin'),('Pesachim','Pesachim'),
 ('Sotah','Sotah'),('Eruvin','Eruvin'),('Niddah','Niddah'),('Horayot','Horayos'),('Keritot','Kerisus'),('Bechorot','Bechoros'),('Shekalim','Shekalim'),('Avot','Avos'),('Teshuvah','Teshuvah'),
 ('Halakhah','Halachah'),('Chasidut','Chassidus'),('Et HaOchel','Eis HaOchel'),('Tikkunei Zohar 27a','Tikkunei Zohar 27a')]
src, dst = sys.argv[1:3]
z = zipfile.ZipFile(src); fn = etree.fromstring(z.read('word/footnotes.xml')); n = 0
for t in fn.iter(q('t')):
    s = t.text or ''
    for a, b in M:
        if a != b and a in s: s2 = re.sub(r'\b' + re.escape(a) + r'\b', b, s); n += s2 != s; s = s2
    t.text = s
out = zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED)
for it in z.infolist():
    d = z.read(it.filename)
    if it.filename == 'word/footnotes.xml': d = etree.tostring(fn, xml_declaration=True, encoding='UTF-8', standalone=True)
    out.writestr(it, d)
out.close(); print('respelled runs', n)
