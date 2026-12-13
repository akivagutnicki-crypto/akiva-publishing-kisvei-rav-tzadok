# detection only: find each KH Talmud note's quoted words in the Oz Vehadar print; estimate the daf of the matching page
import gzip,base64,re,json,collections,statistics
N=lambda s: re.sub(r'[^א-ת]','',re.sub('[ךםןףץ]',lambda m:'כמנפצ'['ךםןףץ'.index(m.group())],s)).replace('ו','').replace('י','')
L=json.load(open('kh_tal.json'))
cache={}
def pages(k):
    if k not in cache:
        P=gzip.decompress(base64.b64decode(open('print/data/%s.b64.txt'%k).read())).decode().split('\f')
        cache[k]=[N(p) for p in P]
    return cache[k]
SKIP=set('כמו שכתוב שאמרו זכרונם לברכה ואמרו וזה וכמו ז"ל כולי וכולי וגומר עין שם'.split())
res=[]
for x in L:
    P=pages(x['key'])
    w=[t for t in (x['pre'].split()[-10:]+['|']+x['post'].split()[:14]) if t=='|' or (len(N(t))>1 and t not in SKIP)]
    wins=[N(''.join(w[i:i+2])) for i in range(max(0,len(w)-1)) if '|' not in w[i:i+2]]
    wins=[q for q in wins if len(q)>=7]
    sc=collections.Counter()
    for q in wins:
        for i,p in enumerate(P):
            if q in p: sc[i]+=1
    best=sc.most_common(3)
    res.append(dict(x, hits=best, nwin=len(wins)))
json.dump(res,open('kh_match.json','w'),ensure_ascii=False)
found=[r for r in res if r['hits'] and r['hits'][0][1]>=2]
print('notes',len(res),'found >=2 windows',len(found))
