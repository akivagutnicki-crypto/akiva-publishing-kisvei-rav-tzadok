# detection only: take the words Rav Tzadok quotes beside each note, find the amud whose plain Bavli text matches them best
import json,re,collections
from rapidfuzz import fuzz
exec(open('bavli.py').read().split('STOPN=')[0])
HEB_M='|'.join(sorted({v for v in HE.values()}|{'ערובין','סכה','מגלה','גטין','קדושין','חלין','כתבות','יבמות'},key=len,reverse=True))
CITE=re.compile(r'(?:'+HEB_M+r')\s*(?:\(|דף\s*)?[א-ת]{1,3}[״׳"\']?[א-ת]?\s*(?:עמוד\s*[אב]׳?|ע״[אב]|[.:])?\)?')
def Nw(s): return ' '.join(x for x in (N(t) for t in s.split()) if x)
def cands(r):
    pre=r['pre']; post=r['post']; C=[]
    m=list(CITE.finditer(pre))
    if m: C.append(pre[m[-1].end():])
    m=CITE.match(post.strip()) or CITE.search(post[:40])
    if m: C.append(post[m.end():].split('כמו')[0])
    for q in re.findall(r'["״]([^"״]{6,80})["״]',pre[-90:]+' '+post[:90]): C.append(q)
    C.append(' '.join(pre.split()[-6:])); C.append(' '.join(post.split()[:7]))
    out=[]
    for c in C:
        w=Nw(c).split()[:9]
        if len(''.join(w))>=10: out.append(' '.join(w))
    return list(dict.fromkeys(out))
res=[]
for r in R:
    A=load(r['key'])
    if not A: res.append(dict(r,st='nofile')); continue
    T={a:Nw(A[a]) for a in A}
    best=(0,None,None)
    for q in cands(r):
        for a,t in T.items():
            s=fuzz.partial_ratio(q,t)
            if s>best[0] or (s==best[0] and best[1] and abs(a[0]-r['daf'])<abs(best[1][0]-r['daf'])): best=(s,a,q)
    a=best[1]
    if a is None: res.append(dict(r,st='noquote')); continue
    dist=abs((a[0]*2+(a[1]=='b'))-(r['daf']*2+(r['amud']=='b')))
    inrange=(r['daf'],r['amud'])<=a<=(r['daf2'],r['amud2'])
    st='ok' if best[0]>=80 and (inrange or dist<=1) else 'elsewhere' if best[0]>=85 else 'unsure'
    res.append(dict(r,st=st,score=round(best[0]),found='%d%s'%a,q=best[2]))
json.dump(res,open('kh_quote.json','w'),ensure_ascii=False)
print(collections.Counter(x['st'] for x in res))
