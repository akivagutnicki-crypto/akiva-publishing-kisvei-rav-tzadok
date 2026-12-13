# detection only: map print pages to daf per masechta (Oz Vehadar: one page per amud after a fixed offset) and look for each note's quoted words on its cited daf
import gzip,base64,re,json,collections
N=lambda s: re.sub(r'[^א-ת]','',re.sub('[ךםןףץ]',lambda m:'כמנפצ'['ךםןףץ'.index(m.group())],s)).replace('ו','').replace('י','')
STOP=set('כמו שכתוב שאמרו זכרונם לברכה ואמרו וזה וכמו זל כולי וכולי וגומר עין שם דף עמוד פרק'.split())
L=json.load(open('kh_tal.json'))
# refresh labels from the current specs
import glob
NOTES={}
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/kh/k*.py')):
    g={}; exec(open(f).read(),g); NOTES.update(g['B'])
cache={}
def pages(k):
    if k not in cache: cache[k]=[N(p) for p in gzip.decompress(base64.b64decode(open('print/data/%s.b64.txt'%k).read())).decode().split('\f')]
    return cache[k]
def base(d,a): return 2*(d-2)+(1 if a=='b' else 0)
def wins(x):
    w=[t for t in x['pre'].split()[-10:]+['|']+x['post'].split()[:16] if t=='|' or (len(N(t))>1 and N(t) not in {N(s) for s in STOP})]
    out=[]
    for n in (3,2):
        for i in range(len(w)-n+1):
            if '|' in w[i:i+n]: continue
            q=N(''.join(w[i:i+n]))
            if len(q)>=(9 if n==3 else 7): out.append(q)
    return list(dict.fromkeys(out))
# rebuild ref list from current labels
M={'Berachos':'berachos','Shabbos':'shabbos','Eruvin':'eruvin','Pesachim':'pesachim','Rosh Hashanah':'rosh-hashanah','Yoma':'yoma','Sukkah':'sukkah','Beitzah':'beitzah','Taanis':'taanis','Megillah':'megillah','Moed Katan':'moed-katan','Chagigah':'chagigah','Yevamos':'yevamos','Kesubos':'kesubos','Nedarim':'nedarim','Nazir':'nazir','Sotah':'sotah','Gittin':'gittin','Kiddushin':'kiddushin','Bava Kamma':'bava-kamma','Bava Metzia':'bava-metzia','Bava Basra':'bava-basra','Sanhedrin':'sanhedrin','Makkos':'makkos','Shevuos':'shevuos','Avodah Zarah':'avodah-zarah','Horayos':'horayos','Zevachim':'zevachim','Menachos':'menachos','Chullin':'chullin','Bechoros':'bechoros','Arachin':'arachin','Temurah':'temurah','Kerisos':'kerisus','Meilah':'meilah','Tamid':'tamid','Niddah':'niddah'}
ctx={x['id']:(x['pre'],x['post']) for x in L}
R=[]
for k,v in NOTES.items():
    if not v or k not in ctx: continue
    lab=v[0][0]
    if lab.startswith(('Tosafos','Rashi','Rema','Taz','Shach','Tur')): continue
    for name,key in M.items():
        for mm in re.finditer(r'(?<![A-Za-z])'+re.escape(name)+r' (\d+)([ab])(?:[–-](\d+)?([ab]))?',lab):
            d=int(mm.group(1)); a=mm.group(2); d2=int(mm.group(3) or d); a2=mm.group(4) or a
            R.append(dict(id=k,label=lab,key=key,daf=d,amud=a,daf2=d2,amud2=a2,pre=ctx[k][0],post=ctx[k][1]))
# offsets
off={}
for key in set(r['key'] for r in R):
    P=pages(key); c=collections.Counter()
    for r in [r for r in R if r['key']==key]:
        W=wins(r)
        sc=collections.Counter(i for q in W for i,p in enumerate(P) if q in p)
        for i,n in sc.items():
            if n>=2:
                o=i+1-base(r['daf'],r['amud'])
                for dd in (-1,0,1): c[o+dd]+=n
    off[key]=c.most_common(1)[0][0] if c else None
res=[]
for r in R:
    P=pages(r['key']); W=wins(r); o=off[r['key']]
    lo=base(r['daf'],r['amud'])+o-2 if o is not None else 0; hi=base(r['daf2'],r['amud2'])+o+2 if o is not None else len(P)
    near=collections.Counter(i for q in W for i in range(max(0,lo-1),min(len(P),hi)) if q in P[i])
    far=collections.Counter(i for q in W for i,p in enumerate(P) if q in p)
    best_near=max(near.values()) if near else 0
    gb=far.most_common(1)[0] if far else (None,0)
    implied=None
    if gb[0] is not None and o is not None:
        b=gb[0]+1-o; implied='%d%s'%(b//2+2,'ab'[b%2]) if b>=0 else None
    res.append(dict(r,offset=o,near=best_near,far=gb[1],farpage=(gb[0]+1 if gb[0] is not None else None),implied=implied,nwin=len(W)))
json.dump(res,open('kh_calib.json','w'),ensure_ascii=False)
print('offsets',off)
c=collections.Counter('confirmed' if x['near']>=2 else 'weak' if x['near']==1 else 'elsewhere' if x['far']>=2 else 'unfound' for x in res); print(len(res),c)
