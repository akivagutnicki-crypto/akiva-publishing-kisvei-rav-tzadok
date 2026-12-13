# Build an offline index of Sefaria titles (with their aliases) and which sections/segments have text.
import zipfile,json,gzip,re,pickle,glob
ZIPS=glob.glob('/home/claude/zips/*.zip')
alias={}      # lowercased alias -> canonical title
struct={}     # title -> {'depth':d,'addr':[...], 'sec': {tuple(prefix): count_of_children}}
def walk(arr,prefix,sec,depth):
    if depth==0: return
    if not isinstance(arr,list): return
    n=0
    for i,x in enumerate(arr):
        if x in ('',None,[],{}): continue
        if isinstance(x,list):
            if any(y not in ('',None,[]) for y in (x if depth>1 else [x])):
                walk(x,prefix+(i,),sec,depth-1); n+=1
        else: n+=1
    if n: sec[prefix]=n
for zp in ZIPS:
    z=zipfile.ZipFile(zp); names=z.namelist()
    texts={}
    for nm in names:
        m=re.match(r'texts/([^/]+)/Hebrew/(.+)\.json$',nm)
        if m: texts.setdefault(m.group(1),[]).append(nm)
    for nm in names:
        if not nm.startswith('schemas/'): continue
        slug=nm[8:-5]; s=json.loads(z.read(nm)); title=s['title']; sch=s.get('schema',{})
        for t in [title]+[x['text'] for x in sch.get('titles',[]) if x.get('lang')=='en']: alias.setdefault(t.lower(),title)
        if sch.get('nodeType')!='JaggedArrayNode' or slug not in texts: 
            struct.setdefault(title,{'depth':None,'addr':None,'sec':{}}); continue
        depth=sch['depth']; sec={}
        for tn in texts[slug][:3]:
            try: t=json.loads(z.read(tn))['text']
            except Exception: continue
            s2={}; walk(t,(),s2,depth)
            for k,v in s2.items(): sec[k]=max(sec.get(k,0),v)
        struct[title]={'depth':depth,'addr':sch.get('addressTypes'),'sec':sec}
    print(zp.split('/')[-1],len(struct))
# genre corpus: segment refs as strings
genre=set(); gtitles={}
with gzip.open('/home/claude/zips/genre-corpus.jsonl.gz','rt') as h:
    for l in h:
        d=json.loads(l); genre.add(d['ref']); gtitles[d['title']]=d.get('genre')
print('genre refs',len(genre),'titles',len(gtitles))
pickle.dump({'alias':alias,'struct':struct,'genre':genre,'gtitles':gtitles},open('/tmp/claude-0/links/index.pkl','wb'))
