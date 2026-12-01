import json,re,gzip,math,collections
G=json.load(open('/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/mafteach/glossary.json'))
NIK=re.compile(r'[֑-ׇ]'); FIN=str.maketrans('ךםןףץ','כמנפצ')
def toks(s): return re.findall(r'[א-ת]+',NIK.sub('',s.replace('״','"').replace('׳',"'")).translate(FIN).replace('"',''))
PRE=['','ו','ה','ב','ל','מ','ש','כ','וה','וב','ול','ומ','וש','שה','שב','של','מה','בה','לה','כה','דה','ד','וכ','שמ']
# term forms -> id
FORMS=collections.defaultdict(set)
for t in G['terms']:
    if t.get('kind')!='topic': continue
    raws=[r for r in (t.get('he_raw') or []) if toks(r)[:1]==toks(t['he'])[:1]]   # OCR leftovers like 'הרע' for 'התורה ויצר הרע' are not forms
    for h in [t['he']]+raws:
        if '-' in h or '(' in h: continue
        w=toks(h)
        if 1<=len(w)<=3 and sum(len(x) for x in w)>=3: FORMS[tuple(w)].add(t['id'])
STOP=set(toks('כל זה הוא היא אשר על אל את כי לא גם אם או רק כמו שם עד אחר אין יש היה הם הן זו זאת כן מה מי עוד ע"ש וכו וגו אמר אמרו דבר דברים עצמו עצמה כך אז כמ"ש כמש נ"ל ידוע ובזה ולכן לכך ענין עניין כח בחינת בחי שהוא שהיא אלא'))
P=[json.loads(l) for l in gzip.open('passages.jsonl.gz','rt')]
def find(ws):
    hits=collections.Counter(); first={}
    for i,w in enumerate(ws):
        for p in PRE:
            if p and not w.startswith(p): continue
            b=w[len(p):]
            if len(b)<2: continue
            for L in (1,2,3):
                key=(b,)+tuple(ws[i+1:i+L]) if L>1 else (b,)
                if len(key)<L: break
                for tid in FORMS.get(key,()):
                    hits[tid]+=1; first.setdefault(tid,i)
    return hits,first
BLOCK=set(toks('זאת כתב אני אנכי בית לשון טוב פנים שנה לבן מדבר סוף עלה עור שער ספר ערב רבי עבר דבר אות טעם רבים שעה עצם שמשון'))
NEED3=set(toks('ארץ מעשה עשו מלך דין סדר חיים מים כבוד דרך זמן לילה קול זרע שמים'))
for k in list(FORMS):
    if len(k)==1 and k[0] in BLOCK: del FORMS[k]
DF=collections.Counter(); RES=[]
for o in P:
    ws=toks(o['he']); h,f=find(ws); RES.append((ws,h,f)); DF.update(h.keys())
N=len(P); ByN={t['id']:t for t in G['terms']}
out=[]; tot=0
for o,(ws,h,f) in zip(P,RES):
    sc=sorted(((tid,c*math.log(N/DF[tid])) for tid,c in h.items() if DF[tid]<0.35*N),key=lambda z:-z[1])
    single={tid for k,ids in FORMS.items() if len(k)==1 and k[0] in NEED3 for tid in ids}
    keep=[(tid,round(s,1)) for tid,s in sc if (h[tid]>=3 if tid in single else (h[tid]>=2 or DF[tid]<0.04*N))][:12]
    o['concepts']=[[tid,h[tid],' '.join(ws[max(0,f[tid]-5):f[tid]+7])] for tid,_ in keep]; tot+=len(keep)
with gzip.open('passages_c.jsonl.gz','wt') as fo:
    for o in P: fo.write(json.dumps(o,ensure_ascii=False)+'\n')
print('concept entries',tot,'terms used',len(DF))
import random; random.seed(1)
for o in random.sample(P,4): print(o['ref'],'|',[ByN[c[0]]['en'] for c in o['concepts']])
