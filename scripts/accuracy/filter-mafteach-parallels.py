# Check every "why" of every Mafteach parallel in the reader panel against the two passages' own words.
import json,re,glob,collections,os
import sys
DIST=sys.argv[1] if len(sys.argv)>1 else 'dist/library'
T0=json.load(open(sys.argv[2] if len(sys.argv)>2 else 'texts.json'))
K=lambda r: re.sub(r'[:\s]+',' ',r).strip().lower()
T={K(k):v for k,v in T0.items()}
SEC={}
for k,v in T0.items():
    s=K(re.sub(r'[ :]\d+$','',k)); SEC[s]=SEC.get(s,'')+' '+v
def gettext(ref):
    k=K(ref)
    return T.get(k) or SEC.get(re.sub(r' \d+$','',k)) or SEC.get(k)
def norm(s):
    s=re.sub(r'[֑-ׇ]','',s or ''); s=re.sub(r'[^א-ת ]',' ',s.replace('־',' ')); s=s.translate(str.maketrans('ךםןףץ','כמנפצ')); return ' '.join(s.split())
sk=lambda w: re.sub('[וי]','',w)
PRE=('ו','ה','ב','ל','מ','ש','כ','וה','וב','ול','ומ','וש','שה','בה','לה','מה','כה','שב','של')
def toks(s): return [sk(w) for w in norm(s).split()]
TS={}
def tset(ref):
    if ref not in TS:
        t=gettext(ref)
        if t is None: TS[ref]=None
        else:
            ws=set()
            for w in t.split():
                w=sk(w); ws.add(w)
                for p in PRE:
                    if w.startswith(sk(p)) and len(w)-len(sk(p))>=2: ws.add(w[len(sk(p)):])
            TS[ref]=(ws,' '+' '.join(sk(w) for w in t.split())+' ')
    return TS[ref]
STOP=set(map(sk,'של את על עם כי אם לא הוא היא הם זה זו וכו וגו אשר כל גם רק או בו לו מה מן אל כמו שהוא ענין עניין הענין'.split()))
def quote_ok(q, ref):
    s=tset(ref)
    if not s: return None
    ws,full=s
    q=[w for w in toks(q) if len(w)>=2 and w not in STOP][:10]
    if len(q)<2: return None
    hit=sum(1 for w in q if w in ws)
    # three consecutive quote words anywhere, or most of them
    run=any(' '+' '.join(q[i:i+2])+' ' in full for i in range(len(q)-1))
    return run or hit/len(q)>=0.5
def topic_ok(he, cap, ref):
    s=tset(ref)
    if not s: return None
    ws,full=s
    hw=[w for w in toks(he) if len(w)>=2 and w not in STOP]
    if hw and all(w in ws for w in hw): return True
    if hw and len(hw)>1 and sum(w in ws for w in hw)/len(hw)>=0.6: return True
    cw=[w for w in toks((cap or '').replace('-',' ')) if len(w)>=3 and w not in STOP]
    return bool(cw) and sum(w in ws for w in cw)/len(cw)>=0.6
stats=collections.Counter(); out={}; samples=[]
SQ=collections.defaultdict(lambda: collections.defaultdict(list))
for f in glob.glob(DIST+'/mafteach/*.json'):
    if f.endswith('index.json'): continue
    for P,e in json.load(open(f)).get('passages',{}).items():
        for x in e.get('s',[]):
            if x[1]: SQ[P][x[0]].append(x[1])
CNT=collections.Counter()
for P,d0 in SQ.items():
    for k in d0: CNT[k]+=1
def src_ok(key, ref):
    qs=SQ.get(ref,{}).get(key)
    if not qs: return None
    r=[quote_ok(q,ref) for q in qs]
    if any(r): return True
    return None if all(x is None for x in r) else False
REPORT=collections.Counter()
for f in sorted(glob.glob(DIST+'/mafteach/*.json')):
    if f.endswith('index.json'): continue
    d=json.load(open(f)); changed=False
    for A,e in d.get('passages',{}).items():
        newp=[]
        for item in e.get('p',[]):
            B,why=item[0],item[2]
            good=[];unk=[]
            for w in why:
                if w[0]=='quote': a,b=quote_ok(w[1],A),quote_ok(w[1],B)
                elif w[0]=='line': a,b=topic_ok(w[2],w[1],A),topic_ok(w[2],w[1],B)
                elif w[0] in ('topic','subtopic'): a,b=topic_ok(w[1],'',A),topic_ok(w[1],'',B)
                elif w[0]=='source': a,b=src_ok(w[1],A),src_ok(w[1],B)
                else: a=b=None
                if a and b: good.append(w)
                elif a is None or b is None:
                    if a is not False and b is not False: unk.append(w)
            facts=[w for w in unk if w[0] in ('source','edition') and CNT[w[1]]<=60]
            keepwhy=good+facts
            if keepwhy:
                REPORT['kept']+=1
                if len(keepwhy)<len(why): REPORT['kept, unverified reasons removed']+=1; changed=True
                newp.append([B,item[1],keepwhy]+item[3:])
            else: REPORT['dropped']+=1; changed=True
        if len(newp)!=len(e.get('p',[])) or changed: e['p']=newp
    if changed: json.dump(d,open(f,'w'),ensure_ascii=False,separators=(',',':'))
print(dict(REPORT))
