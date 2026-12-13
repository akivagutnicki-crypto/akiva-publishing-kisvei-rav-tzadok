# Resisei Layla KDP covers (paperback + hardcover), in the Kisvei Rav Tzadok series design
# (same art, fonts, colours and geometry as the Tzidkas HaTzaddik / Likkutei Maamarim covers).
import sys
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor, Color
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle

F = '/tmp/claude-0/sp-vendor/node_modules/@expo-google-fonts/'
pdfmetrics.registerFont(TTFont('GM', F + 'eb-garamond/500Medium/EBGaramond_500Medium.ttf'))
pdfmetrics.registerFont(TTFont('GR', F + 'eb-garamond/400Regular/EBGaramond_400Regular.ttf'))
pdfmetrics.registerFont(TTFont('GI', F + 'eb-garamond/400Regular_Italic/EBGaramond_400Regular_Italic.ttf'))
pdfmetrics.registerFont(TTFont('FR', F + 'frank-ruhl-libre/700Bold/FrankRuhlLibre_700Bold.ttf'))
from reportlab.lib.fonts import addMapping
addMapping('GR', 0, 0, 'GR'); addMapping('GR', 0, 1, 'GI'); addMapping('GR', 1, 0, 'GM'); addMapping('GR', 1, 1, 'GI')

GOLD = HexColor('#bd996b'); CREAM = HexColor('#f0e3cf'); BODY = HexColor('#e0d6c7'); ORN = Color(0.72, 0.58, 0.40)
ART = '/tmp/claude-0/cv/lm/'

# geometry from the series template (points). y values are measured from the top edge (baselines).
KIND = {
 'Paperback': dict(H=738.0, sl=513.0, bleed_x=9.0, bg_y=-6.5, bg_h=751.0, spine_img=ART + 'img-002.png',
    fc_off=251.96, bc=261.0, bx=65.16, bw=392.0,
    f=dict(kis=60.84, heb=127.8, eng=201.0, sub1=246.12, sub2=265.12, orn=287.12, rabbi=313.12, vol=552.6, scope=581.4),
    b=dict(kis=52.2, heb=95.4, eng=124.2, line=142.92, orn=160.2, tag=189.0, p1=228.6, l1=624.6, l2=636.12, pub=661.32, kis2=673.56),
    s=dict(heb_x=-7.06, heb_y=198.25, eng_x=-4.18, eng_y=408.85, orn=272.3, logo_top=662.2, ak=700.0, pb=707.0)),
 'Hardcover': dict(H=822.024, sl=560.7, bleed_x=42.55, bg_y=-22.9, bg_h=867.8, spine_img=ART + 'hc/img-002.png',
    fc_off=259.05, bc=301.6, bx=98.68, bw=376.0,
    f=dict(kis=95.58, heb=164.12, eng=237.32, sub1=282.44, sub2=301.44, orn=323.44, rabbi=349.44, vol=598.94, scope=628.42),
    b=dict(kis=86.74, heb=130.96, eng=160.44, line=179.6, orn=197.29, tag=226.77, p1=267.3, l1=672.64, l2=684.43, pub=710.23, kis2=722.76),
    s=dict(heb_x=-7.06, heb_y=239.45, eng_x=-4.18, eng_y=450.1, orn=313.53, logo_top=711.9, ak=749.66, pb=756.66)),
}

def sw(t, f, s, cs=0): return pdfmetrics.stringWidth(t, f, s) + cs * (len(t) - 1)

def text(c, x, ytop, H, t, f, s, col, cs=0, align='c'):
    w = sw(t, f, s, cs)
    x0 = x - w / 2 if align == 'c' else x
    c.setFont(f, s); o = c.beginText(); o.setTextOrigin(x0, H - ytop); o.setFont(f, s); o.setCharSpace(cs); o.setFillColor(col)
    o.textOut(t); c.drawText(o)

def heb(t): return t[::-1]

def ornament(c, x, ytop, H):
    y = H - ytop; c.setStrokeColor(ORN); c.setLineWidth(0.7)
    c.line(x - 55, y, x - 5, y); c.line(x + 5, y, x + 55, y); diamond(c, x, y)

def diamond(c, x, y):
    c.setFillColor(ORN); p = c.beginPath(); p.moveTo(x, y + 1.6); p.lineTo(x + 1.6, y); p.lineTo(x, y - 1.6); p.lineTo(x - 1.6, y); p.close()
    c.drawPath(p, stroke=0, fill=1)

def spine_text(c, xb, yc, H, t, f, s, col, cs=0):
    # text reading top to bottom, letters facing right (as on the series spines)
    c.saveState(); c.translate(xb, H - yc); c.rotate(-90)
    w = sw(t, f, s, cs); c.setFont(f, s); o = c.beginText(); o.setTextOrigin(-w / 2, 0); o.setFont(f, s); o.setCharSpace(cs); o.setFillColor(col)
    o.textOut(t); c.drawText(o); c.restoreState()

def build(vol, kind, pages, copy, out):
    K = KIND[kind]; H = K['H']
    spine = pages * 0.0025 * 72 + (0.189 * 72 if kind == 'Hardcover' else 0)
    sl = K['sl']; sr = sl + spine; W = 2 * sl + spine
    c = canvas.Canvas(out, pagesize=(W, H), initialFontName='GR', initialFontSize=9); c.setTitle('Resisei Layla, Volume %s — %s Cover' % (vol, kind)); c.setAuthor('Akiva Publishing'); c.setFont('GR', 9)
    bx = K['bleed_x']
    # art: back, front, spine strip, publisher mark
    c.drawImage(ART + 'img-000.png', 0, H - (K['bg_y'] + K['bg_h']), width=sl + bx, height=K['bg_h'])
    c.drawImage(ART + 'img-001.png', sr - bx, H - (K['bg_y'] + K['bg_h']), width=W - (sr - bx), height=K['bg_h'])
    c.drawImage(K['spine_img'], sl, 0, width=spine, height=H)
    sc = sl + spine / 2
    c.drawImage(ART + 'img-003.png', sc - 14.4, H - (K['s']['logo_top'] + 28.8), width=28.8, height=28.8)
    # front
    fc = sr + K['fc_off']; f = K['f']
    text(c, fc, f['kis'], H, 'KISVEI RAV TZADOK', 'GM', 9, GOLD, 1.44)
    text(c, fc, f['heb'], H, heb('רסיסי לילה'), 'FR', 60, CREAM)
    text(c, fc, f['eng'], H, 'Resisei Layla', 'GR', 32, CREAM)
    text(c, fc, f['sub1'], H, 'An Interlinear Translation', 'GI', 15, CREAM)
    text(c, fc, f['sub2'], H, 'with Annotated Footnotes', 'GI', 15, CREAM)
    ornament(c, fc, f['orn'], H)
    text(c, fc, f['rabbi'], H, 'RABBI TZADOK HAKOHEN OF LUBLIN', 'GR', 11.5, CREAM, 0.69)
    text(c, fc, f['vol'], H, 'VOLUME ' + vol, 'GR', 22, CREAM, 4.4)
    text(c, fc, f['scope'], H, copy['scope'], 'GI', 13, CREAM)
    # back
    b = K['b']; bc = K['bc']
    text(c, bc, b['kis'], H, 'KISVEI RAV TZADOK', 'GM', 8.5, GOLD, 1.36)
    text(c, bc, b['heb'], H, heb('רסיסי לילה'), 'FR', 30, CREAM)
    text(c, bc, b['eng'], H, 'Resisei Layla', 'GR', 19, CREAM)
    text(c, bc, b['line'], H, ('VOLUME %s · ' % vol) + copy['scope'].upper(), 'GR', 8, GOLD, 0.64)
    ornament(c, bc, b['orn'], H)
    text(c, bc, b['tag'], H, copy['tag'], 'GI', 14, CREAM)
    st = ParagraphStyle('b', fontName='GR', fontSize=11.3, leading=15.4, textColor=BODY, spaceBefore=9)
    y = H - b["p1"] + 11.3 * 0.94 + 0.68  # top of first line box above its baseline
    first = True
    for para in copy['paras']:
        P = Paragraph(para, st); w, h = P.wrap(K['bw'], 1000)
        if not first: y -= 9
        P.drawOn(c, K['bx'], y - h); y -= h; first = False
    text(c, K['bx'], b['l1'], H, 'Hebrew original · Interlinear English', 'GI', 9, BODY, align='l')
    text(c, K['bx'], b['l2'], H, 'Annotated source notes and cross-references', 'GI', 9, BODY, align='l')
    text(c, K['bx'], b['pub'], H, 'AKIVA PUBLISHING', 'GR', 9, GOLD, 1.8, align='l')
    text(c, K['bx'], b['kis2'], H, 'Kisvei Rav Tzadok', 'GI', 9, BODY, align='l')
    # spine
    s = K['s']
    spine_text(c, sc + s['heb_x'], s['heb_y'], H, heb('רסיסי לילה'), 'FR', 22, CREAM)
    diamond(c, sc, H - s['orn'])
    spine_text(c, sc + s['eng_x'], s['eng_y'], H, 'RESISEI LAYLA · VOLUME ' + vol, 'GR', 13, CREAM, 1.56)
    text(c, sc, s['ak'], H, 'AKIVA', 'GM', 5.5, GOLD, 0.82)
    text(c, sc, s['pb'], H, 'PUBLISHING', 'GM', 5.5, GOLD, 0.82)
    c.showPage(); c.save()
    return W / 72, H / 72, spine / 72

COMMON = ('The original Hebrew is paired phrase by phrase with a close English translation. Carefully placed footnotes '
          'identify every source Rav Tzadok cites and offer parallels from his other writings, the Ishbitz–Radzin '
          'tradition, and the wider world of Gemara, halachah, Kabbalah, Chassidus and Mussar.')
OPEN = ('<i>Resisei Layla</i>, “drops of the night,” takes its name from the Song of Songs: “my locks are filled with the '
        'drops of the night.” In it Rabbi Tzadok HaKohen of Lublin brings the searching reader teachings on the light that '
        'Hashem hides within the night itself, in the soul, in the exile, and in the turning of the year.')
COPY = {
 'I': dict(scope='Simanim 1–42', tag='Imagination, prophecy, and the light within the night',
     paras=[OPEN,
            'Volume I presents Simanim 1–42: Amalek and the power of imagination, prophecy and the wisdom of the Sages, '
            'Purim and Shabbos, the months of the year, Rosh Hashanah, and the transforming power of teshuvah.',
            COMMON]),
 'II': dict(scope='Simanim 43–58', tag='Free choice, the shofar, and the root of every Jewish soul',
     paras=[OPEN,
            'Volume II presents Simanim 43–58: mazal and free choice, Bilaam and the nations, the voice of the shofar, '
            'Avraham’s discovery of his Creator, Chanukah and Purim, and the bond of every Jew with Hashem.',
            COMMON]),
}

if __name__ == '__main__':
    pages = {'I': int(sys.argv[1]), 'II': int(sys.argv[2])}
    for vol in ('I', 'II'):
        for kind in ('Paperback', 'Hardcover'):
            out = 'out/Cover_%s_Resisei_Layla_Vol_%s_%dpp.pdf' % (kind, vol, pages[vol])
            w, h, sp = build(vol, kind, pages[vol], COPY[vol], out)
            print('%-48s %.3f x %.3f in, spine %.3f in' % (out, w, h, sp))
