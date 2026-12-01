import json,gzip,re,math,collections,sys
exec(open('concepts.py').read().split("P=[json.loads")[0])
sys.argv=['x']; T=open('/home/claude/mft/topics.py').read().split("if __name__")[0]; exec(T.replace("E_=json.load(open('extract.json'))",""))
R='/home/claude/akiva-publishing-kisvei-rav-tzadok/'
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
BLOCK=set(toks('זאת כתב אני אנכי בית לשון טוב פנים שנה לבן מדבר סוף עלה עור שער ספר ערב רבי עבר דבר אות טעם רבים שעה עצם שמשון'))
NEED3=set(toks('ארץ מעשה עשו מלך דין סדר חיים מים כבוד דרך זמן לילה קול זרע שמים'))
for k in list(FORMS):
    if len(k)==1 and k[0] in BLOCK: del FORMS[k]
G=json.load(open(R+'sources/mafteach/glossary.json')); nid=max(t['id'] for t in G['terms'])+1
NEW=json.load(open('new_terms.json'))
HE_ID={t['he']:t['id'] for t in G['terms']}
for t in NEW:
    if t['he'] in HE_ID: t['id']=HE_ID[t['he']]; t['existing']=True    # already a heading of the index: its forms feed that heading
    else: t['id']=nid; nid+=1
NF=collections.defaultdict(set)
for t in NEW:
    for f in t['forms']:
        w=tuple(f.split())
        if w: NF[w].add(t['id'])
NEWBY={t['id']:t for t in NEW}
def findnew(ws):
    hits=collections.Counter(); first={}
    for i,w in enumerate(ws):
        for p in PRE:
            if p and not w.startswith(p): continue
            b=w[len(p):]
            if len(b)<2: continue
            for L in (1,2,3,4,5,6):
                if i+L>len(ws): break
                key=(b,)+tuple(ws[i+1:i+L])
                for tid in NF.get(key,()): hits[tid]+=1; first.setdefault(tid,i)
    return hits,first
PFX='(?:ו|ה|ב|ל|מ|ש|כ|וה|וב|ול|ומ|וש|של|שה|מה|דה|ד)?'
W=lambda *xs: re.compile(PFX+'(?:'+'|'.join(xs)+')')
CO=[('בלעם ובלק',W('בלעמ'),W('בלק')),('עמלק והמן',W('עמלק'),W('המנ')),('ישמעאל ועשו (אדום)',W('ישמעאל'),W('עשו','אדומ')),
    ('תורה שבכתב ותורה שבעל פה',W('שבכתב'),W('שבעלפה','פה')),('מדת הדין ומדת הרחמים',W('הדינ'),W('הרחמימ')),('השתדלות ובטחון',W('השתדלות'),W('בטחונ','ביטחונ')),
    ('שבת וימי המעשה (שבת בלי יגיעה)',W('שבת','שבתות'),W('המעשה','החול')),('מקום הידיעה ומקום הבחירה (אצילות ועשיה)',W('אצילות','הידיעה'),W('עשיה','הבחירה'))]
FIRST=re.compile(r'(?:\S*נזכר|\S*נאמר|\S*נמצא|\S*כתיב|\S*מוזכר)(?: \S+){0,6} (?:\S*תחלה|ראשונה|לראשונה|ראשונ|פעמ ראשונה)(?: \S+){0,12} \S*(?:שרש|שורש)')
NEW.append(dict(kind='topic',type='concept',he='הנזכר ראשונה בתורה הוא שורשו',forms=[],en='What is first mentioned in the Torah is its root (shoresh)',ashk=['first mention is the shoresh','shoresh','the first time it is mentioned'],sef=['shoresh'],seed=True,id=max(t['id'] for t in NEW)+1))
NEWBY[NEW[-1]['id']]=NEW[-1]
SID={t['he']:t['id'] for t in NEW}
P=[json.loads(l) for l in gzip.open('passages_c.jsonl.gz','rt')]
RES=[]; DF=collections.Counter()
for o in P:
    ws=toks(o['he']); h,f=findnew(ws)
    # the names Havayah and Elokim discussed together in one passage
    hv=[i for i,w in enumerate(ws) if re.fullmatch(r'(ו|ב|ל|מ|ש|וב|של)?(הויה|הוי)',w)]
    el=[i for i,w in enumerate(ws) if re.fullmatch(r'(ו|ב|ל|מ|ש|וב|של|ה)?(אלקימ|אלהימ)',w)]
    if hv and el:
        sid=next(t['id'] for t in NEW if t['he'].startswith('שם הוי'))
        h[sid]+=min(len(hv),len(el)); f.setdefault(sid,min(hv[0],el[0]))
    # pairs he discusses together: both in one passage
    for label,A,B in CO:
        ia=[i for i,w in enumerate(ws) if A.fullmatch(w)]; ib=[i for i,w in enumerate(ws) if B.fullmatch(w)]
        if ia and ib:
            sid=SID[label]; h[sid]+=min(len(ia),len(ib)); f.setdefault(sid,min(ia[0],ib[0]))
    # "what is first mentioned in the Torah is its root": mention + first + root within a few words
    j=' '.join(ws)
    for m in FIRST.finditer(j):
        sid=SID['הנזכר ראשונה בתורה הוא שורשו']; h[sid]+=1; f.setdefault(sid,len(j[:m.start()].split()))
    RES.append((ws,h,f)); DF.update(h.keys())
N=len(P)
def heading_terms(h):
    ids=list(match2(h)) if re.search('[A-Za-z]',h) else []
    ws=toks(h); hh,_=find(ws); ids+= [t for t,_ in hh.most_common(3)]
    nh,_=findnew(ws); ids+= [t for t,_ in nh.most_common(2)]
    out=[]
    for i in ids:
        if i not in out: out.append(i)
    return out[:3]
def match2(h):
    L_=lat(h); hits=collections.Counter()
    for k,ids in V.items():
        if ' '+k+' ' in L_:
            for i in ids: hits[i]+=len(k)
    if not hits: return []
    top=hits.most_common(1)[0][1]
    return [i for i,s in hits.most_common(3) if s>=0.6*top]
ENT=[]; firstsec=set()
PART={'rt':'axr','pt':'axp','ir':'axi'}
FINAL={'כ':'ך','מ':'ם','נ':'ן','פ':'ף','צ':'ץ'}
def finw(t): return ' '.join(w[:-1]+FINAL.get(w[-1],w[-1]) if w else w for w in t.split())
def E(**k):
    if 'nt' in k: k['t']=finw(k['t'])
    k['t']=re.sub(r'\(\s*[,.]?\s*\)','',k['t']).strip()
    k['id']=f"ax-{len(ENT)+1}"; ENT.append(k)
def split_he_en(s):
    he=' '.join(re.findall(r'[֐-׿"\'״׳ ]{3,}',s)).strip(); en=re.sub(r'[֐-׿]+','',s).strip(' —-|:\n')
    return (he or en), (en if he else '')
for o,(ws,h,f) in zip(P,RES):
    r=[[o['book'],o['ref']]]; v=PART[o['c']]
    if v=='axi' and o['slug'] in ('sidrei-taharot-kelim','sidrei-taharot-ohalot','sod-yesharim','torat-emet','imrei-emet','mei-hashiloach'): v='axj'   # second Izhbitz-Radzin part, each under 10 MB
    base=dict(v=v,c=o['c'],p=0,ax=1,r=r)
    # 1. the passage itself: its opening words, under its section title (the table of contents)
    title=' — '.join(str(x) for x in o['title'][:2] if isinstance(x,str)) or o['sec']
    E(**base,x='t',Th='פתיחת הקטע — opening words',t=' '.join(NIK.sub('',o['he']).split()[:16]),e=title)
    # 2. the sefer's table of contents and headings
    heads=list(o['heads'])
    if o['sec'] not in firstsec:
        firstsec.add(o['sec']); heads=[x for x in o['title'] if x]+heads
    for hd in heads[:6]:
        if isinstance(hd,(list,tuple)): hd=' — '.join(str(x) for x in hd if x)
        if not isinstance(hd,str) or not hd.strip(): continue
        t_,e_=split_he_en(hd)
        ids=heading_terms(hd)
        if ids:
            for k,tid in enumerate(ids): E(**base,x='t',T=tid,t=t_,e=e_ or None,hd=1)
        else: E(**base,x='t',Th='כותרות הספר — headings of the sefer',t=t_,e=e_ or None,hd=1)
    # 3. concepts of the index found in the passage (strongest ten)
    for tid,cnt,snip in o['concepts'][:10]:
        E(**base,x='t',T=tid,t=snip,n=cnt,nt=1)
    # 4. his recurring phrases and concepts (all of the named ones; the strongest six phrases)
    sc=sorted(((tid,c*math.log(N/DF[tid])) for tid,c in h.items()),key=lambda z:-z[1])
    seeds=[tid for tid,_ in sc if NEWBY[tid].get('seed')]; phr=[tid for tid,_ in sc if not NEWBY[tid].get('seed')][:6]
    for tid in seeds+phr:
        i=f[tid]; E(**base,x='t',T=tid,t=' '.join(ws[max(0,i-5):i+8]),n=h[tid],nt=1)
for e in ENT:
    if e.get('e') is None: e.pop('e',None)
terms=[{k:v for k,v in t.items() if k not in ('forms','auto','seed','existing')}|{'he_raw':[f for f in t['forms'] if f!=' '.join(toks(t['he']))][:6]} for t in NEW if not t.get('existing')]
for t,src in zip(terms,[x for x in NEW if not x.get('existing')]):
    if src.get('auto'): t['note']='recurring phrase (automatic concordance)'
json.dump(terms,open(R+'sources/mafteach/concordance-terms.json','w'),ensure_ascii=False,separators=(',',':'))
with gzip.open(R+'sources/mafteach/concordance.jsonl.gz','wt',compresslevel=9) as fo:
    for e in ENT: fo.write(json.dumps(e,ensure_ascii=False,separators=(',',':'))+'\n')
c=collections.Counter(('contents' if e.get('Th','').startswith('פתיחת') else 'heading' if e.get('hd') else 'phrase/named' if e.get('T') in NEWBY else 'concept') for e in ENT)
print(len(ENT),c, 'seed hits',{NEWBY[t]['he'][:20]:DF[t] for t in NEWBY if NEWBY[t].get('seed')})
