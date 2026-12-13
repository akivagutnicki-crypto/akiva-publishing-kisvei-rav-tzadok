# Add: complex-schema titles (node paths), the source-texts and genre segment refs, and the repo's Sefaria exports of Rav Tzadok's works.
import zipfile,json,gzip,re,pickle,glob,os
I=pickle.load(open('/tmp/claude-0/links/index.pkl','rb'))
alias,struct=I['alias'],I['struct']
exec(open('/tmp/claude-0/links/build_index.py').read().split('for zp in ZIPS')[0].split('ZIPS=')[0])  # nothing heavy
def walk(arr,prefix,sec,depth):
    if depth==0 or not isinstance(arr,list): return
    n=0
    for i,x in enumerate(arr):
        if x in ('',None,[],{}): continue
        if isinstance(x,list): walk(x,prefix+(i,),sec,depth-1); n+=1
        else: n+=1
    if n: sec[prefix]=n
def nodes(sch,path):
    # yield (titlepath, depth, addr) for jagged leaves of a complex schema
    if sch.get('nodeType')=='JaggedArrayNode' or 'depth' in sch and 'nodes' not in sch:
        yield path, sch.get('depth'), sch.get('addressTypes'); return
    for n in sch.get('nodes',[]):
        t=[x['text'] for x in n.get('titles',[]) if x.get('lang')=='en' and x.get('primary')] or [n.get('title') or n.get('key','')]
        key=n.get('key') or (n.get('title') or t[0])
        yield from ((p,d,a) for p,d,a in nodes(n, path+[(t[0] if not n.get('default') else '', key)]))
def get(text,keys):
    for k in keys:
        if not isinstance(text,dict): return None
        text=text.get(k, text.get('') if k=='default' else None)
    return text
added=0
for zp in glob.glob('/home/claude/zips/*.zip'):
    z=zipfile.ZipFile(zp); names=z.namelist(); texts={}
    for nm in names:
        m=re.match(r'texts/([^/]+)/Hebrew/(.+)\.json$',nm)
        if m: texts.setdefault(m.group(1),[]).append(nm)
    for nm in names:
        if not nm.startswith('schemas/'): continue
        slug=nm[8:-5]; s=json.loads(z.read(nm)); title=s['title']; sch=s.get('schema',{})
        if sch.get('nodeType')=='JaggedArrayNode' or slug not in texts: continue
        try: tx=json.loads(z.read(texts[slug][0]))['text']
        except Exception: continue
        for path,depth,addr in nodes(sch,[]):
            if not depth: continue
            names_=[p[0] for p in path if p[0]]; keys=[p[1] if p[0] else '' for p in path]
            t=tx
            for k in keys:
                if not isinstance(t,dict): t=None; break
                t=t.get(k) if k in t else t.get('')
            if t is None: continue
            full=', '.join([title]+names_); sec={}; walk(t,(),sec,depth)
            struct[full]={'depth':depth,'addr':addr,'sec':sec}; added+=1
print('complex nodes',added)
refs=set()
with gzip.open('/home/claude/zips/source-texts.jsonl.gz','rt') as h:
    for l in h: refs.add(json.loads(l)['ref'])
print('source-text refs',len(refs))
# Rav Tzadok works exported from Sefaria (repo)
rt={}
for f in glob.glob('/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/sefaria/*.json'):
    j=json.load(open(f)); rt[j.get('title')]=j
print('rt titles',list(rt)[:20])
I.update({'srcrefs':refs,'rt':{k:None for k in rt}})
pickle.dump(I,open('/tmp/claude-0/links/index.pkl','wb'))
