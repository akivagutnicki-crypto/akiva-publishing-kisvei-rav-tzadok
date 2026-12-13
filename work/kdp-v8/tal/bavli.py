# detection only: locate each note's words in the plain Bavli text (Otzaria library) by amud, then look for that Gemara line on the matching print page
import json,re,math,collections,glob
from rapidfuzz import fuzz
exec(open('rank.py').read().split('out=[]')[0])
HE={'berachos':'ברכות','shabbos':'שבת','eruvin':'עירובין','pesachim':'פסחים','rosh-hashanah':'ראש השנה','yoma':'יומא','sukkah':'סוכה','beitzah':'ביצה','taanis':'תענית','megillah':'מגילה','moed-katan':'מועד קטן','chagigah':'חגיגה','yevamos':'יבמות','kesubos':'כתובות','nedarim':'נדרים','nazir':'נזיר','sotah':'סוטה','gittin':'גיטין','kiddushin':'קידושין','bava-kamma':'בבא קמא','bava-metzia':'בבא מציעא','bava-basra':'בבא בתרא','sanhedrin':'סנהדרין','makkos':'מכות','shevuos':'שבועות','avodah-zarah':'עבודה זרה','horayos':'הוריות','zevachim':'זבחים','menachos':'מנחות','chullin':'חולין','bechoros':'בכורות','arachin':'ערכין','temurah':'תמורה','kerisus':'כריתות','meilah':'מעילה','tamid':'תמיד','niddah':'נדה'}
D='/home/claude/sefaria/otz/OnYourWayToOtzaria/ספרים/גמרא/בבלי/'
G=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400])); G.update({'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90})
amuds={}
def load(k):
    if k in amuds: return amuds[k]
    fs=glob.glob(D+'*- '+HE[k]+'.txt'); A={}; cur=None
    if not fs: amuds[k]=None; return None
    for line in open(fs[0]):
        m=re.match(r'<h2>דף ([א-ת"\']+) - ([אב])</h2>',line.strip())
        if m:
            d=sum(G.get(c,0) for c in re.sub('[^א-ת]','',m.group(1))); cur=(d,'a' if m.group(2)=='א' else 'b'); A[cur]=''
        elif cur: A[cur]+=' '+re.sub('<[^>]+>','',line)
    amuds[k]=A; return A
STOPN={N(s) for s in 'כמו שכתוב שאמרו זכרונם לברכה ואמרו וזה וכמו כולי וכולי וגומר עין שם דף עמוד פרק כי זה הוא היא את על של לא אם או גם כן אבל רק וכן ולכן והוא שהוא'.split()}
def words(r):
    w=[N(t) for t in r['pre'].split()[-14:]+r['post'].split()[:20]]
    return [x for x in dict.fromkeys(w) if len(x)>=3 and x not in STOPN]
out=[]
for r in R:
    A=load(r['key'])
    if not A: out.append(dict(r,st='nofile')); continue
    keys=list(A); T={a:' '+' '.join(N(t) for t in A[a].split())+' ' for a in keys}
    W=words(r)
    idf={w:math.log(len(keys)/(1+sum(1 for a in keys if (' '+w+' ') in T[a]))) for w in W}
    S={a:sum(idf[w] for w in W if (' '+w+' ') in T[a]) for a in keys}
    rank=sorted(keys,key=lambda a:-S[a])
    cited=[a for a in keys if (r['daf'],r['amud'])<=a<=(r['daf2'],r['amud2'])]
    near=[a for a in keys if any(abs((a[0]*2+(a[1]=='b'))-(c[0]*2+(c[1]=='b')))<=1 for c in cited)]
    pos=min((rank.index(a) for a in near),default=999)
    top=rank[0]
    st='text-ok' if pos<=2 else 'text-weak' if pos<=8 else 'text-other'
    out.append(dict(r,st=st,pos=pos,top='%d%s'%top,topS=round(S[top],1),citS=round(max((S[a] for a in near),default=0),1),nw=len(W)))
json.dump(out,open('kh_bavli.json','w'),ensure_ascii=False)
print(collections.Counter(x['st'] for x in out))
