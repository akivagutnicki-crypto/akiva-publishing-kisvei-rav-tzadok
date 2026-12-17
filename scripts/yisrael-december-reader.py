"""Replace only the notes of Yisrael Kedoshim in a preserved live Reader."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SLUG='yisrael-kedoshim'
SITE=Path('dist')
LIB=SITE/'library'
DIR=LIB/'data'/SLUG
MCP=SITE/'mcp-data'
REV='yk-20261216-007cfc1c'
EDITION='Akiva Publishing, Yisrael Kedoshim December 2026 Word footnotes'
INPUT=Path('sources/akiva/overlays/yisrael-kedoshim-dec2026.json.gz')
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
            assert leaf['depth']==2 and len(leaf['shape'])==10
            for i,count in enumerate(leaf['shape'],1):
                if count:mapping[leaf['ref']+' '+str(i)]=str(leaf['id'])+'-'+str(i)+'.json'
    assert set(mapping)==set(data['sections']),(list(mapping),data['sections'])
    for ref in data['sections']:yield ref,DIR/mapping[ref]
def without_notes(rows):
    return [{k:v for k,v in row.items() if k not in ('footnotes','sourceVolume')} for row in rows]
def validate_input(data):
    assert data['revision']==REV and data['sha256']=='007cfc1c7625feafed8e166f2077a5507e5a2befa4212172d888d6719bbf704f'
    assert len(data['sections'])==10 and {x['section'] for x in data['notes']}==set(range(10))
    assert [x['note']['number'] for x in data['notes']]==list(range(1,579))
    urls=[]
    for x in data['notes']:
        n=x['note']
        assert x['ref'].startswith(data['sections'][x['section']]) and key(x['he'])
        assert n['sourceId']=='YKW26-%04d'%n['number'] and n['placementId']==n['sourceId']+'-1'
        p,=n['paragraphs']
        assert p['text']==''.join(r['text'] for r in p['rich']) and p['text']
        assert [(r['href'],r['readerRef']) for r in p['rich'] if 'href' in r]==[(s['url'],s['ref']) for s in n['sources']]
        urls.extend(s['url'] for s in n['sources'])
    assert len(urls)==2804 and all(urls)
    assert sum(u.startswith('#/read/') for u in urls)==426
    assert sum(u.startswith('https://www.sefaria.org/') for u in urls)==2378
    assert not re.search(r'chatgpt\.com|account_id=|libfile_',json.dumps(data))
def patch_shell(data):
    for p in (LIB/'index.html',LIB/'open/index.html'):
        if not p.is_file():continue
        s=p.read_text()
        anchor='const editionDataUrl = url => '
        if p.parent.name=='open' and anchor not in s:continue
        if REV in s:continue
        assert s.count(anchor)==1
        rule="(url.startsWith('data/"+SLUG+"/') || url === 'data/files.json' || url === 'data/parallels/"+SLUG+".json') ? url + '?edition="+REV+"' : "
        s=s.replace(anchor,anchor+rule,1)
        # Supplemental connected-idea markers must not supplement this edition.
        pat=r'async function mountConnectedIdeas\(\s*data,\s*sectionElement\s*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (data.book === 'Yisrael Kedoshim' || String(data.sectionRef || '').startsWith('Yisrael Kedoshim ')) return;",s,count=1)
        assert count==1
        assert 'sourceAnchor.dataset.readerRef' in s
        # Book titles and ambiguous section numbers should open the relevant
        # section list, not report a book's first paragraph as an exact match.
        guard="""
  if (String(context?.originRef || '').startsWith('Yisrael Kedoshim ') &&
      String(sourceUrl || '').startsWith('#/read/') && !context.ykSectionSelected) {
    const ykGroups = {
      'Peri Tzadik, Toldot 11':'Peri Tzadik, Toldot',
      'Peri Tzadik, Toldot 12':'Peri Tzadik, Toldot',
      'Peri Tzadik, Toldot 13':'Peri Tzadik, Toldot',
      'Peri Tzadik, Vayishlach 16':'Peri Tzadik, Vayishlach'
    };
    const ykGroup = Object.hasOwn(ykGroups,ref) ? ykGroups[ref] : '';
    const ykBook = localBook(ref);
    if (ykBook || ykGroup || ref === 'Peri Tzadik, Sefer Kedushat Shabbat') {
      const title = ykGroup || ref;
      const book = ykBook || localBook('Peri Tzadik');
      openPanel(context.originRef, 'source');
      const request = ++panelSeq;
      document.querySelector('#panel .panel-head .ttl').textContent = ref;
      const box = document.querySelector('#pContent');
      box.innerHTML = '<div class="eyebrow">Source and connections</div><div class="link-item source-head full"><strong>' + esc(title) + '</strong><p></p><div class="yk-options"></div><div class="acts"><a href="#/book/'+toHash(book.title)+'">Open table of contents</a></div></div>';
      box.querySelector('p').textContent = ykGroup ? 'The section number in this note is unavailable in this edition. Choose an available section below.' :
        (ref === 'Dover Tzedek' ? 'Dover Tzedek is arranged by part. Choose a section to read here.' : 'Choose a section to read here.');
      try {
        const toc = await loadToc(book.slug);
        if (request !== panelSeq || !box.isConnected) return;
        const items = [...new Set(leavesOf(toc.toc).flatMap(leaf => sectionsOf(leaf).map(addr=>secRefOf(leaf,addr))))]
          .filter(dest => ykBook || dest === title || dest.startsWith(title+' ') || dest.startsWith(title+','));
        const host = box.querySelector('.yk-options');
        const input = document.createElement('input');
        input.type='search'; input.placeholder='Find a section'; input.setAttribute('aria-label','Find a section');
        input.style.cssText='box-sizing:border-box;width:100%;padding:.55em .7em;margin:.4em 0 .7em;font:inherit;background:transparent;color:inherit;border:1px solid currentColor;border-radius:6px';
        if (items.length > 12) host.append(input);
        const list = document.createElement('div');
        list.className='acts';
        list.style.cssText='display:flex;flex-wrap:wrap;gap:8px;max-height:50vh;overflow:auto';
        host.append(list);
        const refresh=()=>{
          const term=input.value.toLowerCase().replace(/_/g,' ').trim();
          list.replaceChildren();
          for (const dest of items.filter(d=>d.toLowerCase().includes(term))) {
            const btn=document.createElement('button');
            btn.type='button';btn.textContent=dest;btn.style.whiteSpace='normal';
            btn.onclick=()=>openSourceStudy(dest,{...context,ykSectionSelected:true},'#/read/'+toHash(dest));
            list.append(btn);
          }
          if (!list.childElementCount) list.textContent=term ? 'No matching section.' : 'Use the table of contents to view the available sections.';
        };
        input.oninput=refresh; refresh();
      } catch {
        if (request === panelSeq) box.querySelector('p').textContent='Use the table of contents to open this book.';
      }
      return;
    }
  }
"""
        pat=r'async function openSourceStudy\(\s*ref,\s*context\s*=\s*\{\},\s*sourceUrl\s*=\s*[^)]*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+guard,s,count=1)
        assert count==1
        # Preserve the original note as context where no exact online
        # commentary exists or the author gave a title without a locator.
        hook="const primary = {sourceRef:ref, category:'Cited source', sourceUrl};"
        lookup="async function sourceTextData(link) {"
        if hook in s and lookup in s:
            target="footnoteQuote:footnoteSourceQuote(sourceAnchor)"
            s=s.replace(target,target+",ykNote:sourceAnchor.closest('.reader-footnote')?.querySelector('.annotation-text')?.textContent",1)
            s=s.replace(hook,hook+r"""
  if (String(context?.originRef || '').startsWith('Yisrael Kedoshim ')) {
    if (/^Zohar [1-3]:\d+[ab]$/.test(ref)) primary.ykFolio=ref;
    const tractate = new Map([['Chiddushei HaRitva on Kiddushin 82a','Kiddushin 82a'],['Chiddushei HaRan on Bava Metzia 30a','Bava Metzia 30a']]).get(ref);
    const bookOnly = ['Tikkunei Zohar','Bereishit Rabbah','Tanna Devei Eliyahu Rabbah','Midrash Tehillim'].includes(ref);
    if ((tractate || bookOnly) && context.ykNote && sourceUrl.startsWith('https://www.sefaria.org/')) {
      c.innerHTML='<div class="eyebrow">Source and connections</div><section class="link-item source-head full"><strong>'+esc(ref)+'</strong><p class="connection-status"></p><div class="acts"></div><h4>From the Yisrael Kedoshim footnote</h4><p lang="en" dir="ltr">'+esc(context.ykNote)+'</p></section>';
      c.querySelector('.connection-status').textContent=tractate ? 'This commentary is unavailable here. You can read the underlying Gemara below.' : 'This citation names the book without a passage number.';
      const actions = c.querySelector('.acts');
      if (tractate) {
        const btn=document.createElement('button');
        btn.type='button'; btn.textContent='Read '+tractate;
        btn.onclick=()=>openSourceStudy(tractate,{...context,footnoteQuote:null,ykNote:null},sefariaUrl(tractate));
        actions.append(btn);
      } else {
        const a=document.createElement('a');
        a.href=sourceUrl;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Browse this book on Sefaria ↗';
        actions.append(a);
      }
      return;
    }
  }
""",1)
            s=s.replace(lookup,lookup+"""
  if (link.ykFolio && !link.quote) {
    const ordinary = {...link}; delete ordinary.ykFolio;
    let result;
    try {
      result=await sourceTextData(ordinary);
      if ([result.he,result.en].flat(Infinity).some(x=>String(x||'').trim())) return result;
    } catch {}
    try {
      const first=await fetchText(link.ykFolio+':1',{remoteOnly:true});
      if ([first.he,first.en].flat(Infinity).some(x=>String(x||'').trim())) {
        link.excerptLabel='Opening paragraph of the cited folio';
        return {...first,footnoteExcerpt:result?.footnoteExcerpt};
      }
    } catch {}
    if (result) return result;
    throw new Error('Source unavailable');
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
            if 'p' not in row:continue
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
            f.update(phraseIndex=k,heCharOffset=len(h),heWord=len(h.split()),heAnchorPrefix=h,enCharOffset=len(en),enAnchorPrefix=en)
            row.setdefault('footnotes',[]).append(f)
            row['sourceVolume']=EDITION
            for item in f['sources']:
                a,r=x['ref'],item['ref']
                if (a,r) in seen:continue
                seen.add((a,r))
                keep.append(dict(a=a,r=r,c='Primary Sources',kind='word-source',sourceUrl=item['url']))
        all_links[ref]=keep
        assert without_notes(rows)==saved
        write(path,rows)
    assert before in (2498,578),before
    write(DIR/'links.json',all_links)
    toc=read(DIR/'toc.json')
    toc.pop('footnoteImportInfo',None)
    toc['footnoteEdition']=REV
    toc['footnoteImportInfo']={'edition':EDITION,'notes':578,'placements':578,'sectionsWithNotes':10,
        'sourceLinks':2804,'numbering':'Continuous 1–578 across the entire sefer'}
    update_cited(all_links,data['sections'])
    write(DIR/'toc.json',toc)
    print('Replaced',before,'previous footnotes with 578 Word notes. All Hebrew and English body records preserved.')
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
            if not a or not r or not a.startswith(section+':'):continue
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
            if slug not in requested and b'Yisrael Kedoshim ' not in raw:continue
            original=json.loads(raw)
        else:original={}
        if not isinstance(original,dict):continue
        out={}
        for ref,values in original.items():
            if not isinstance(values,list):
                out[ref]=values
                continue
            v=[x for x in values if not (isinstance(x,str) and re.fullmatch(r'Yisrael Kedoshim \d+:\d+',x))]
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
    if(links!==2804) throw Error('Incorrect link count '+links);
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
        assert all(n['sourceId'].startswith('YKW26-') for row in rows for n in row.get('footnotes',[]))
        linked={(item['a'],item['r']) for item in routes[ref] if 'a' in item and 'r' in item}
        for row in rows:
            for n in row.get('footnotes',[]):
                x=data['notes'][n['number']-1]
                assert i==x['section'] and all(n[k]==v for k,v in x['note'].items())
                h,e=map(plain,row['p'][n['phraseIndex']])
                assert h==n['heAnchorPrefix'] and n['heCharOffset']==len(h) and (key(x['he'])==key(h) or re.sub('[^א-תA-Za-z0-9]','',h+e)==x['pair'])
                assert e[:n['enCharOffset']]==n['enAnchorPrefix']
                assert all((x['ref'],s['ref']) in linked for s in n['sources'])
                seen.append(n['number'])
    assert seen==list(range(1,579))
    print('PASS: 10 sections and 578 exact Word notes, all Word IDs accounted for and matched to Hebrew phrases.')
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
    assert assigned==list(range(1,579))
    paths=[path for ref,path in files(data)]+[DIR/'toc.json',DIR/'links.json']
    for archive in ['books/'+SLUG+'.zip','rav-tzadok-library.zip']:
        with ZipFile(LIB/'downloads'/archive) as z:
            for path in paths:
                assert z.read(str(path.relative_to(LIB)))==path.read_bytes(),path
    old=read(Path('new-books-baseline.json'))['files']
    for name,sha in old.items():
        if re.match(r'^library/data/[^/]+/(?:toc|\d+(?:-\d+)*)\.json$',name) and not name.startswith('library/data/'+SLUG+'/'):
            assert digest((SITE/name).read_bytes())==sha,name
    watch=['library/index.html','library/sw.js','library/data/catalog.json','library/data/files.json','library/downloads/index.json','mcp-data/text/'+SLUG+'.json']+[str(p.relative_to(SITE)) for p in paths]
    write(Path('yk-reader-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
    print('PASS: previous notes absent, Reader, search and both ZIPs checked. All other book texts and tables of contents untouched.')
def live():
    pending=read(Path('yk-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?ykverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 10 Yisrael Kedoshim sections, 578 notes, Connections index, TOC, version, caching, downloads index, search text.')
            return
        print('Waiting for publication:',list(pending),flush=True)
        time.sleep(10)
    raise RuntimeError('Publication still pending: '+str(list(pending)))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='live':live()
    else:
        data=json.loads(gzip.decompress(INPUT.read_bytes()))
        validate_input(data)
        if mode=='apply':apply(data)
        elif mode=='audit':audit(data)
        elif mode!='check':raise ValueError(mode)
