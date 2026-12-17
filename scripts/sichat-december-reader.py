"""Replace only the notes of Sichat Shedim and Sichat Malakhei HaSharet in the live Reader."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SITE=Path('dist')
LIB=SITE/'library'
MCP=SITE/'mcp-data'
REV='sichat-20261217-v1'
# title, Reader ID prefix, Word file digest, section count, original placements,
# new Word notes, internal links, external sources handled by Connections.
CONFIG={
    'sichat-shedim': ('Sichat Shedim','SSW26-', 'cbdd1d397413df2a8658719c189cf3564387293fba2f94c15f93ec68a50ecd28',2,114,127,38,203),
    'sichat-malakhei-hasharet': ('Sichat Malakhei HaSharet','SMW26-', 'b1e5c5c1de8859634357dcc8ffdd4e5b7da2f3adcda40986744db98d27cee8d0',8,920,500,140,978),
}
def select(slug):
    global SLUG,DIR,EDITION,INPUT,TITLE,PREFIX,SHA,SECTIONS,OLD,N,INT,EXT
    SLUG=slug
    TITLE,PREFIX,SHA,SECTIONS,OLD,N,INT,EXT=CONFIG[slug]
    DIR=LIB/'data'/SLUG
    EDITION='Akiva Publishing, '+TITLE+' December 2026 Word footnotes'
    INPUT=Path('sources/akiva/overlays')/(SLUG+'-dec2026.json.gz')
def sep(ref):return ' ' if ', ' in ref else ':'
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
def files(data):
    mapping={}
    for leaf in leaves(read(DIR/'toc.json')['toc']):
        if leaf.get('depth',1)==1:
            mapping[leaf['ref']]=str(leaf['id'])+'.json'
        else:
            assert leaf['depth']==2 and len(leaf['shape'])>=1
            for i,count in enumerate(leaf['shape'],1):
                if count:mapping[leaf['ref']+' '+str(i)]=str(leaf['id'])+'-'+str(i)+'.json'
    assert set(mapping)==set(data['sections']),(list(mapping),data['sections'])
    for ref in data['sections']:yield ref,DIR/mapping[ref]
def without_notes(rows):
    return [{k:v for k,v in row.items() if k not in ('footnotes','sourceVolume')} for row in rows]
def validate_input(data):
    assert data['revision']==REV and data['sha256']==SHA
    assert len(data['sections'])==SECTIONS and {x['section'] for x in data['notes']}==set(range(SECTIONS))
    assert [x['note']['number'] for x in data['notes']]==list(range(1,N+1))
    urls=[]
    for x in data['notes']:
        n=x['note']
        assert x['ref'].startswith(data['sections'][x['section']]) and key(x['he'])
        assert n['sourceId']==PREFIX+'%04d'%n['number'] and n['placementId']==n['sourceId']+'-1'
        p,=n['paragraphs']
        assert p['text']==''.join(r['text'] for r in p['rich']) and p['text']
        assert [(r['href'],r['readerRef']) for r in p['rich'] if 'href' in r]==[(s['url'],s['ref']) for s in n['sources']]
        urls.extend(s['url'] for s in n['sources'])
    assert len(urls)==INT+EXT and all(urls)
    assert sum(u.startswith('#/read/') for u in urls)==INT
    assert sum(u.startswith('https://www.sefaria.org/') for u in urls)==EXT
    assert not re.search(r'chatgpt\.com|account_id=|libfile_',json.dumps(data))
def patch_shell(data):
    for p in (LIB/'index.html',LIB/'open/index.html'):
        if not p.is_file():continue
        s=p.read_text()
        anchor='const editionDataUrl = url => '
        if p.parent.name=='open' and anchor not in s:continue
        if REV in s:continue
        assert s.count(anchor)==1
        rule="(url.startsWith('data/cited/') || url.startsWith('data/sichat-shedim/') || url.startsWith('data/sichat-malakhei-hasharet/') || url === 'data/files.json' || url === 'data/parallels/sichat-shedim.json' || url === 'data/parallels/sichat-malakhei-hasharet.json') ? url + '?edition="+REV+"' : "
        s=s.replace(anchor,anchor+rule,1)
        # Supplemental connected-idea markers must not supplement this edition.
        pat=r'async function mountConnectedIdeas\(\s*data,\s*sectionElement\s*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (['Sichat Shedim','Sichat Malakhei HaSharet'].some(t => data.book === t || String(data.sectionRef || '').startsWith(t))) return;",s,count=1)
        assert count==1
        assert 'sourceAnchor.dataset.readerRef' in s
        # Allow the Reader to try the first paragraph if a whole Zohar
        # folio could not be previewed by either source provider.
        hook="const primary = {sourceRef:ref, category:'Cited source', sourceUrl};"
        assert hook in s and 'link.ykFolio' in s
        s=s.replace(hook,hook+r"""
  if (['Sichat Shedim','Sichat Malakhei HaSharet'].some(t => String(context?.originRef || '').startsWith(t)) && /^Zohar [1-3]:\d+[ab]$/.test(ref)) primary.ykFolio=ref;
  // The Word citation gives the dictionary title without an address.
  if (ref === 'Sefer HaShorashim' && String(context?.originRef || '').startsWith('Sichat Malakhei HaSharet') && context.ykNote && sourceUrl === 'https://www.sefaria.org/Sefer_HaShorashim') {
    c.innerHTML='<div class="eyebrow">Source and connections</div><section class="link-item source-head full"><strong>Sefer HaShorashim</strong><p class="connection-status">This footnote cites the dictionary as a whole. It also cites Radak on Isaiah 43:7.</p><div class="acts"><a href="https://www.sefaria.org/Sefer_HaShorashim" target="_blank" rel="noopener noreferrer">Browse the dictionary on Sefaria ↗</a><button type="button">Read Radak on Isaiah 43:7</button></div><h4>From the Sichat Malakhei HaSharet footnote</h4><p lang="en" dir="ltr">'+esc(context.ykNote)+'</p></section>';
    c.querySelector('button').onclick=()=>openSourceStudy('Radak on Isaiah 43:7',{...context,footnoteQuote:null,ykNote:null},sefariaUrl('Radak on Isaiah 43:7'));
    return;
  }
""",1)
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
def apply(data):
    all_links=read(DIR/'links.json') if (DIR/'links.json').is_file() else {}
    before=0
    for i,(ref,path) in enumerate(files(data)):
        rows=read(path)
        saved=without_notes(rows)
        old=set()
        old_ids=set()
        records={}
        anchors=set()
        ordinal=0
        for row in rows:
            prior=row.pop('footnotes',[])
            before+=len(prior)
            if prior:row.pop('sourceVolume',None)
            if 'p' not in row:continue
            ordinal+=1
            anchor=ref+sep(ref)+str(row.get('n') or ordinal)
            for n in prior:
                old.update((anchor,s.get('ref')) for s in n.get('sources',[]))
                old_ids.update(v for v in [n.get('sourceId'),n.get('placementId')] if v)
            anchors.update((anchor,s['ref']) for s in row.get('connections',[]) if s.get('ref'))
            for k,(h,e) in enumerate(row['p']):
                assert 'footnote-marker' not in h+e
                for target in re.findall(r'data-ref="([^"]+)"',h+e):
                    anchors.add((anchor,html.unescape(target)))
                records.setdefault(anchor,[]).append((row,k,plain(h),plain(e)))
        keep=[]
        for item in all_links.get(ref,[]):
            pair=(item.get('a'),item.get('r'))
            if item.get('kind')=='word-source' or any(item.get(key) in old_ids for key in ['sourceId','placementId','noteId']):continue
            if pair not in anchors and (pair in old or item.get('c')=='Other'):continue
            keep.append(item)
        seen={(l.get('a'),l.get('r')) for l in keep}
        for x in data['notes']:
            if x['section']!=i:continue
            f=copy.deepcopy(x['note'])
            choices=records.get(x['ref'],[])
            # Verify the whole bilingual pair. A Hebrew clause can contain an
            # em dash or Latin text, so do not infer its boundary from a dash.
            def signature(h,e):return re.sub('[^א-תA-Za-z0-9]','',h+e)
            hits=[v for v in choices if signature(v[2],v[3])==x['pair']]
            if not hits:hits=[v for v in choices if key(v[2])==key(x['he'])]
            assert hits,(x['ref'],f['number'],x['phrase'],x['he'][:70],len(choices))
            if len(hits)>1:
                hits=[v for v in hits if v[1]==x['phrase']]
            assert len(hits)==1,(f['number'],x['ref'],len(hits))
            row,k,h,e=hits[0]
            en=x['enPrefix'] if e.startswith(x['enPrefix']) else e
            assert h and len(h.encode('utf-16-le'))==len(h)*2
            pos=len(h)
            f.update(phraseIndex=k,heCharOffset=pos,heWord=len(h[:pos].split()),heAnchorPrefix=h[:pos],enCharOffset=len(en),enAnchorPrefix=en)
            row.setdefault('footnotes',[]).append(f)
            row['sourceVolume']=EDITION
            for item in f['sources']:
                a,r=x['ref'],item['ref']
                if (a,r) in seen:continue
                seen.add((a,r))
                keep.append(dict(a=a,r=r,c='Primary Sources',kind='word-source',sourceUrl=item['url']))
        for row in rows:
            if row.get('footnotes'):
                row['footnotes'].sort(key=lambda n:(n['phraseIndex'],n['heCharOffset'],n['number']))
        all_links[ref]=keep
        assert without_notes(rows)==saved
        write(path,rows)
    assert before==OLD,(SLUG,before,OLD)
    write(DIR/'links.json',all_links)
    toc=read(DIR/'toc.json')
    toc.pop('footnoteImportInfo',None)
    toc['footnoteEdition']=REV
    toc['footnoteImportInfo']={'edition':EDITION,'notes':N,'placements':N,'sectionsWithNotes':SECTIONS,
        'sourceLinks':INT+EXT,'numbering':f'Original Word numbers 1–{N}, placed by cited Hebrew text'}
    update_cited(all_links,data['sections'])
    write(DIR/'toc.json',toc)
    print('Replaced',before,'previous footnotes with',N,'Word notes in',TITLE,'. All Hebrew and English body records preserved.')
    patch_shell(data)
    validate(data)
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
            v=[x for x in values if not (isinstance(x,str) and any(x.startswith(s+sep(s)) and x[len(s)+1:].isdigit() for s in sections))]
            if v or not values:out[ref]=v
        for ref,items in requested.get(slug,{}).items():
            out.setdefault(ref,[]).extend(sorted(items))
        if out!=original:
            write(p,out);updated+=1
            registered.add(slug)
    if index.exists() and registered!=set(read(index)):write(index,sorted(registered))
    print('Reconciled reverse citations for this book in',updated,'index files.')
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
def validate(data):
    seen=[]
    routes=read(DIR/'links.json')
    for i,(ref,path) in enumerate(files(data)):
        rows=read(path)
        assert all(n['sourceId'].startswith(PREFIX) for row in rows for n in row.get('footnotes',[]))
        linked={(item['a'],item['r']) for item in routes[ref] if 'a' in item and 'r' in item}
        for row in rows:
            for n in row.get('footnotes',[]):
                x=data['notes'][n['number']-1]
                assert i==x['section'] and n['phraseIndex']==x['phrase'] and all(n[k]==v for k,v in x['note'].items())
                h,e=map(plain,row['p'][n['phraseIndex']])
                assert h[:n['heCharOffset']]==n['heAnchorPrefix'] and n['heCharOffset']==len(h) and (key(x['he'])==key(h) or re.sub('[^א-תA-Za-z0-9]','',h+e)==x['pair'])
                assert e[:n['enCharOffset']]==n['enAnchorPrefix']
                assert all((x['ref'],s['ref']) in linked for s in n['sources'])
                seen.append(n['number'])
    assert seen==list(range(1,N+1))
    assert len({(x['ref'],x['phrase']) for x in data['notes']})==N
    print(f'PASS: {TITLE}, {SECTIONS} sections and {N} Word notes, all Word IDs accounted for and matched to Hebrew phrases.')
def audit(data):
    validate(data)
    render_test(data)
    paras=read(MCP/'text'/f'{SLUG}.json')['paras']
    assigned=[]
    for p in paras:
        for num,text,k,side,offset in p.get('f',[]):
            assigned.append(int(num))
            x=data['notes'][int(num)-1]
            assert p['r']==x['ref'],(num,p['r'],x['ref'])
            assert tidy(text)==plain(x['note']['paragraphs'][0]['text']),num
            assert side=='h' and offset==len(p['p'][k][0]) and (key(p['p'][k][0])==key(x['he']) or re.sub('[^א-תA-Za-z0-9]','',''.join(p['p'][k]))==x['pair'])
    assert assigned==list(range(1,N+1))
    paths=[path for ref,path in files(data)]+[DIR/'toc.json',DIR/'links.json']
    for archive in ['books/'+SLUG+'.zip','rav-tzadok-library.zip']:
        with ZipFile(LIB/'downloads'/archive) as z:
            for path in paths:
                assert z.read(str(path.relative_to(LIB)))==path.read_bytes(),path
    old=read(Path('new-books-baseline.json'))['files']
    for name,sha in old.items():
        if re.match(r'^library/data/[^/]+/(?:toc|\d+(?:-\d+)*)\.json$',name) and not any(name.startswith('library/data/'+slug+'/') for slug in CONFIG):
            assert digest((SITE/name).read_bytes())==sha,name
    watch=['library/index.html','library/sw.js','library/data/catalog.json','library/data/files.json','library/downloads/index.json','mcp-data/text/'+SLUG+'.json']+[str(p.relative_to(SITE)) for p in paths]
    print('PASS: previous notes absent, Reader, search and both ZIPs checked. All other book texts and tables of contents untouched.')
    return {name:digest((SITE/name).read_bytes()) for name in watch}
def live():
    pending=read(Path('sichat-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?sichatverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 10 sections of Sichat Shedim and Sichat Malakhei HaSharet, 627 notes, Connections index, TOC, version, caching, downloads index, search text.')
            return
        print('Waiting for publication:',list(pending),flush=True)
        time.sleep(10)
    raise RuntimeError('Publication still pending: '+str(list(pending)))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='live':live()
    else:
        proof={}
        for slug in CONFIG:
            select(slug)
            data=json.loads(gzip.decompress(INPUT.read_bytes()))
            validate_input(data)
            if mode=='apply':apply(data)
            elif mode=='audit':proof.update(audit(data))
            elif mode!='check':raise ValueError(mode)
        if mode=='audit':write(Path('sichat-reader-proof.json'),proof)
