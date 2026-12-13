import sys; sys.path.insert(0,'/tmp/claude-0/v8/specs'); from common import *
KEY='lt'; HEB='לקוטי תורה על שבת'; ENG='Likkutei Torah on Shabbos'; ENG_LINES=['Likkutei Torah','on Shabbos']
DESC='This volume presents Likkutei Torah on Shabbos, selections on the Shabbos meals, Shabbos clothes, and the hidden light of Shabbos from the manuscripts of Rav Tzadok HaKohen of Lublin, in bilingual interlinear form. The vocalized Hebrew is followed phrase by phrase by its English translation, with source notes in English.'
def ROLE(s,t,i):
    if i==0: return 'work'
    if i<10 or i>=33: return 'skip'
    if s=='Heading2': return 'os'
    if t.strip().isdigit(): return 'skip'
    if i==11: return 'skip'
    return 'body'
def OS_LABEL(t):
    if 'לקוטים' in re.sub(r'[\u0591-\u05C7]','',t): return 'Introduction'
    return os_label(num(t))
TT={'לקוטים מכתב יד קדש רבנו המחבר זכר צדיק לברכה לחיי העולם הבא':'Selections from the Holy Manuscript',
 'א':'The Two Loaves and the Two Names','ב':'The Shabbos Meals and Shabbos Clothes','ג':'The Torah Scholar’s Table and the Life in Food',
 'ד':'“May He Send Us His Beauty”: Seeing the Glory','ה':'The Hidden Light of Shabbos'}

TOPICS={}
def TOPIC_AT(t,i): return {10:TT[list(TT)[0]],12:TT['א'],15:TT['ב'],21:TT['ג'],25:TT['ד'],29:TT['ה']}.get(i)
