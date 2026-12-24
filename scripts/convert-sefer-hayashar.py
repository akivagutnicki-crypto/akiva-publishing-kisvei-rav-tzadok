"""Sefer HaYashar (Akiva Publishing 7x10 interior, linked edition, December 2026) -> reader source.
usage: convert-sefer-hayashar.py LINKED.docx CITATIONS.json REPO
Every Hebrew phrase, English gloss, commentary paragraph and footnote is taken from the Word master and compared with it."""
import sys,re,json,gzip,zipfile,html,collections
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}';R='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
DOCX,CITES,REPO=sys.argv[1:4]
EDITION='sefer-hayashar-edition-2026-12'
z=zipfile.ZipFile(DOCX);P=etree.XMLParser(huge_tree=True)
body=etree.fromstring(z.read('word/document.xml'),P)[0]
fns={f.get(W+'id'):f for f in etree.fromstring(z.read('word/footnotes.xml'),P)}
rels={r.get('Id'):r.get('Target') for r in etree.fromstring(z.read('word/_rels/footnotes.xml.rels'))}
def url(ref):
    b,a=re.match(r'^(.*?)(?: (\d+[ab]?(?::\d+)*(?:-\d+[ab]?(?::\d+)*)?))?$',ref).groups()
    u=b.replace(' ','_').replace('?','%3F').replace("'",'%27').replace('[','%5B').replace(']','%5D')
    return 'https://www.sefaria.org/'+u+('.'+a.replace(':','.') if a else '')
REF={}
for n in json.load(open(CITES)).values():
    for c in n['citations']+([n['connection']] if n.get('connection') else []):
        if c.get('ref'): REF[url(c['ref'])]=c['ref']
def ref_of(u):
    "the reference a master link points to; links corrected in the master itself are read from their address"
    if u in REF: return REF[u]
    from urllib.parse import unquote
    m=re.match(r'^https://www\.sefaria\.org/([^.]+)\.([\dab.:-]+)$',u); assert m,u
    r=unquote(m[1]).replace('_',' ')+' '+m[2].replace('.',':'); assert url(r)==u,u
    print('link taken from the master:',r); REF[u]=r; return r
def prop(r,n):
    c=r.find(W+'rPr/'+W+n)
    if c is None: return None
    x=c.get(W+'val'); return '1' if x is None else x
on=lambda r,n: prop(r,n) not in (None,'0','false')
rt=lambda r: ''.join(t.text or '' for t in r.iter(W+'t'))
txt=lambda p: ''.join(t.text or '' for t in p.iter(W+'t'))
BIDI=re.compile('[\u200e\u200f\u202a-\u202e\u2066-\u2069]')
tidy=lambda s: re.sub(r'\s+',' ',BIDI.sub('',s)).strip()
def kind(p):
    pp=p.find(W+'pPr')
    if pp is None: return None
    st=pp.find(W+'pStyle'); st=st.get(W+'val') if st is not None else ''
    if st.startswith('Heading'): return st
    jc=pp.find(W+'jc'); jc=jc.get(W+'val') if jc is not None else ''
    r=p.find('.//'+W+'r'); col=prop(r,'color') if r is not None else ''; sz=prop(r,'sz') if r is not None else ''
    if pp.find(W+'shd') is not None: return 'box-title' if jc=='center' else 'box'
    if jc=='both' and pp.find(W+'bidi') is not None: return 'text'
    if jc=='center' and pp.find(W+'pBdr') is not None: return 'banner' if col=='4A3B20' else 'range'
    if jc=='center' and col=='6E5A36': return 'sub' if on(r,'i') else 'hesub'
    if jc=='center' and sz=='24': return 'gate-en'
    if jc=='both' and sz=='21': return 'intro'
    raise SystemExit('Unknown paragraph: '+txt(p)[:80])
count=0; used=[]
def note(fid,phrase):
    global count
    count+=1; used.append(fid); paras=[]; sources=[]; seen=set()
    for p in fns[fid].findall(W+'p'):
        rich=[]
        for r in p.iter(W+'r'):
            t=rt(r)
            if not t: continue
            run={'text':t}
            if on(r,'b'): run['bold']=True
            if on(r,'i'): run['italic']=True
            h=r.getparent()
            if h.tag==W+'hyperlink':
                run['href']=u=rels[h.get(R+'id')]; ref_of(u)
                if u not in seen: seen.add(u); sources.append({'ref':REF[u],'url':u,'role':'source'})
            k=lambda x:{a:b for a,b in x.items() if a!='text'}
            if rich and k(rich[-1])==k(run): rich[-1]['text']+=t
            else: rich.append(run)
        if rich: rich[0]['text']=rich[0]['text'].lstrip()
        rich=[x for x in rich if x['text']]
        assert ''.join(x['text'] for x in rich)==txt(p).lstrip()
        paras.append({'text':''.join(x['text'] for x in rich),'rich':rich})
    return {'number':count,'sourceId':f'SY-{count:04d}','placementId':f'SY-{count:04d}-1','phraseIndex':phrase,'kind':'source',
            'paragraphs':paras,'sources':sources,'provenance':{'edition':'Akiva Publishing 7x10 edition (December 2026)','printedNumber':count}}
def finish(item,notes):
    if notes:
        item['footnotes']=notes; con={}
        for n in notes:
            for s in n['sources']: con.setdefault(s['ref'],{'ref':s['ref'],'url':s['url']})
        if con: item['connections']=list(con.values())
    return item
def interlinear(p):
    pairs=[]; state='new'; notes=[]; pend=[]
    raw=''
    for r in p.findall(W+'r'):
        f=r.find(W+'footnoteReference')
        if f is not None: pend.append((f.get(W+'id'),len(pairs)-1)); continue
        t=rt(r); raw+=t
        if t.strip()=='—':
            state={'he':'en','en':'gap'}.get(state,state); continue
        heb=bool(re.search('[א-ת]',t)) and prop(r,'rtl')=='1'
        if heb and state!='he':                       # a new Hebrew phrase opens a new pair
            if pairs and pairs[-1][0] and not pairs[-1][1].strip(): pairs[-1][0]+=' — '   # a dash inside the Hebrew phrase
            else: pairs.append(['',''])
            state='he'
        elif not pairs: pairs.append(['','']); state='en'
        elif state=='gap': state='en'; pairs[-1][1]+=' — '
        pairs[-1][0 if state=='he' else 1]+=(t if state=='he' else ('<i>'+html.escape(t,quote=False)+'</i>' if on(r,'i') and t.strip() else html.escape(t,quote=False)))
    norm=lambda s: re.sub(r'[\s—]','',BIDI.sub('',s))
    assert norm(''.join(a+re.sub('<[^>]+>','',html.unescape(b)) for a,b in pairs))==norm(raw),raw[:80]
    pairs=[[tidy(a),tidy(b)] for a,b in pairs]
    for fid,j in pend:
        n=note(fid,max(j,0)); he=pairs[max(j,0)][0]; en=html.unescape(re.sub('<[^>]+>','',pairs[max(j,0)][1]))
        if he: n.update(heCharOffset=len(he),heAnchorPrefix=he,heWord=len(he.split()),enCharOffset=min(1,len(en)),enAnchorPrefix=en[:1])
        else: n.update(marker='en',enCharOffset=len(en),enAnchorPrefix=en)
        notes.append(n)
    return finish({'p':pairs,'keepPairs':True},notes)
def prose(p):
    "an English commentary or introduction paragraph; its notes sit in the English, where the print has them"
    out='';plain='';marks=[]
    for r in p.findall(W+'r'):
        f=r.find(W+'footnoteReference')
        if f is not None: marks.append((f.get(W+'id'),len(plain))); continue
        t=BIDI.sub('',rt(r))
        if not plain: t=re.sub(r'^\s*(•\s*)?','',t)
        t=re.sub(r'[ \u00a0]{2,}',' ',t)
        if plain.endswith(' '): t=t.lstrip(' ')
        if not t: continue
        plain+=t; h=html.escape(t,quote=False)
        if on(r,'i'): h='<i>'+h+'</i>'
        if on(r,'b'): h='<b>'+h+'</b>'
        out+=h
    out=out.replace('</b><b>','').replace('</i><i>','')
    notes=[]
    for fid,k in marks:
        n=note(fid,0); n.update(marker='en',enCharOffset=k,enAnchorPrefix=plain[:k]); notes.append(n)
    return finish({'p':[['',out]],'keepPairs':True},notes)
HE_NUM='אבגדהוזחטיכלמנסעפצ'
def gem(n):
    s=''
    for v,c in ((100,'ק'),(90,'צ'),(80,'פ'),(70,'ע'),(60,'ס'),(50,'נ'),(40,'מ'),(30,'ל'),(20,'כ')):
        while n>=v: s+=c; n-=v
    if n in(15,16): return s+('טו' if n==15 else 'טז')
    if n>=10: s+='י'; n-=10
    return s+(' אבגדהוזחט'[n].strip())
def ungem(s): return sum({**{c:i+1 for i,c in enumerate('אבגדהוזחט')},**dict(zip('יכלמנסעפצקרשת',[10,20,30,40,50,60,70,80,90,100,200,300,400]))}[c] for c in s)
def label(t):
    "printed heading -> (section number(s) or None, title)"
    t=tidy(t)
    for pat,f in ((r'^Section (\d+)(?::| —) (.+)$',lambda m:m[1]),(r'^§§? ?([\d–]+(?: \(Part \d\))?)(?: ·|:) (.+)$',lambda m:m[1]),
                  (r'^§ (\d+) \([א-ת]+\) — (.+)$',lambda m:m[1]),(r'^§ [א-ת]+ \((\d+)\) — (.+)$',lambda m:m[1]),(r'^§ ([א-ת]+) — (.+)$',lambda m:str(ungem(m[1])))):
        m=re.match(pat,t)
        if m: return f(m),m[2]
    assert '§' not in t,t
    return None,t
sections=[]; groups=[]; cur=None; gate=None; ghe=''; pendh=[]
def leaf(key,en,he):
    global cur
    cur={'key':key,'en':en,'he':he,'sep':':','items':[{'h':h} for h in pendh]}; pendh.clear()
    sections.append(cur); groups[-1]['keys'].append(key)
def add(item):
    item['n']=sum('p' in i for i in cur['items'])+1; cur['items'].append({k:item[k] for k in ('n','p','keepPairs','footnotes','connections') if k in item})
topic=comm=0; started=False; g=-1
for p in body:
    if p.tag!=W+'p': continue
    k=None
    if not started:
        pp=p.find(W+'pPr/'+W+'pStyle')
        if pp is None or pp.get(W+'val')!='Heading1': continue
        started=True
    k=kind(p); t=tidy(txt(p))
    if k=='Heading1': g+=1; topic=comm=0; ghe=t; continue
    if k=='gate-en':
        gname='Introduction' if g==0 else f'Gate {g}'; gate=t; groups.append({'en':t,'he':ghe,'keys':[]}); continue
    if k=='range': rng=t; continue
    if k=='intro':
        leaf(f'{gname}, Opening','Opening' if g else 'Opening Discourse',ghe+', פְּתִיחָה')
        if g: cur['items'].append({'h':'\n'+rng})
        # soft paragraph breaks inside the introduction
        for part in txt(p).split('\n\n'):
            if tidy(part): add({'p':[['',html.escape(tidy(part),quote=False)]],'keepPairs':True})
        assert not p.findall('.//'+W+'footnoteReference'); continue
    if k=='banner': pendh.append(t); continue
    if k=='Heading2':
        topic+=1; num,title=label(t)
        he=f'סִימָן {gem(int(num))}' if num and num.isdigit() else f'סִימָנִים {gem(int(num.split("–")[0]))}–{gem(int(num.split("–")[1]))}' if num and '–' in num else f'סִימָן {gem(int(re.match(chr(92)+"d+",num)[0]))}, חֵלֶק ב' if num else f'עִנְיָן {gem(topic)}'
        leaf(f'{gname}, Topic {topic}',(('§§ ' if '–' in num else '§ ')+num+' · ' if num else '')+title,f'{ghe}, {he}'); continue
    if k=='sub': cur['items'].append({'h':'\n'+t}); continue
    if k=='hesub': cur['he']=re.sub(r'^§ [א-ת]+ — ',lambda m:'סִימָן '+m[0][2:],t); continue
    if k=='box-title':
        if t.startswith('In-Depth Commentary: '):
            comm+=1; leaf(f'{gname}, Commentary {comm}','Commentary: '+t.split(': ',1)[1],f'{ghe}, בֵּאוּר {gem(comm)}')
        else: cur['items'].append({'h':t})
        continue
    if k=='box' and pendh:                             # a note under a banner, before the next titled section
        comm+=1; h=pendh.pop(); leaf(f'{gname}, Commentary {comm}',h,f'{ghe}, בֵּאוּר {gem(comm)}')
    add(interlinear(p) if k=='text' else prose(p))
assert not pendh
# automatic links in the running text, reviewed one by one: the exact passage verified in the footnote to the same words
FIX={('Gate 2, Commentary 3',4):{'Tikkunei Zohar 24b:2-26a:7':'Tikkunei Zohar 25b:12-15'},('Gate 3, Commentary 1',10):{'Zohar, Pinchas 39:214-40:230':'Zohar, Pinchas 40:225-226'},
     ('Gate 5, Commentary 5',4):{'Zohar, Bereshit 83:235-86:248':'Zohar, Bereshit 86:247-258'},('Gate 5, Commentary 6',6):{'Zohar, Vayechi':'Zohar, Vayechi 32:299-303'},
     ('Gate 7, Commentary 1',10):{'Zohar, Nasso 3:17-4:24':'Zohar, Nasso 4:28'},('Gate 15, Topic 2',7):{'Zohar, Bo':None}}
for (key,n),fix in FIX.items():
    hit=[i for s in sections if s['key']==key for i in s['items'] if i.get('n')==n]; assert len(hit)==1,key
    hit[0]['linkCorrections']=fix
ids=[f for f in fns if int(f)>0]
assert len(used)==len(set(used))==len(ids)==1799,(len(used),len(ids))
npar=sum('p' in i for s in sections for i in s['items']); npairs=sum(len(i['p']) for s in sections for i in s['items'] if 'p' in i)
D='sources/akiva/sefer-hayashar-edition/'
import os; os.makedirs(f'{REPO}/{D}',exist_ok=True)
with open(f'{REPO}/{D}Sefer_HaYashar.json.gz','wb') as fh: fh.write(gzip.compress(json.dumps(sections,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0))
src={'title':'Sefer HaYashar','heTitle':'ספר הישר','language':'he','versionTitle':'Akiva Publishing interlinear edition with commentary and source notes (December 2026)','versionSource':'','license':'© Akiva Publishing',
 'categories':['Jewish Thought','Rabbeinu Tam'],'akiva':True,'interlinear':True,'editionId':EDITION,
 'editionNote':f'Sefer HaYashar, attributed to Rabbeinu Tam: the Introduction and all eighteen Gates, phrase-by-phrase vocalized Hebrew with English, commentary, and {count} source notes numbered as in the print edition.',
 'downloads':[],'sectionCount':len(sections),'sectionsFiles':[D+'Sefer_HaYashar.json.gz'],'tocGroups':groups}
json.dump(src,open(f'{REPO}/sources/akiva/Sefer_HaYashar.json','w'),ensure_ascii=False)
json.dump({'sefer-hayashar':{'file':'sources/akiva/Sefer_HaYashar.json','title':'Sefer HaYashar','group':'Rabbeinu Tam',
 'desc':'The classic work of mussar and machshavah attributed to Rabbeinu Tam, on loving, fearing and serving Hashem: the Introduction and all eighteen Gates. Phrase-by-phrase interlinear edition with commentary, source notes and parallels.',
 'sections':len(sections),'paragraphs':npar,'pairs':npairs,'notes':count}},open(f'{REPO}/{D}books.json','w'),ensure_ascii=False)
print(len(sections),'sections',npar,'paragraphs',npairs,'pairs',count,'notes',sum(len(n['sources']) for s in sections for i in s['items'] for n in i.get('footnotes',[])),'links')
