# detection only: fuzzy-locate each note's quoted Gemara words on the cited amud of the print (OCR-tolerant)
import json,re,collections
from rapidfuzz import fuzz
exec(open('rank.py').read().split('out=[]')[0])
CIT=re.compile(r'^(כמו|וכמו|שאמרו|ואמרו|שכתוב|כמש|זכרונם|לברכה|זל|בפרק|פרק|דף|עמוד|מסכת|וזה|וזהו|ולכן|עין|שם|כדאיתא|דאיתא|איתא)$')
NAMES=set()
def segs(r):
    pre=[t for t in r['pre'].split() if len(N(t))>1]; post=[t for t in r['post'].split() if len(N(t))>1]
    # drop leading citation words and masechta/daf tokens
    while post and (CIT.match(re.sub('[^א-ת]','',post[0])) or len(N(post[0]))<=2): post=post[1:]
    a=N(''.join(post[:6])); b=N(''.join(pre[-6:])); c=N(''.join(post[2:9]))
    return [s for s in (a,b,c) if len(s)>=12]
out=[]
for r in R:
    k=r['key']; o=OFF.get(k)
    P=pages(k); S=segs(r)
    if not S: out.append(dict(r,st='noquote')); continue
    if o is None:
        rng=range(len(P))
    else:
        lo=base(r['daf'],r['amud'])+o-2; hi=base(r['daf2'],r['amud2'])+o
        rng=range(max(0,lo),min(len(P),hi+1))
    sc=max((fuzz.partial_ratio(s,P[i]),i) for s in S for i in rng) if len(rng) else (0,None)
    st='confirmed' if sc[0]>=85 else 'close' if sc[0]>=75 else 'check'
    out.append(dict(r,st=st,score=sc[0],page=(sc[1]+1 if sc[1] is not None else None),segs=S))
json.dump(out,open('kh_fuzz.json','w'),ensure_ascii=False)
print(collections.Counter(x['st'] for x in out))
