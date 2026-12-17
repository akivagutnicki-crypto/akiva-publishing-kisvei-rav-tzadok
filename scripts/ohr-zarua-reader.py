"""Replace only the notes of Ohr Zarua LaTzadik in a preserved live Reader."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SLUG='ohr-zarua-latzadik'
SITE=Path('dist')
LIB=SITE/'library'
DIR=LIB/'data'/SLUG
MCP=SITE/'mcp-data'
REV='oz-20261216-8cf40887'
EDITION='Akiva Publishing, Ohr Zarua LaTzaddik, December 2026 Word footnotes'
INPUT=Path('sources/akiva/overlays/ohr-zarua-dec2026.json.gz')
WEB='https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/'
TORAH='https://torahapp.org/share/book/Genesis/r/50:26'
GENESIS=dict(ref='Genesis 50:26',he='וַיָּ֣מׇת יוֹסֵ֔ף בֶּן־מֵאָ֥ה וָעֶ֖שֶׂר שָׁנִ֑ים וַיַּחַנְט֣וּ אֹת֔וֹ וַיִּ֥ישֶׂם בָּאָר֖וֹן בְּמִצְרָֽיִם׃',
             en='Yoseif died being a hundred and ten years old. They embalmed him and he was placed in a coffin in Egypt.',
             provenance='TorahLM · Metsudah Chumash, Metsudah Publications, 2009')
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
    mapping={x['ref']:x for x in leaves(read(DIR/'toc.json')['toc'])}
    assert len(mapping)==59 and set(mapping)==set(data['sections'])
    for ref in data['sections']:
        leaf=mapping[ref]
        yield ref,DIR/(str(leaf['id'])+'.json')
def without_notes(rows):
    return [{k:v for k,v in row.items() if k not in ('footnotes','sourceVolume')} for row in rows]
def validate_input(data):
    assert data['revision']==REV and data['sha256']=='8cf40887f699a7baf0a2ae3e6065a323af97d0e51005fdf421532072106f5091'
    assert len(data['sections'])==59 and {x['section'] for x in data['notes']}==set(range(59))
    assert [x['note']['number'] for x in data['notes']]==list(range(1,667))
    urls=[]
    for x in data['notes']:
        n=x['note']
        assert x['ref'].startswith(data['sections'][x['section']]) and key(x['he'])
        assert n['sourceId']=='OZW26-%04d'%n['number'] and n['placementId']==n['sourceId']+'-1'
        p,=n['paragraphs']
        assert p['text']==''.join(r['text'] for r in p['rich']) and p['text']
        assert [(r['href'],r['readerRef']) for r in p['rich'] if 'href' in r]==[(s['url'],s['ref']) for s in n['sources']]
        urls.extend(s['url'] for s in n['sources'])
    assert len(urls)==2844 and len(set(urls))==1904 and urls.count(TORAH)==1
    assert sum(u.startswith('#/read/') for u in urls)==651
    assert sum(u.startswith('https://www.sefaria.org/') for u in urls)==2192
    assert not re.search(r'chatgpt\.com|account_id=|libfile_',json.dumps(data))
def patch_shell():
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
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (data.book === 'Ohr Zarua LaTzadik' || String(data.sectionRef || '').startsWith('Ohr Zarua LaTzadik, ')) return;",s,count=1)
        assert count==1
        anchor='const safeFootnoteUrl = url => '
        assert anchor in s and 'sourceAnchor.dataset.readerRef' in s
        s=s.replace(anchor,anchor+"String(url || '') === '"+TORAH+"' || ",1)
        # Keep the original URL on the link. A normal click opens the existing
        # in-app Connections panel with this TorahLM excerpt even while offline.
        pat=r'async function openSourceStudy\(\s*ref,\s*context\s*=\s*\{\},\s*sourceUrl\s*=\s*[^)]*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (sourceUrl === '"+TORAH+"' && ref === 'Genesis 50:26') context = {...context, sourceExcerpt:"+json.dumps(GENESIS,ensure_ascii=False)+"};",s,count=1)
        assert count==1 and 'context.sourceExcerpt' in s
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
        records={}
        for row in rows:
            for n in row.pop('footnotes',[]):
                before+=1
                old.update(s.get('ref') for s in n.get('sources',[]))
            for k,(h,e) in enumerate(row.get('p',[])):
                assert 'footnote-marker' not in h+e
                records.setdefault(key(plain(h)),[]).append((row,k,plain(h),plain(e)))
        # Keep existing body citations and links independent of previous footnotes.
        anchored={html.unescape(x) for row in rows for pair in row.get('p',[]) for val in pair for x in re.findall(r'data-ref="([^"]+)"',val)}
        keep=[l for l in all_links.get(ref,[]) if l.get('kind')!='word-source' and (l.get('r') not in old or l.get('r') in anchored)]
        seen={(l.get('a'),l.get('r')) for l in keep}
        for x in data['notes']:
            if x['section']!=i:continue
            f=copy.deepcopy(x['note'])
            matches=records.get(key(x['he']),[])
            assert len(matches)==1,(ref,f['number'],len(matches),x['he'][:65])
            row,k,h,e=matches[0]
            en=tidy(x['enPrefix'])
            if not e.startswith(en):
                pos=e.find(en)
                assert pos>=0 or e.lstrip('0123456789 ').startswith(en.lstrip('0123456789 ')),(ref,f['number'],en[:80],e[:80])
                en=e[:pos+len(en)] if pos>=0 else e[:len(e)-len(e.lstrip('0123456789 '))+len(en.lstrip('0123456789 '))]
            assert en and e.startswith(en) and len(h.encode('utf-16-le'))==len(h)*2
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
    assert before in (786,666),before
    write(DIR/'links.json',all_links)
    toc=read(DIR/'toc.json')
    toc['footnoteEdition']=REV
    write(DIR/'toc.json',toc)
    print('Replaced',before,'previous footnotes with 666 Word notes. All Hebrew and English body records preserved.')
    patch_shell()
    validate(data)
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
    if(links!==2844) throw Error('Incorrect link count '+links);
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
        assert 'KDP8-OZ-' not in str(rows)
        linked={(item['a'],item['r']) for item in routes[ref] if 'a' in item and 'r' in item}
        for row in rows:
            for n in row.get('footnotes',[]):
                x=data['notes'][n['number']-1]
                assert i==x['section'] and all(n[k]==v for k,v in x['note'].items())
                h,e=map(plain,row['p'][n['phraseIndex']])
                assert h==n['heAnchorPrefix'] and n['heCharOffset']==len(h) and key(x['he'])==key(h)
                assert e[:n['enCharOffset']]==n['enAnchorPrefix']
                assert all((x['ref'],s['ref']) in linked for s in n['sources'])
                seen.append(n['number'])
    assert seen==list(range(1,667))
    print('PASS: 59 sections and 666 exact Word notes, sequential and complete, matched to unique Hebrew phrases.')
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
            assert side=='h' and offset==len(p['p'][k][0]) and key(p['p'][k][0])==key(x['he'])
    assert assigned==list(range(1,667))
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
    write(Path('ohr-reader-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
    print('PASS: previous notes absent, Reader, search and both ZIPs checked. All other book texts and tables of contents untouched.')
def live():
    pending=read(Path('ohr-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?ozverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 59 Ohr Zarua sections, 666 notes, Connections index, TOC, version, caching, downloads index, search text.')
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
