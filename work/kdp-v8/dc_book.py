import sys,re; sys.path.insert(0,'/tmp/claude-0/v8/specs'); from common import *
KEY='dc'; HEB='דברי חלומות'; ENG='Divrei Chalomos'; ENG_LINES=['Divrei Chalomos','Words of Dreams']
DESC='This volume presents Divrei Chalomos, the record Rav Tzadok HaKohen of Lublin kept of Torah insights revealed to him in dreams, in bilingual interlinear form. The vocalized Hebrew is followed phrase by phrase by its English translation, with source notes in English.'
def ROLE(s,t,i):
    if i==0: return 'work'
    if i<24 or i>=86: return 'skip'
    if s=='Heading2': return 'os'
    return 'body'
def OS_LABEL(t):
    t=re.sub(r'[֑-ׇ]','',t)
    if 'פתח' in t: return 'Introduction'
    if 'חתימת' in t: return 'Conclusion   חֲתִימַת הַקֻּנְטְרֵס'
    return os_label(num(t))
TOPICS={}
T={24:'The Author’s Introduction',26:'The Serpent’s Bite and the Enmity',28:'Peace and Strife for the Sake of Heaven',30:'The Generation of Mashiach and the Soul of Moshe',32:'“I and No Other”: Malchus and the Nine Sefiros',
 34:'Eating, Satiety, and Holiness',36:'The Created Man and the Calf of Rav Chanina',39:'The Patriarchs, Yaakov, and Lavan’s Daughters',41:'“Moshe Within, Yaakov Without”: Truth and Wholeheartedness',
 43:'Tzedek in the East',45:'Praying in the Wording of the Righteous',47:'“The Daughters Are My Daughters”',50:'The Manna and the Mixed Multitude',
 52:'“Walk Before Me and Be Whole”',54:'The Shofar and the Fear of Heaven',56:'Yosef, Adar, and the Fall of Esav',58:'Reuven and the Twelve Tribes',
 60:'Honor That Lodges in the Grave',62:'“To You, David, and With You, Son of Yishai”',64:'Three Days of Shabbos in the Future',
 66:'The Birthday and the Strength of Mazal',68:'Doubtful Lineage and the Judges’ Discretion',70:'Yavin King of Canaan and Yehoshua',72:'Life, Death, and the Feeling of Life',
 74:'The Three Haftaros of Retribution',76:'Chanukah: Thirteen Tribes and Twenty-Six Kindnesses',80:'A Doubt Where Both Sides Are Stringent',82:'Why the Blessings of Gerizim Were Not Written',84:'The Copyist’s Closing'}
def TOPIC_AT(t,i): return T.get(i)
