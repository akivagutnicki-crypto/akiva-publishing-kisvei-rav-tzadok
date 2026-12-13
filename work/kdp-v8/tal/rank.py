# detection only: rank every print page of the masechta by rare quoted words; is the cited amud among the best?
import json,collections,math,re
exec(open('calib.py').read().split('# offsets')[0])
OFF={'berachos':35,'shabbos':15,'eruvin':15,'pesachim':14,'rosh-hashanah':14,'yoma':13,'sukkah':15,'beitzah':None,'megillah':3,'moed-katan':None,'yevamos':13,'kesubos':14,'nedarim':17,'nazir':None,'sotah':3,'gittin':14,'kiddushin':14,'bava-kamma':14,'bava-metzia':14,'bava-basra':12,'sanhedrin':14,'makkos':15,'avodah-zarah':13,'zevachim':None,'menachos':12,'chullin':13,'bechoros':14,'arachin':14,'niddah':13}
DAFS={'berachos':64,'shabbos':157,'eruvin':105,'pesachim':121,'rosh-hashanah':35,'yoma':88,'sukkah':56,'beitzah':40,'megillah':32,'moed-katan':29,'yevamos':122,'kesubos':112,'nedarim':91,'nazir':66,'sotah':49,'gittin':90,'kiddushin':82,'bava-kamma':119,'bava-metzia':119,'bava-basra':176,'sanhedrin':113,'makkos':24,'avodah-zarah':76,'zevachim':120,'menachos':110,'chullin':142,'bechoros':61,'arachin':34,'niddah':73}
def words(r):
    w=[N(t) for t in r['pre'].split()[-14:]+r['post'].split()[:20]]
    return [x for x in dict.fromkeys(w) if len(x)>=3 and x not in {N(s) for s in STOP}]
out=[]
for r in R:
    k=r['key']; o=OFF.get(k)
    if o is None: out.append(dict(r,status='manual')); continue
    P=pages(k); n=DAFS[k]; gem=range(o, min(len(P), base(n,'b')+o+1))   # Gemara pages only
    df=collections.Counter(w for i in gem for w in set(re.findall(r'.{3}',P[i])))  # unused
    W=words(r)
    idf={w:math.log(len(gem)/(1+sum(1 for i in gem if w in P[i]))) for w in W}
    S={i:sum(idf[w] for w in W if w in P[i]) for i in gem}
    rank=sorted(S,key=lambda i:-S[i])
    lo=base(r['daf'],r['amud'])+o-1-1; hi=base(r['daf2'],r['amud2'])+o-1+1   # page index (0-based) range, ±1 amud
    cited=[i for i in range(lo,hi+1) if i in S]
    best_cited=min((rank.index(i) for i in cited),default=999)
    top=rank[0]; b=top+1-o; implied='%d%s'%(b//2+2,'ab'[b%2])
    st='confirmed' if best_cited<=2 else 'likely' if best_cited<=8 else 'check'
    out.append(dict(r,status=st,rank=best_cited,implied=implied,topscore=round(S[top],1),citedscore=round(max((S[i] for i in cited),default=0),1),nw=len(W)))
json.dump(out,open('kh_rank.json','w'),ensure_ascii=False)
print(collections.Counter(x['status'] for x in out))
