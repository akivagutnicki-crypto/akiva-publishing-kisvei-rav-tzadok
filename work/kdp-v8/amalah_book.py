import sys,re; sys.path.insert(0,'/tmp/claude-0/v8/specs'); from common import *
KEY='amalah'; HEB='פרי צדיק · קונטרס עמלה של תורה'; ENG='Pri Tzaddik: Kuntres Amalah shel Torah'; ENG_LINES=['Pri Tzaddik','Kuntres Amalah shel Torah']
HEAD='Amalah shel Torah'; NOUN='Maamar'
DESC='This volume presents Kuntres Amalah shel Torah, six discourses of Pri Tzaddik by Rav Tzadok HaKohen of Lublin on the toil of Torah, speech redeemed at Pesach, and the delight of Shabbos, in bilingual interlinear form. The vocalized Hebrew is followed phrase by phrase by its English translation, with source notes and parallels in English.'
def WORKNAME(t): return 'Kuntres Amalah shel Torah'
def ROLE(s,t,i):
    if s=='Heading1': return 'work'
    if s=='Heading2': return 'os'
    if s=='Subtitle': return 'skip'
    if s=='Heading4': return 'sub'
    return 'body'
def OS_LABEL(t):
    n=num(re.sub(r'[֑-ׇ]','',t).split('מאמר')[1].split()[0])
    return f'Maamar {n}   מַאֲמָר {gersh(heb(n))}'
TOPICS={}
_sub={1:'Expanding the Telling: Peh Sach, Speech Redeemed from Exile',13:'Born for the Toil of the Mouth: Labor, Silence, and the Toil of Torah',47:'Matzah, the Food of Healing: Repairing the Root of Desire',85:'The Bread of Poverty: Humility, Fear, and Joy as Preparation for Torah',99:'The Spoil of the Sea: Silver of Love, Gold of Fear, and Faith That Remains',125:'Oneg Shabbos: The Fragrance of Gan Eden and the Field of Holy Apples'}
def TOPIC_AT(t,i): return _sub.get(i)
