"""NOTE: Likkutei Maamarim Volume I is BURGUNDY (like Tzidkas HaTzaddik Vol I): build lm1 with the red-art script (fix/cover2.py). Only Volume II is blue.
KDP covers in the Tzidkas HaTzaddik house design (arch artwork, cream type), paperback and hardcover.
usage: cover2.py <book> <pages> <out_dir>
paperback: W = 14 + 0.25 + pages*0.0025, H = 10.25
hardcover: board = 7 + 5mm, wrap = 15mm, spine = pages*0.0025 + 0.189, W = 2*board + 2*wrap + spine, H = 11.417
"""
import sys
from PIL import Image, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

F = '/tmp/claude-0/sp-vendor/node_modules/@expo-google-fonts/'
for n, p in [('Gar', 'eb-garamond/400Regular/EBGaramond_400Regular.ttf'), ('GarI', 'eb-garamond/400Regular_Italic/EBGaramond_400Regular_Italic.ttf'),
             ('GarM', 'eb-garamond/500Medium/EBGaramond_500Medium.ttf'), ('Heb', 'frank-ruhl-libre/500Medium/FrankRuhlLibre_500Medium.ttf'),
             ('HebB', 'frank-ruhl-libre/700Bold/FrankRuhlLibre_700Bold.ttf')]:
    pdfmetrics.registerFont(TTFont(n, F + p))
CREAM = (0.94, 0.89, 0.81); BODY = (0.88, 0.84, 0.78); MUTED = (0.74, 0.60, 0.42); LINE = (0.72, 0.58, 0.40)
ART = '/tmp/claude-0/cvb/'; LOGO = '/tmp/claude-0/fix/cov/yk-001.png'; I = 72

BOOKS = {
 'yk': dict(
  he=['ישראל קדושים', 'שיחת מלאכי השרת', 'שיחת שדים', 'וקונטרס עת האוכל'], he_size=36,
  en=['Yisrael Kedoshim', 'Sichas Malachei HaShareis', 'Sichas Sheidim', 'and Kuntres Eis HaOchel'], en_size=21,
  bottom=('FOUR WORKS', 'Yisrael Kedoshim · Sichos · Eis HaOchel'),
  back_he='ישראל קדושים', back_en='Yisrael Kedoshim', back_caps='WITH SICHAS MALACHEI HASHAREIS · SICHAS SHEIDIM · EIS HAOCHEL',
  tagline='Holiness, the hidden worlds, and the sanctity of the table',
  spine_he='ישראל קדושים', spine_en='YISRAEL KEDOSHIM · SICHOS · EIS HAOCHEL',
  body=['Yisrael Kedoshim brings Rabbi Tzadok HaKohen of Lublin’s teaching on the holiness of the Jewish people to the searching reader. Rav Tzadok traces that holiness to its roots: the covenant, the mitzvos, the sanctifying of what is permitted, and Shabbos, the first holiness named in the Torah. Holiness, he teaches, is not a retreat from life but the presence of Hashem within it, and it remains part of every Jew even when it lies hidden.',
        'Sichas Malachei HaShareis and Sichas Sheidim gather the teachings of Chazal on angels and demons and show what they reveal about a person’s own avodah. Kuntres Eis HaOchel brings that avodah to the table, where eating, blessing, fasting and the matzah of Pesach become a service of Hashem.',
        'The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed scholarly footnotes identify classic sources and offer relevant parallels from Rav Tzadok’s other writings and the Ishbitz–Radzin tradition.']),
 'mc': dict(
  he=['מחשבות חרוץ', 'ופוקד עקרים'], he_size=50,
  en=['Machshavos Charutz', 'and Poked Akarim'], en_size=27,
  bottom=('TWO WORKS', 'Machshavos Charutz · Poked Akarim'),
  back_he='מחשבות חרוץ ופוקד עקרים', back_en='Machshavos Charutz and Poked Akarim', back_caps='AN INTERLINEAR TRANSLATION',
  tagline='Thought, prayer, and the hidden roots of the Torah’s stories',
  spine_he='מחשבות חרוץ ופוקד עקרים', spine_en='MACHSHAVOS CHARUTZ · POKED AKARIM',
  body=['Machshavos Charutz, “the thoughts of the diligent,” brings Rabbi Tzadok HaKohen of Lublin’s insight into the life of the mind to the searching reader. Rav Tzadok explores emunah and free will, the place of a person’s thoughts within Divine providence, the bond between the Written and the Oral Torah, and the inner meaning of Purim.',
        'Poked Akarim turns to the Torah’s accounts of Sarah, Rachel and Channah, whose prayers were answered after long years of waiting. Through their stories, and through Shimshon’s mission, Rav Tzadok explores Divine remembrance, the power of tefillah, and how each generation’s hidden strengths come to light.',
        'The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed scholarly footnotes identify classic sources and offer relevant parallels from Rav Tzadok’s other writings and the Ishbitz–Radzin tradition.']),
 'ds': dict(
  he=['דברי סופרים', 'וספר הזכרונות', 'הקצר והארוך'], he_size=40,
  en=['Divrei Soferim', 'and Sefer HaZichronos', 'HaKatzar and HaAruch'], en_size=24,
  bottom=('THREE WORKS', 'Divrei Soferim · Sefer HaZichronos'),
  back_he='דברי סופרים וספר הזכרונות', back_en='Divrei Soferim and Sefer HaZichronos', back_caps='HAKATZAR AND HAARUCH · AN INTERLINEAR TRANSLATION',
  tagline='The work of the heart, and a book of remembrance for the mitzvos',
  spine_he='דברי סופרים · ספר הזכרונות', spine_en='DIVREI SOFERIM · SEFER HAZICHRONOS',
  body=['Divrei Soferim brings Rabbi Tzadok HaKohen of Lublin’s shorter teachings on avodas Hashem to the searching reader. In concentrated passages Rav Tzadok explores tefillah and bitachon, the power of Torah, the struggle with the yetzer hara, and a person’s responsibility for his own deeds.',
        'Sefer HaZichronos appears here in both of its forms. HaKatzar opens with the mitzvah of knowing Hashem and His unity. HaAruch follows the order of the Torah through the mitzvos: be fruitful and multiply, bris milah, the sanctification of the new month with the laws of the calendar, the Korban Pesach, emunah, and teshuvah.',
        'The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed scholarly footnotes identify classic sources and offer relevant parallels from Rav Tzadok’s other writings and the Ishbitz–Radzin tradition.']),
 'lm1': dict(
  he=['ליקוטי מאמרים'], he_size=60, en=['Likkutei Maamarim'], en_size=32,
  bottom=('VOLUME I', 'Yehoshua, the Moadim, and Adar, Part One'),
  back_he='ליקוטי מאמרים', back_en='Likkutei Maamarim', back_caps='VOLUME I · YEHOSHUA, THE MOADIM, AND ADAR, PART ONE',
  tagline='Torah, the seasons of the year, and the inner life of Israel',
  spine_he='ליקוטי מאמרים', spine_en='LIKKUTEI MAAMARIM · VOLUME I',
  body=['Likkutei Maamarim brings Rabbi Tzadok HaKohen of Lublin’s collected essays to the searching reader. Volume I opens with Sefer Yehoshua and the bond between Torah and Eretz Yisrael, the questions of the Seder night, the months of the year, challah and terumah, and the hidden light of Purim.',
        'Rav Tzadok writes of Shabbos as the sign between Hashem and Israel and a foretaste of the World to Come, the fifty gates of understanding, Sefer Yetzirah and Maaseh Bereishis, the three Shabbos meals, Rosh Hashanah, Yom Kippur and Chanukah, and begins his discourses on the two Adars.',
        'The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed scholarly footnotes identify classic sources and offer relevant parallels from Rav Tzadok’s other writings and the Ishbitz–Radzin tradition.']),
 'lm2': dict(
  he=['ליקוטי מאמרים'], he_size=60, en=['Likkutei Maamarim'], en_size=32,
  bottom=('VOLUME II', 'Adar, Part Two · Shimshon · Siyum HaShas · Bar Mitzvah'),
  back_he='ליקוטי מאמרים', back_en='Likkutei Maamarim', back_caps='VOLUME II · ADAR, PART TWO · SHIMSHON · SIYUM HASHAS',
  tagline='Adar and redemption, Shimshon, and the completion of the Talmud',
  spine_he='ליקוטי מאמרים', spine_en='LIKKUTEI MAAMARIM · VOLUME II',
  body=['Volume II continues Rabbi Tzadok HaKohen of Lublin’s discourses on the two Adars: the half-shekel, Moshe’s birth and death in Adar, Mordechai and Esther, the fall of Haman and the defeat of Amalek, and the hidden roots of Israel’s deliverance.',
        'Rav Tzadok then turns to Shimshon as the soul of redemption, the vessels of Igulim and Yosher, Sukkos and Shemini Atzeres, and Yosef’s dreams. The volume closes with his discourse on the completion of the Talmud and the Oral Torah, and his Bar Mitzvah discourse.',
        'The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed scholarly footnotes identify classic sources and offer relevant parallels from Rav Tzadok’s other writings and the Ishbitz–Radzin tradition.']),
}

def heb(s): return s[::-1]

def panel_art(name):
    im = Image.open(ART + f'art_{name}.png'); w, h = im.size
    im = im.crop((int(w * 0.025), int(h * 0.025), int(w * 0.975), int(h * 0.975)))   # drop stray edge ornament
    return im.resize((int(im.width * 1.2), int(im.height * 1.2)), Image.LANCZOS)        # keep >300 ppi on the hardcover

def place(c, im, cx, W_in, H_in, clip):
    """Draw art scaled to the full height, centred at cx (points), clipped to clip=(x0,x1) in points."""
    a = 7.125 / 10.25                                            # the art's display proportion (width / height)
    # cover the whole panel out to the bleed / wrap edge: never leave the outer edge of the sheet without art
    disp_w = max(H_in * a * I, 2 * max(cx - clip[0], clip[1] - cx)); disp_h = disp_w / a
    c.saveState(); p = c.beginPath(); p.rect(clip[0], 0, clip[1] - clip[0], H_in * I); c.clipPath(p, stroke=0, fill=0)
    c.drawImage(ImageReader(im), cx - disp_w / 2, (H_in * I - disp_h) / 2, disp_w, disp_h); c.restoreState()

def tracked(c, font, size, text, x, y, track, color, align='c'):
    c.setFont(font, size); c.setFillColorRGB(*color)
    ws = [pdfmetrics.stringWidth(ch, font, size) for ch in text]; tot = sum(ws) + track * size * (len(text) - 1)
    xx = x - tot / 2 if align == 'c' else x
    for ch, wd in zip(text, ws): c.drawString(xx, y, ch); xx += wd + track * size
    return tot

def divider(c, cx, y, half):
    c.setStrokeColorRGB(*LINE); c.setLineWidth(0.7); c.line(cx - half, y, cx - 5, y); c.line(cx + 5, y, cx + half, y)
    c.setFillColorRGB(*LINE); c.circle(cx, y, 1.6, stroke=0, fill=1)

def para(c, text, x, y, width, font, size, lead, color):
    words = text.split(); line = []; c.setFont(font, size); c.setFillColorRGB(*color)
    for w in words:
        if line and pdfmetrics.stringWidth(' '.join(line + [w]), font, size) > width:
            c.drawString(x, y, ' '.join(line)); y -= lead; line = [w]
        else: line.append(w)
    if line: c.drawString(x, y, ' '.join(line)); y -= lead
    return y

def build(book, pages, kind, out):
    B = BOOKS[book]
    if kind == 'paperback':
        spine = pages * 0.0025; W = 14.25 + spine; H = 10.25; bleed = 0.125
        back_x = (0, bleed + 7); front_x = (bleed + 7 + spine, W)
        back_trim = (bleed, bleed + 7); front_trim = (front_x[0], front_x[0] + 7); vtrim = (bleed, H - bleed); hinge = 0
    else:
        board = 7 + 5 / 25.4; wrap = 15 / 25.4; spine = pages * 0.0025 + 0.189; W = 2 * board + 2 * wrap + spine; H = 11.417
        back_x = (0, wrap + board); front_x = (wrap + board + spine, W)
        back_trim = (wrap, wrap + board); front_trim = (front_x[0], front_x[0] + board); m = wrap; vtrim = (m, H - m); hinge = 0.394
    c = canvas.Canvas(out, pagesize=(W * I, H * I), initialFontName='Gar', initialFontSize=10)
    c.setTitle(f"{' '.join(B['en'])} — {kind.title()} Cover"); c.setAuthor('Akiva Publishing')
    # art: back and front panels centred on their boards, a clean texture across the spine
    place(c, panel_art('back'), (back_trim[0] + back_trim[1]) / 2 * I, W, H, (back_x[0] * I, back_x[1] * I))
    place(c, panel_art('front'), (front_trim[0] + front_trim[1]) / 2 * I, W, H, (front_x[0] * I, front_x[1] * I))
    edge = Image.open(ART + 'art_backedge.png').filter(ImageFilter.GaussianBlur(3)); edge = edge.resize((int((front_x[0] - back_x[1]) * 320), int(H * 320)), Image.LANCZOS)
    c.drawImage(ImageReader(edge), back_x[1] * I, 0, (front_x[0] - back_x[1]) * I, H * I)
    T = vtrim[1] * I; Ht = (vtrim[1] - vtrim[0]) * I; yat = lambda f: T - f * Ht
    # ---------- front (Tzidkas HaTzaddik layout) ----------
    fc = (front_trim[0] + front_trim[1]) / 2 * I
    tracked(c, 'GarM', 9, 'KISVEI RAV TZADOK', fc, yat(0.072), 0.16, MUTED)
    n = len(B['he']); hs = B['he_size']; y = yat(0.165)
    for line in B['he']:
        c.setFont('HebB', hs); c.setFillColorRGB(*CREAM); c.drawCentredString(fc, y, heb(line)); y -= hs * 1.12
    y -= 6; es = B['en_size']
    for line in B['en']:
        c.setFont('Gar', es); c.setFillColorRGB(*CREAM); c.drawCentredString(fc, y, line); y -= es * 1.16
    y -= 8
    c.setFont('GarI', 15); c.setFillColorRGB(*CREAM); c.drawCentredString(fc, y, 'An Interlinear Translation'); y -= 19
    c.drawCentredString(fc, y, 'with Annotated Footnotes'); y -= 22
    divider(c, fc, y, 55); y -= 26
    tracked(c, 'Gar', 11.5, 'RABBI TZADOK HAKOHEN OF LUBLIN', fc, y, 0.06, CREAM)
    tracked(c, 'Gar', 22, B['bottom'][0], fc, yat(0.755), 0.2, CREAM)
    c.setFont('GarI', 13); c.setFillColorRGB(*CREAM); c.drawCentredString(fc, yat(0.795), B['bottom'][1])
    # ---------- back ----------
    bc = (back_trim[0] + back_trim[1]) / 2 * I
    tracked(c, 'GarM', 8.5, 'KISVEI RAV TZADOK', bc, yat(0.06), 0.16, MUTED)
    c.setFont('HebB', 30 if len(B['back_he']) < 16 else 25); c.setFillColorRGB(*CREAM); c.drawCentredString(bc, yat(0.12), heb(B['back_he']))
    c.setFont('Gar', 19 if len(B['back_en']) < 22 else 17); c.drawCentredString(bc, yat(0.16), B['back_en'])
    tracked(c, 'Gar', 8, B['back_caps'], bc, yat(0.186), 0.08, MUTED)
    divider(c, bc, yat(0.21), 55)
    c.setFont('GarI', 14); c.setFillColorRGB(*CREAM); c.drawCentredString(bc, yat(0.25), B['tagline'])
    left = (back_trim[0] + 0.78) * I; width = (back_trim[1] - back_trim[0] - hinge - 1.56) * I
    y = yat(0.305)
    for p in B['body']: y = para(c, p, left, y, width, 'Gar', 11.3, 15.4, BODY) - 9
    c.setFont('GarI', 9); c.setFillColorRGB(*BODY)
    c.drawString(left, yat(0.855), 'Hebrew original · Interlinear English'); c.drawString(left, yat(0.871), 'Annotated source notes and cross-references')
    tracked(c, 'Gar', 9, 'AKIVA PUBLISHING', left, yat(0.906), 0.2, MUTED, 'l')
    c.setFont('GarI', 9); c.setFillColorRGB(*BODY); c.drawString(left, yat(0.923), 'Kisvei Rav Tzadok')
    # ---------- spine ----------
    sx0, sx1 = back_x[1] * I, front_x[0] * I; scx = (sx0 + sx1) / 2; sw = sx1 - sx0
    top_s, bot_s = yat(0.045), yat(0.86); L = top_s - bot_s
    he_txt = heb(B['spine_he']); en_txt = B['spine_en']; gap = 0.32 * I
    he_size = min(22, sw * 0.42, L * 0.36 / pdfmetrics.stringWidth(he_txt, 'HebB', 1))
    en1 = sum(pdfmetrics.stringWidth(ch, 'Gar', 1) for ch in en_txt) + 0.12 * (len(en_txt) - 1)
    en_size = min(13, sw * 0.22, (L * 0.62 - gap) / en1)
    he_w = pdfmetrics.stringWidth(he_txt, 'HebB', he_size); en_w = en1 * en_size
    c.saveState(); c.translate(scx, (top_s + bot_s) / 2); c.rotate(-90)
    start = -(he_w + gap + en_w) / 2
    c.setFont('HebB', he_size); c.setFillColorRGB(*CREAM); c.drawString(start, -he_size * 0.32, he_txt)
    c.setFillColorRGB(*LINE); c.circle(start + he_w + gap / 2, 0, 1.6, stroke=0, fill=1)
    tracked(c, 'Gar', en_size, en_txt, start + he_w + gap + en_w / 2, -en_size * 0.32, 0.12, CREAM)
    c.restoreState()
    lg = min(0.4 * I, sw * 0.5)
    c.drawImage(LOGO, scx - lg / 2, yat(0.95) + 2, lg, lg, mask='auto')
    tracked(c, 'GarM', 5.5, 'AKIVA', scx, yat(0.95) - 7, 0.15, MUTED); tracked(c, 'GarM', 5.5, 'PUBLISHING', scx, yat(0.95) - 14, 0.15, MUTED)
    c.showPage(); c.save()
    return W, H, spine

if __name__ == '__main__':
    book, pages, outdir = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    names = {'yk': 'Yisrael_Kedoshim_Sichas_and_Eis_HaOchel', 'mc': 'Machshavos_Charutz_and_Poked_Akarim', 'ds': 'Divrei_Soferim_and_Sefer_HaZichronos', 'lm1': 'Likkutei_Maamarim_Volume_I', 'lm2': 'Likkutei_Maamarim_Volume_II'}
    for kind in ('paperback', 'hardcover'):
        out = f"{outdir}/{names[book]}_{kind.title()}_Cover_7x10_{pages}pp_Cream.pdf"
        W, H, s = build(book, pages, kind, out)
        print(kind, f'{W:.4f} x {H:.4f} in, spine {s:.4f} in')
