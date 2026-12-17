"""Supersede only the 448 interlinear Peri Tzadik sections in the supplied Word editions."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SITE=Path('dist')
LIB=SITE/'library'
MCP=SITE/'mcp-data'
import lzma, urllib.parse as up
from collections import Counter,defaultdict
REV='pt-parsha-20261217-v1'
TITLE='Peri Tzadik'
SLUG='peri-tzadik'
DIR=LIB/'data'/SLUG
SRC=Path('sources/akiva/overlays/pri-parsha-20261217')
# Sections, previous notes, Word notes, Sefaria and Reader links, ID prefix, Word and extract digests.
CONFIG={
  "vayikra": [
    123,
    3328,
    3244,
    5543,
    937,
    "V",
    "f261fb943adb76f1465432ed53a3728766a7c8d197512d7e683bb6ccdf4d8512",
    "0f5f3f3b7af6edb0a2912b1dce225b75e02e38db544851ec67f83a781ecfb346"
  ],
  "bamidbar": [
    162,
    3828,
    4060,
    6505,
    1342,
    "B",
    "8e4c0b2cdc1b32014c6079d2630aa3794c065fa1d857298fe130a9ce223174b2",
    "fb075234543b30294b7363b061e6ee551a9edc1a2eadf168a437ce0e2236624b"
  ],
  "devarim": [
    163,
    3999,
    3993,
    6622,
    3147,
    "D",
    "d3282dc6cab61aa3576b750a40316d2641f56c1a93843d6eda8739f56f6c5af8",
    "08730017c8891923ac3d1fc05180c46f64d496c50ba9ba1179847150b36138c2"
  ]
}
IDS=[*range(5000,5427),*range(3706,3727)]
def sep(ref):return ':'
WEB='https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/'
def read(p):return json.loads(p.read_bytes())
def write(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
def tidy(s):return re.sub(r'[ \t\u00a0]+',' ',s).strip()
def plain(s):return tidy(html.unescape(re.sub(r'<[^>]*>', '',re.sub(r'<br\s*/?>','\n',s,flags=re.I))))
def key(s):return re.sub('[^א-ת]','',s)
def digest(b):return hashlib.sha256(b).hexdigest()
def leaves(root):
    if root.get('children'):
        for child in root['children']:yield from leaves(child)
    elif 'ref' in root:yield root
def without_notes(rows):
    return [{k:v for k,v in row.items() if k not in ('footnotes','sourceVolume')} for row in rows]
def norm(s):return re.sub('[^א-תA-Za-z0-9]','',s)
def expand(k,maps):
    sections,old,N,ext,internal,code,sha,compressed=CONFIG[k]
    blob=(SRC/k/'notes.json.xz').read_bytes()
    assert digest(blob)==compressed
    data=json.loads(lzma.decompress(blob))
    assert data['sha256']==sha and data['volume']==k
    assert len(data['sections'])==sections and len(data['notes'])==N
    assert set(x[0] for x in data['notes'])==set(range(sections))
    lengths,positions=maps['positions'][k]
    assert len(lengths)==sections and len(positions)==N
    rules=maps[k]
    corrected=rules['sefaria']
    used=set()
    specific=rules['internal-specific']
    targets=set()
    numbers=Counter()
    notes=[]
    for n,(i,he,en,pos,rank,count,runs) in enumerate(data['notes'],1):
        assert norm(he) and 0<=pos<=len(en) and 0<=rank<count
        rich=[];sources=[];occ=Counter()
        for run in runs:
            s=run[0]
            d={'text':s}
            if len(run)>1:
                if run[1]&1:d['bold']=True
                if run[1]&2:d['italic']=True
            if len(run)==3:
                url=run[2]
                if url.startswith(WEB+'library/'):
                    url='#'+url.split('#',1)[1]
                    assert url.startswith('#/read/')
                    key=f'{n}|{url}|{s}'
                    if key in specific:targets.add(key)
                    ref=specific.get(key,rules['internal'].get(url,up.unquote(url[7:]).replace('_',' ')))
                    url='#/read/'+up.quote(ref.replace(' ','_'),safe=",:'-()_")
                    con=url
                    numbers['internal']+=1
                    if ref in maps['missing']:numbers['unavailable']+=1
                else:
                    assert url.startswith('https://www.sefaria.org/')
                    path=up.unquote(up.urlsplit(url).path[1:]).replace('_',' ')
                    book,_,loc=path.partition('.')
                    ref=(book+' '+loc.replace('.',':')).strip()
                    q=f'{n}|{ref}|{s}'
                    occ[q]+=1
                    for key in [q+'|'+str(occ[q]),q,f'{n}|{ref}']:
                        if key in corrected:
                            used.add(key)
                            ref=corrected[key]
                            url='https://www.sefaria.org/'+up.quote(ref.replace(' ','_'),safe=",:'-()_")
                            numbers['refinements']+=1
                            break
                    con='https://www.sefaria.org/api/links/'+up.quote(ref,safe='')+'?with=all'
                    numbers['external']+=1
                assert not re.search(r'[\s<>"]',url) and ref.strip(),url
                d.update(href=url,readerRef=ref)
                sources.append(dict(ref=ref,url=url,connectionsUrl=con,role='source',readerRef=ref))
            rich.append(d)
        sid='PT'+code+'26-'+f'{n:04d}'
        p=dict(language='en',text=''.join(r['text'] for r in rich),rich=rich)
        assert p['text']
        f=dict(sourceId=sid,number=n,placementId=sid+'-1',kind='source',paragraphs=[p],sources=sources,
               nativeConnections=[],provenance={'edition':REV,'printedNumber':n})
        notes.append(dict(section=i,he=he,en=en,enPrefix=en[:pos],rank=rank,count=count,position=positions[n-1],length=lengths[i],note=f))
    assert used==set(corrected),(k,'unused Sefaria rules',len(set(corrected)-used),sorted(set(corrected)-used)[:6])
    assert targets==set(specific),(k,'unused Reader rules',sorted(set(specific)-targets)[:6])
    assert ext==numbers['external'] and internal==numbers['internal'],numbers
    print(k,sections,N,dict(numbers),flush=True)
    data['notes']=notes
    return data
def render_test(data):
    # Exercise the actual Reader's link sanitizer and note renderer, including
    # every repeated link, with the text and source locations from the DOCX.
    js=(LIB/'index.html').read_text()
    start=js.index('function readingFootnote(')
    end=js.index('const inlineFootnoteMarker',start)
    program='const esc = value => String(value);\n'+js[start:end]+"""
    const notes = JSON.parse(require('fs').readFileSync(0, 'utf8'));
    let links = 0;
    for(const {note} of notes){
        const out = readingFootnote(note,0);
        for (const s of note.sources) {
            if(!out.includes('href="'+s.url+'" data-reader-ref="'+s.readerRef+'"')) throw Error('Route missing on note '+note.number+' '+s.url);
        }
        links += (out.match(/ data-reader-ref=/g)||[]).length;
        if(out.includes('data-source-external=')) throw Error('External-only link on note '+note.number);
    }
    if(links!==notes.reduce((n,x)=>n+x.note.sources.length,0)) throw Error('Incorrect link count '+links);
    console.log('PASS: '+links+' source spans render with in-app Reader references.');
    """
    # The production shell carries a large list of approved source URLs.
    # A single command-line argument can exceed Linux's 128 KiB limit.
    with TemporaryDirectory() as tmp:
        script=Path(tmp)/'reader-render-check.cjs'
        script.write_text(program)
        subprocess.run(['node',str(script)],input=json.dumps(data['notes']),text=True,check=True)

def patch_shell(scope,maps):
    refs=json.dumps(sorted(scope),ensure_ascii=True)
    missing=json.dumps(maps['missing'],ensure_ascii=True)
    for p in (LIB/'index.html',LIB/'open/index.html'):
        if not p.is_file():continue
        s=p.read_text()
        anchor='const editionDataUrl = url => '
        if p.parent.name=='open' and anchor not in s:continue
        if REV in s:continue
        assert s.count(anchor)==1
        rule="(url.startsWith('data/cited/') || url.startsWith('data/peri-tzadik/') || url === 'data/files.json' || url === 'data/catalog.json' || url === 'data/parallels/peri-tzadik.json') ? url + '?edition="+REV+"' : "
        s=s.replace(anchor,anchor+rule,1)
        pat=r'async function mountConnectedIdeas\(\s*data,\s*sectionElement\s*\)\s*\{'
        guard="const ptWordSections = new Set("+refs+");\n"
        s,count=re.subn(pat,lambda m:guard+m[0]+"\n  if (data.phrases && ptWordSections.has(data.sectionRef)) return;",s,count=1)
        assert count==1 and 'sourceAnchor.dataset.readerRef' in s
        hook="const primary = {sourceRef:ref, category:'Cited source', sourceUrl};"
        assert s.count(hook)==1 and 'link.ykFolio' in s
        # Keep unavailable citations inside the source panel without substituting a different passage.
        fix=r"""
  if (ptWordSections.has(String(context?.originRef || '').replace(/:\d+$/, ''))) {
    if (/^Zohar [1-3]:\d+[ab]$/.test(ref)) primary.ykFolio=ref;
    const unavailable = sourceUrl.startsWith('#/read/') && MISSING_REFS.some(r => sourceConnections.normalizeRef(r) === ref);
    const wholeBook = sourceUrl.startsWith('https://www.sefaria.org/') && !/\d/.test(ref);
    if (context.ykNote && (unavailable || wholeBook)) {
      c.innerHTML='<div class="eyebrow">Source and connections</div><section class="link-item source-head full"><strong>'+esc(ref)+'</strong><p class="connection-status"></p><div class="acts"><a target="_blank" rel="noopener noreferrer"></a></div><h4>From the Pri Tzaddik footnote</h4><p lang="en" dir="ltr">'+esc(context.ykNote)+'</p></section>';
      c.querySelector('.connection-status').textContent=unavailable?'This edition has no confirmed match for the cited passage.':'The source link identifies the work as a whole.';
      const link=c.querySelector('.acts a');
      link.href=unavailable?'https://www.sefaria.org/search?q='+encodeURIComponent(ref):sourceUrl;
      link.textContent=unavailable?'Search Sefaria for this citation ↗':'Browse the work on Sefaria ↗';
      return;
    }
  }
"""
        s=s.replace(hook,hook+fix.replace('MISSING_REFS',missing),1)
        p.write_text(s)
    p=LIB/'sw.js';s=p.read_text()
    if REV not in s:
        tick=chr(96)
        anchor='const SHELL = '+tick
        assert s.count(anchor)==1
        start=s.index(anchor)+len(anchor)
        end=s.index(tick,start)
        p.write_text(s[:end]+'-'+REV+s[end:])
    assert REV in (LIB/'index.html').read_text()
    script=max(re.findall(r'<script[^>]*>(.*?)</script>',(LIB/'index.html').read_text(),flags=re.S),key=len)
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'reader.mjs'
        path.write_text(script)
        subprocess.run(['node','--check',str(path)],check=True)

def update_cited(links,sections):
    """Reconcile only reverse references that point to this sefer."""
    folder=LIB/'data/cited'
    if not folder.exists():return
    requested={}
    for section in sections:
        for item in links.get(section,[]):
            a,r=item.get('a'),item.get('r')
            if not a or not r or not a.startswith(section+sep(section)):continue
            book=re.sub(r'\s+\d[\dab:\-–]*$','',r)
            slug=re.sub('[^a-z0-9]+','-',book.lower()).strip('-')
            if not slug or slug=='index' or len(slug)>180:continue
            requested.setdefault(slug,{}).setdefault(r,set()).add(a)
    index=folder/'index.json'
    registered=set(read(index)) if index.exists() else set()
    updated=0
    for slug in sorted({p.stem for p in folder.glob('*.json') if p!=index} | set(requested)):
        p=folder/(slug+'.json')
        if p.exists():
            raw=p.read_bytes()
            if slug not in requested and TITLE.encode() not in raw:continue
            original=json.loads(raw)
        else:original={}
        if not isinstance(original,dict):continue
        out={}
        for ref,values in original.items():
            if not isinstance(values,list):
                out[ref]=values
                continue
            v=[x for x in values if not (isinstance(x,str) and x.rpartition(':')[0] in sections and x.rpartition(':')[2].isdigit())]
            if v or not values:out[ref]=v
        for ref,items in requested.get(slug,{}).items():
            out.setdefault(ref,[]).extend(sorted(items))
        if out!=original:
            write(p,out);updated+=1
            registered.add(slug)
    if index.exists() and registered!=set(read(index)):write(index,sorted(registered))
    print('Reconciled reverse citations for this book in',updated,'index files.')

def equivalent(x,h,e):
    # The DOCX and Reader have the same bilingual sequence. The printed
    # Hebrew can use plene or defective spelling, e.g. הקודש / הקדש.
    he,en=norm(x['he']),norm(x['en'])
    a,b=norm(h),norm(e)
    # Reviewed at the same ordinal in the same section. The body keeps
    # its printed abbreviations while the new notes give the full citations.
    variants={
        'PTB26-0415':('כמושכתוברותחקת','כמושכתוברותחקת','aswritteninBamidbarRabbahChukas','aswritteninRusChukas'),
        'PTB26-1583':('כמושכתובשםפרשתגה','כמושכתובשםפרשהגה','asiswrittenthereBereishisRabbah35','asiswrittenthereBereishisRabbah35'),
        'PTD26-3976':('שמותלאיג','שםלאיג','ibid3113','ibid3113')
    }
    if variants.get(x['note']['sourceId'])==(he,a,en,b):return True
    def consonants(s):return re.sub('[וי]','',s)
    return (he==a and en==b) or (en==b and consonants(he)==consonants(a) and bool(consonants(he)))
def place(rowset,ref,notes,edition,links):
    rows=copy.deepcopy(rowset)
    before=0
    old=set();old_ids=set();anchors=set()
    sequence=[]
    ordinal=0
    for row in rows:
        prior=row.pop('footnotes',[])
        before+=len(prior)
        if prior:row.pop('sourceVolume',None)
        if 'p' not in row:
            assert not prior
            continue
        ordinal+=1
        anchor=ref+':'+str(row.get('n') or ordinal)
        for n in prior:
            old.update((anchor,s.get('ref')) for s in n.get('sources',[]))
            old_ids.update(v for v in [n.get('sourceId'),n.get('placementId')] if v)
        anchors.update((anchor,s['ref']) for s in row.get('connections',[]) if s.get('ref'))
        for k,(h,e) in enumerate(row['p']):
            assert 'footnote-marker' not in h+e
            for target in re.findall(r'data-ref="([^"]+)"',h+e):
                anchors.add((anchor,html.unescape(target)))
            h,e=plain(h),plain(e)
            sequence.append((anchor,row,k,h,e))
    keep=[]
    for item in links:
        pair=(item.get('a'),item.get('r'))
        if item.get('kind')=='word-source' or any(item.get(key) in old_ids for key in ['sourceId','placementId','noteId']):continue
        if pair not in anchors and (pair in old or item.get('c')=='Other'):continue
        keep.append(item)
    seen={(l.get('a'),l.get('r')) for l in keep}
    for x in notes:
        f=copy.deepcopy(x['note'])
        assert len(sequence)==x['length'] and 0<=x['position']<len(sequence),(ref,len(sequence),x['length'])
        a,row,k,h,e=sequence[x['position']]
        if (norm(x['he']),norm(x['en']))!=(norm(h),norm(e)):
            print('Spelling check',ref,f['number'],x['position'],x['he'][:85],h[:85],x['en'][:65],e[:65],flush=True)
        assert equivalent(x,h,e),(ref,f['number'],x['position'],x['he'][:65],h[:65])
        pre=x['enPrefix']
        if pre==x['en']:pre=e
        elif not e.startswith(pre):
            boundary=[j for j in range(len(e)+1) if norm(e[:j])==norm(pre)]
            assert boundary,(ref,f['number'],pre,e)
            pre=e[:min(boundary,key=lambda j:abs(j-len(pre)))]
        assert norm(pre)==norm(x['enPrefix']) or (pre==e and x['enPrefix']==x['en'])
        assert h and len(h.encode('utf-16-le'))==len(h)*2
        f.update(phraseIndex=k,heCharOffset=len(h),heWord=len(h.split()),heAnchorPrefix=h,enCharOffset=len(pre),enAnchorPrefix=pre)
        row.setdefault('footnotes',[]).append(f)
        row['sourceVolume']=edition
        for item in f['sources']:
            r=item['ref']
            if (a,r) in seen:continue
            seen.add((a,r))
            keep.append(dict(a=a,r=r,c='Primary Sources',kind='word-source',sourceUrl=item['url']))
    for row in rows:
        if row.get('footnotes'):
            row['footnotes'].sort(key=lambda n:(n['phraseIndex'],n['heCharOffset'],n['number']))
    assert without_notes(rows)==without_notes(rowset)
    return rows,before,keep
def run(mode,volumes,maps):
    scope={s for data in volumes.values() for s in data['sections']}
    assert len(scope)==len(IDS)==448
    if mode=='local':
        patch_shell(scope,maps)
        for k,data in volumes.items():
            write(Path(k)/'payload.json',data)
            render_test(data)
        ls=[x for x in volumes['vayikra']['notes'] if x['section']==0]
        rows,num,routes=place(read(Path('5000.json')),volumes['vayikra']['sections'][0],ls,'test',[])
        assert num==25 and [n['number'] for row in rows for n in row.get('footnotes',[])]==list(range(1,len(ls)+1))
        print('PASS: Vayikra 1,',num,'previous notes,',len(ls),'incoming notes.')
        return
    toc=read(DIR/'toc.json')
    indexed={int(l['id']):l for l in leaves(toc['toc']) if l.get('id') is not None and str(l['id']).isdigit() and int(l['id']) in IDS}
    assert len(indexed)==448,('Missing IDs',set(IDS)-set(indexed))
    routes=read(DIR/'links.json') if (DIR/'links.json').exists() else {}
    paths=[];expected={};counts=Counter();targets=iter(IDS)
    # Report every unverified position together before changing any book.
    if mode=='apply':
        baseline={}
        failures=[]
        for file_id,(ref,items) in zip(IDS,((ref,[x for x in data['notes'] if x['section']==i]) for data in volumes.values() for i,ref in enumerate(data['sections'])),strict=True):
            original=read(DIR/f'{file_id}.json')
            baseline[ref]=sum(len(row.get('footnotes',[])) for row in original)
            pairs=[(plain(h),plain(e)) for row in original for h,e in row.get('p',[])]
            assert len(pairs)==items[0]['length'],(ref,len(pairs),items[0]['length'])
            for x in items:
                h,e=pairs[x['position']]
                if not equivalent(x,h,e):
                    failures.append((ref,x['note']['number'],x['position'],x['he'][:90],h[:90],x['en'][:90],e[:90]))
        for err in failures[:80]:print('Check pair',err,flush=True)
        assert not failures,('Unverified phrases',len(failures))
    for k,data in volumes.items():
        by_section=defaultdict(list)
        for n in data['notes']:by_section[n['section']].append(n)
        before=0;seen=[];old_expected=CONFIG[k][1]
        for i,ref in enumerate(data['sections']):
            file_id=next(targets)
            leaf=indexed[file_id]
            assert leaf['ref']==ref and leaf.get('sep',':')==':',(file_id,ref,leaf['ref'])
            path=DIR/f'{file_id}.json'
            paths.append(path)
            rows=read(path)
            if mode=='apply':
                leaf['footnoteEdition']=REV
                edition='Akiva Publishing, Pri Tzaddik '+k.title()+' Word footnotes, December 2026'
                rows,num,routes[ref]=place(rows,ref,by_section[i],edition,routes.get(ref,[]))
                before+=num
                write(path,rows)
            assert leaf['footnoteEdition']==REV
            linked={(l.get('a'),l.get('r')) for l in routes[ref]}
            ordinal=0
            for row in rows:
                if 'p' not in row:
                    assert not row.get('footnotes')
                    continue
                ordinal+=1
                a=ref+':'+str(row.get('n') or ordinal)
                assert a not in expected,a
                expected[a]=[]
                counts['pairs']+=len(row['p'])
                for n in row.get('footnotes',[]):
                    num=n['number']
                    x=data['notes'][num-1]
                    assert i==x['section'] and all(n[f]==v for f,v in x['note'].items()),(ref,num)
                    h,e=map(plain,row['p'][n['phraseIndex']])
                    assert h==n['heAnchorPrefix'] and n['heCharOffset']==len(h) and equivalent(x,h,e)
                    assert e[:n['enCharOffset']]==n['enAnchorPrefix'] and (norm(n['enAnchorPrefix'])==norm(x['enPrefix']) or (n['enAnchorPrefix']==e and x['enPrefix']==x['en']))
                    assert all((a,s['ref']) in linked for s in n['sources'])
                    expected[a].append([str(num),plain(n['paragraphs'][0]['text']),n['phraseIndex'],'h',len(h)])
                    counts['links']+=len(n['sources'])
                    seen.append(num)
        assert seen==list(range(1,CONFIG[k][2]+1)),(k,len(seen),[(i,a) for i,a in enumerate(seen,1) if i!=a][:8])
        if mode=='apply':
            # Later annotations can make the published count differ from the initial
            # overlay. Confirm removal against the actual locked Pages artifact.
            assert before==sum(baseline[ref] for ref in data['sections'])
            if before!=old_expected:print('Live count versus historical manifest',k,before,old_expected)
            print('Replaced',before,'old notes with',len(seen),'new Word notes in',k,flush=True)
        else:render_test(data)
    assert len(expected)==742 and counts=={'pairs':113751,'links':24096},(len(expected),counts)
    if mode=='apply':
        write(DIR/'toc.json',toc)
        write(DIR/'links.json',routes)
        update_cited(routes,scope)
        patch_shell(scope,maps)
        print('PASS: All 448 sections matched. Original Hebrew and English body preserved.')
    elif mode=='audit':audit(expected,scope,paths)
    else:raise ValueError(mode)

def audit(expected,scope,paths):
    index=MCP/'text'/f'{SLUG}.json'
    info=read(index)
    parts=[index.with_name(SLUG+f'.part{i}.json') for i in range(1,info.get('parts',0)+1)] or [index]
    found=set()
    for part in parts:
        for p in read(part)['paras']:
            a=p['r']
            if 'p' not in p or a.rpartition(':')[0] not in scope:continue
            assert a in expected and a not in found,('Unexpected paragraph',a,part.name)
            found.add(a)
            notes=p.get('f',[])
            assert len(notes)==len(expected[a]),(a,len(notes),len(expected[a]))
            for actual,wanted in zip(notes,expected[a]):
                assert str(actual[0])==wanted[0] and actual[2:]==wanted[2:],(a,actual[0],actual[2:],wanted[0],wanted[2:])
                assert actual[1].split()==wanted[1].split(),(a,actual[0],'Search text mismatch')
    assert found==set(expected),(len(found),'missing search paragraphs',sorted(set(expected)-found)[:4])
    paths+=[DIR/'toc.json',DIR/'links.json']
    for archive in ['books/'+SLUG+'.zip','rav-tzadok-library.zip']:
        with ZipFile(LIB/'downloads'/archive) as z:
            for path in paths:
                assert z.read(str(path.relative_to(LIB)))==path.read_bytes(),path
    old=read(Path('new-books-baseline.json'))['files']
    touched={str(p.relative_to(SITE)) for p in paths}
    for name,sha in old.items():
        if re.match(r'^library/data/[^/]+/(?:toc|\d+(?:-\d+)*)\.json$',name) and name not in touched:
            assert digest((SITE/name).read_bytes())==sha,name
    watch=['library/index.html','library/sw.js','library/data/catalog.json','library/data/files.json','library/downloads/index.json','mcp-data/text/'+SLUG+'.json']+sorted(touched)
    print('PASS: 11,297 new placements, all previous notes gone. Search and ZIPs checked. All other text files unchanged.')
    write(Path('pri-parsha-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
def live():
    pending=read(Path('pri-parsha-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?ptparshaverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 448 Pri Tzaddik sections, 11,297 notes, Connections index, TOC, version, caching, downloads index, search text.')
            return
        print('Waiting for publication:',len(pending),list(pending)[:4],flush=True)
        time.sleep(10)
    raise RuntimeError('Publication still pending: '+str(list(pending)[:10]))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='live':live()
    else:
        if mode=='local':SRC=Path('.')
        blob=(SRC/'links.json.xz').read_bytes()
        assert digest(blob)=='1ef31c6131b456069a6d5f4add85f855f38954965223fa51c434b806a4dc824f'
        maps=json.loads(lzma.decompress(blob))
        positions=(SRC/"positions.json.xz").read_bytes()
        assert digest(positions)=="b790624a76192a4aaf41460b02d85725e4e84f1ffda956ed6f5e42dc50a8c8cc"
        maps["positions"]=json.loads(lzma.decompress(positions))
        run(mode,{k:expand(k,maps) for k in CONFIG},maps)
