import json,gzip,re,collections,sys
exec(open('concepts.py').read().split("P=[json.loads")[0])
FUNC=set(toks('של על אל את כי לא גם אם או רק כמו שם עד אין יש היה הם הן זה זו זאת כן מה מי עוד וכו וגו אשר הוא היא כל כך אז הנה והנה וזהו וזה שזה ולכן לכך עיין אמר אמרו שאמרו כמש ז"ל זל דכתיב כדכתיב כתיב כדאיתא איתא שנאמר דאיתא וכמו וכן וגם ואם אבל אלא ומה שאמר שהוא שהיא שהם ובזה בזה ובו בו לו לה להם בהם הרי ואז אך ידוע נראה ויש דהיינו היינו פי פירוש ועל וכל לכל מכל בכל ולא ואין עי אחר אחד שני ועי עש דף פרק'))
def grams(ws,n):
    for i in range(len(ws)-n+1):
        g=ws[i:i+n]
        if g[0] in FUNC or g[-1] in FUNC or min(map(len,g))<2: continue
        yield ' '.join(g)
def passages():
    for l in gzip.open('passages_c.jsonl.gz','rt'):
        o=json.loads(l); yield o['slug'],toks(o['he'])
# pass 1: bigrams
DF=collections.Counter()
for slug,ws in passages(): DF.update(set(grams(ws,2)))
big={g for g,c in DF.items() if c>=10}; print('bigrams',len(big),flush=True)
# pass 2: tri/4-grams whose leading bigram is frequent, plus book spread
DF2=collections.Counter(); BK=collections.defaultdict(set)
for slug,ws in passages():
    s=set(g for g in grams(ws,2) if g in big)
    for n in (3,4):
        for g in grams(ws,n):
            if ' '.join(g.split()[:2]) in big and ' '.join(g.split()[-2:]) in big: s.add(g)
    for g in s: DF2[g]+=1
    if len(DF2)>3_000_000: DF2=collections.Counter({k:v for k,v in DF2.items() if v>1})
cand={g:c for g,c in DF2.items() if c>=10}
for slug,ws in passages():
    for n in (2,3,4):
        for g in grams(ws,n):
            if g in cand: BK[g].add(slug)
known={' '.join(k) for k in FORMS}
cand={g:c for g,c in cand.items() if len(BK[g])>=3 and g not in known}
longer={}
for g,c in cand.items():
    w=g.split()
    if len(w)>=3:
        for a in (' '.join(w[:-1]),' '.join(w[1:])):
            if a in cand: longer[a]=max(longer.get(a,0),c)
keep=sorted(((g,c) for g,c in cand.items() if longer.get(g,0)<0.85*c),key=lambda z:-z[1])
json.dump([[g,c,len(BK[g])] for g,c in keep],open('phr_cand.json','w'),ensure_ascii=False)
print(len(keep)); print(' | '.join(f'{c} {g}' for g,c in keep[:200]))
