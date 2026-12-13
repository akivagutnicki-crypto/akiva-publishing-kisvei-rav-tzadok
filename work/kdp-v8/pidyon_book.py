import sys,re; sys.path.insert(0,'/tmp/claude-0/v8/specs'); from common import *
KEY='pidyon'; HEB='פרי צדיק · לסעודת פדיון הבן'; ENG='Pri Tzaddik: Pidyon HaBen'; ENG_LINES=['Pri Tzaddik','Pidyon HaBen']
SUBTITLE='Three Discourses for the Pidyon HaBen Meal · Interlinear Translation with Annotated Footnotes'
HEAD='Pidyon HaBen'; NOUN='Maamar'
DESC='This volume presents the three discourses of Pri Tzaddik that Rav Tzadok HaKohen of Lublin delivered at the meal of a Pidyon HaBen, in bilingual interlinear form. The vocalized Hebrew is followed phrase by phrase by its English translation, with source notes and parallels in English.'
def ROLE(s,t,i):
    if s=='Heading2': return 'os'
    if s=='Subtitle': return 'skip'
    if s=='Heading4': return 'sub'
    return 'body'
def OS_LABEL(t):
    n=num(re.sub(r'[֑-ׇ]','',t).split('מאמר')[1].split()[0])
    return f'Maamar {n}   מַאֲמָר {gersh(heb(n))}'
TOPICS={}
_sub={1:'“Sanctify unto Me All the Firstborn”: The Yod, the Hei, and the Redemption of the Firstborn',140:'“Israel Is My Firstborn”: Tefillin and the Gifts of Heaven',229:'“Sanctify unto Me”: Moshe’s Portion and the Crown of the Yod'}
def TOPIC_AT(t,i): return _sub.get(i)
BIGTITLE='Pidyon HaBen'
