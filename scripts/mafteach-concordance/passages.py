# Every passage of every sefer in the reader (and Mei HaShiloach from the checked snapshot), with its headings.
import json,re,os,html,gzip
D='/home/claude/akiva-publishing-kisvei-rav-tzadok/dist/library/data/'
SNAP='/home/claude/akiva-publishing-kisvei-rav-tzadok/editorial/snapshots/mei-live/mcp-data/text/mei-hashiloach.json'
SKIP={'beshuvah-vanachat','gibor-bashtikah','omed-baperetz','tekhelet-min-hayam','vayita-eshel','mei-hashiloach-yahrzeit-supplement','rabbi-yehuda-leib-eiger-biography'}
CORP={"R' Tzadok HaKohen":'rt','Izhbitz':'ir'}
NIK=re.compile(r'[֑-ׇ]')
def plain(s): return html.unescape(re.sub(r'<[^>]+>',' ',s or ''))
def heb_of(item):
    if isinstance(item,str): return plain(item)
    p=item.get('p')
    if isinstance(p,str): return plain(p)
    if isinstance(p,list): return ' '.join(plain(x[0] if isinstance(x,list) else x) for x in p if (x[0] if isinstance(x,list) else x))
    return ''
cat=json.load(open(D+'catalog.json'))
OUT=[]
for b in cat:
    slug=b['slug']
    if slug in SKIP or not os.path.exists(D+slug+'/toc.json'): continue
    corp='pt' if slug=='peri-tzadik' else CORP.get(b.get('group'),'ir')
    t=json.load(open(D+slug+'/toc.json')); ents=[]
    def w(n,trail):
        if isinstance(n,dict):
            tt=trail+[x for x in [n.get('he') or n.get('en')] if x]
            if 'ref' in n and 'id' in n: ents.append((n,trail))
            for v in n.get('children',[]) if isinstance(n.get('children'),list) else []: w(v,tt)
            for k,v in n.items():
                if k!='children' and isinstance(v,(list,dict)): w(v,tt)
        elif isinstance(n,list):
            for v in n: w(v,trail)
    w(t,[])
    seen=set()
    for n,trail in ents:
        if n['ref'] in seen: continue
        seen.add(n['ref'])
        sh=n.get('shape'); title=[x for x in [n.get('he'),n.get('en')] if x]
        files=[(f"{D}{slug}/{n['id']}-{k}.json",f"{n['ref']} {k}") for k in range(1,len(sh)+1)] if isinstance(sh,list) else [(f"{D}{slug}/{n['id']}.json",n['ref'])]
        for f,ref in files:
            if not os.path.exists(f): continue
            try: data=json.load(open(f))
            except Exception: continue
            if not isinstance(data,list): data=[data]
            numbered=bool(re.search(r'\d$',ref))
            heads=[]; cur=None
            def flush():
                if cur and cur['he'].strip(): OUT.append(cur)
            for item in data:
                if isinstance(item,dict) and 'h' in item and 'p' not in item:
                    heads.append(plain(item['h']).strip()); continue
                he=heb_of(item)
                if not he.strip(): continue
                pref = ref if numbered else f"{ref}:{item.get('n', len(heads)+1) if isinstance(item,dict) else 1}"
                if cur and cur['ref']==pref:
                    cur['he']+=' '+he; cur['heads']+= [h for h in heads if h not in cur['heads']]
                else:
                    flush(); cur=dict(book=b['title'],slug=slug,c=corp,ref=pref,sec=n['ref'],title=title,trail=trail,heads=list(heads),he=he)
                heads=[]
            flush()
# Mei HaShiloach (Volumes I and II) from the checked Hebrew snapshot
m=json.load(open(SNAP))
for p in m['paras']:
    mm=re.match(r'(Mei HaShiloach, Volume I{1,2}, .+?)(?: (\d+))?$',p['r'])
    if not mm: continue
    he=' '.join(x[0] for x in p['p'] if x and x[0])
    if he.strip(): OUT.append(dict(book='Mei HaShiloach',slug='mei-hashiloach',c='ir',ref=p['r'],sec=mm.group(1),title=[mm.group(1).split(', ')[-1]],trail=[],heads=[h for h in [p.get('h'),p.get('h2')] if h],he=plain(he)))
with gzip.open('passages.jsonl.gz','wt') as f:
    for o in OUT: f.write(json.dumps(o,ensure_ascii=False)+'\n')
import collections
C=collections.Counter(o['book'] for o in OUT)
print(len(OUT),'passages;',sum(len(o['heads']) for o in OUT),'headings')
for k,v in sorted(C.items()): print(f'  {k}: {v}')
