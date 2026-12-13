# detection only: rare shared Hebrew phrases (quotations of pesukim and Chazal) between each target section and its candidates
import json,re,collections
C=json.load(open('cands.json')); T=json.load(open('text.json'))
N=lambda s: re.sub(r'[^א-ת ]','',re.sub('[ךםןףץ]',lambda m:'כמנפצ'['ךםןףץ'.index(m.group())],re.sub(r'[֑-ׇ]','',s))).replace('ו','').replace('י','')
sec=lambda r: re.sub(r':\d+$','',r)
S=collections.defaultdict(list)
for r,t in T.items(): S[sec(r)].append(t)
def sh(t,n=3):
    w=[x for x in N(t).split() if x]
    return {' '.join(w[i:i+n]) for i in range(len(w)-n+1)}
SH={s:sh(' '.join(ts)) for s,ts in S.items()}
df=collections.Counter(g for v in SH.values() for g in v)
STOPG=lambda g: len(g.replace(' ',''))<9
out={}
for key,secs in C.items():
    for s,v in secs.items():
        mine={g for g in SH.get(s,()) if df[g]<=25 and not STOPG(g)}
        rows=[]
        for c in v['cands']:
            sh_=sorted(mine & SH.get(c['sec'],set()), key=lambda g: df[g])
            c['shared']=sh_[:6]; c['nshared']=len(sh_)
            c['final']=round(c['sim']+0.03*min(len(sh_),5)+0.03*min(len(c['heads']),2),3)
            rows.append(c)
        rows.sort(key=lambda c:-c['final']); v['cands']=rows
json.dump(C,open('cands2.json','w'),ensure_ascii=False)
import numpy as np
for k,v in C.items():
    print(k, np.percentile([x['cands'][0]['final'] for x in v.values()],[25,50,75]).round(3), sum(1 for x in v.values() if x['cands'][0]['nshared']>=2))
