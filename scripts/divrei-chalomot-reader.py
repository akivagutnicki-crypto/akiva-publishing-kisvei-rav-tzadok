"""Apply only the supplied Divrei Chalomos edition to the preserved live Reader."""
from pathlib import Path
from zipfile import ZipFile
import copy, gzip, hashlib, html, json, re, sys, urllib.request, time, concurrent.futures

SLUG = 'divrei-chalomot'
SITE = Path('dist')
LIB = SITE/'library'
DIR = LIB/'data'/SLUG
MCP = SITE/'mcp-data'
REV = 'dc-20261216-2ed17966'
EDITION = 'Akiva Publishing, Divrei Chalomos (December 2026)'
INPUT = Path('sources/akiva/overlays/divrei-chalomot-dec2026.json.gz')
WEB = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/'
def read(p): return json.loads(p.read_bytes())
def write(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':')))
def plain(t): return html.unescape(re.sub(r'<[^>]*>', '', t))
def units(items): return [it for it in items if 'p' in it]
def body(items): return [[plain(h),plain(e)] for row in units(items) for h,e in row['p']]
def textnote(x):return re.sub(r'[ \t\u00a0]+',' ',x).strip()
def digest(b): return hashlib.sha256(b).hexdigest()
def ref(i):return 'Divrei Chalomot '+str(i+1) if i<27 else 'Divrei Chalomot, Epilogue'
def pairs_and_notes(rows):
    ns=[]
    for row in units(rows):
        for n in row.get('footnotes',[]):
            he,en=map(plain,row['p'][n['phraseIndex']])
            assert n['heAnchorPrefix']==he[:n['heCharOffset']] and n['heCharOffset']<=len(he)
            assert n['enAnchorPrefix']==en and n['enCharOffset']==len(en)
            assert n['placementId']==n['sourceId']+'-1'
            for p in n['paragraphs']:
                assert p['text']==''.join(x['text'] for x in p['rich'])
            assert [r['href'] for p in n['paragraphs'] for r in p['rich'] if 'href' in r]==[s['url'] for s in n['sources']]
            assert all(s['url'].startswith(('#/read/','https://www.sefaria.org/')) for s in n['sources'])
            ns.append(n)
    return body(rows),ns
def validate(sections):
    assert len(sections)==28
    pairs,notes=pairs_and_notes([i for sec in sections for i in sec])
    assert len(pairs)==645 and len([1 for h,e in pairs if h and e])==644
    assert [n['number'] for n in notes]==list(range(1,278))
    assert sum(len(n['sources']) for n in notes)==1494
    assert len({n['sourceId'] for n in notes})==277
    assert sum(len(units(x)) for x in sections)==34
    assert not re.search(r'libfile_|account_id=|chatgpt\.com|Credit the notice|Continuation begins with',json.dumps(sections))
    print('PASS: 28 Reader sections including opening and signed epilogue, 644 bilingual pairs plus title, 277 exact markers, 1494 public links.')
def reformat(old,new):
    # Retain existing citation markup when it still represents the supplied phrase.
    if plain(old)==new and not re.search(r'footnote-marker|<sup\b|<script',old): return old
    text=html.escape(new,quote=False)
    for m in re.finditer(r'<a\b[^>]*data-ref="([^"]+)"[^>]*>(.*?)</a>',old):
        word=html.escape(plain(m[2]),quote=False)
        if word and text.count(word)==1 and '<a ' not in text:
            text=text.replace(word,'<a data-ref="'+html.escape(html.unescape(m[1]),quote=True)+'">'+word+'</a>')
    assert plain(text)==new
    return text
def apply(book):
    toc=read(DIR/'toc.json')
    leaves=toc['toc']['children']
    assert len(leaves)==28
    cat=read(LIB/'data/catalog.json')
    entry,=[b for b in cat if b['slug']==SLUG]
    before=0
    for i,src in enumerate(book):
        leaf=leaves[i]
        assert leaf['ref']==ref(i) and int(leaf['id'])==i,leaf
        file=DIR/f'{i}.json'
        old=read(file)
        before+=sum(len(o.get('footnotes',[])) for o in old)
        rows=units(old)
        if i==18 and len(rows)==2:
            # A print continuation instruction was imported as paragraph 19:2.
            assert 'Continuation begins' in str(rows[1]) or 'printed 250' in str(rows[1])
        new=copy.deepcopy(src)
        for j,row in enumerate(units(new)):
            prev=rows[j] if j<len(rows) else {}
            row['sourceVolume']=EDITION
            for k,pair in enumerate(row['p']):
                prior=prev['p'][k] if k<len(prev.get('p',[])) else ['','']
                row['p'][k]=[reformat(prior[c],pair[c]) for c in (0,1)]
            if len(prev.get('p',[]))==len(row['p']):
                for key in ['inlineHeadings','paragraphBreaks']:
                    if prev.get(key):row[key]=prev[key]
        # Retain the existing Reader's paragraph headings and recorded shiur links.
        if i not in (0,18,27) and len(rows)==len(units(new)):
            seq=iter(units(new))
            new=[next(seq) if 'p' in it else it for it in old if 'p' in it or 'related' in it or 'h' in it]
        else:
            new.extend(it for it in old if 'related' in it)
        assert pairs_and_notes(new)==pairs_and_notes(src)
        leaf['shape']=len(units(new))
        write(file,new)
    print('Replaced',before,'previous notes with the 277 Word notes.')
    toc.pop('reviewedEditions',None)
    toc['sourceEdition']=REV
    for b in (toc,entry):
        b['version']={**(b.get('version') or {}),'title':EDITION}
    entry['segments']=sum(len(units(x)) for x in book)
    write(LIB/'data/catalog.json',cat)
    write(DIR/'toc.json',toc)
    # Supersede prior book-specific cache selectors for installed and web Readers.
    for p in (LIB/'index.html',LIB/'open/index.html'):
        if not p.is_file():continue
        s=p.read_text()
        anchor='const editionDataUrl = url => '
        if p.parent.name=='open' and anchor not in s:continue
        assert s.count(anchor)==1
        rule="(url.startsWith('data/divrei-chalomot/') || url === 'data/files.json' || url === 'data/catalog.json' || url === 'data/parallels/divrei-chalomot.json') ? url + '?edition="+REV+"' : "
        if REV not in s:p.write_text(s.replace(anchor,anchor+rule,1))
    p=LIB/'sw.js';s=p.read_text()
    if REV not in s:
        tick=chr(96)
        anchor='const SHELL = '+tick
        assert s.count(anchor)==1
        start=s.index(anchor)+len(anchor)
        end=s.index(tick,start)
        p.write_text(s[:end]+'-'+REV+s[end:])
    assert REV in (LIB/'index.html').read_text()
    validate([read(DIR/f'{i}.json') for i in range(28)])
def audit(book):
    edition=[read(DIR/f'{i}.json') for i in range(28)]
    validate(edition)
    copies=read(MCP/'text/divrei-chalomot.json')['paras']
    assert len(copies)==34
    mp={p['r']:p for p in copies}
    for i,rows in enumerate(edition):
        assert pairs_and_notes(rows)==pairs_and_notes(book[i])
        for j,unit in enumerate(units(rows),1):
            p=mp[ref(i)+(':' if i<27 else ' ')+str(j)]
            assert body([unit])==p['p'],(i,j)
            assert [(str(n['number']),textnote(n['paragraphs'][0]['text']),n['phraseIndex'],'h',n['heCharOffset']) for n in unit.get('footnotes',[])]==[(str(n),textnote(t),k,side,offset) for n,t,k,side,offset in p.get('f',[])],(i,j)
    for archive in ['books/divrei-chalomot.zip','rav-tzadok-library.zip']:
        with ZipFile(LIB/'downloads'/archive) as z:
            for i in [*range(28),'toc']:
                assert z.read('data/'+SLUG+'/'+str(i)+'.json')==(DIR/(str(i)+'.json')).read_bytes()
    old=read(Path('new-books-baseline.json'))['files']
    for name,sha in old.items():
        if re.match(r'^library/data/[^/]+/(?:toc|\d+(?:-\d+)*)\.json$',name) and not name.startswith('library/data/'+SLUG+'/'):
            assert digest((SITE/name).read_bytes())==sha,name
    watch=['library/index.html','library/sw.js','library/data/catalog.json','library/data/files.json','library/downloads/index.json','mcp-data/text/divrei-chalomot.json']+['library/data/'+SLUG+'/'+str(i)+'.json' for i in [*range(28),'toc']]
    write(Path('dc-reader-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
    print('PASS: every source phrase and note matches the Reader, search text and both ZIPs. Other books’ texts and tables of contents are untouched.')
def live():
    pending=read(Path('dc-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?dcverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 28 sections, 277 notes, TOC, version, caching, downloads index, search text.')
            return
        print('Waiting for publication:',list(pending),flush=True)
        time.sleep(10)
    raise RuntimeError('Publication still pending: '+str(list(pending)))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='live':live()
    else:
        payload=json.loads(gzip.decompress(INPUT.read_bytes()))
        assert payload['revision']==REV
        book=payload['sections']
        validate(book)
        if mode=='apply':apply(book)
        elif mode=='audit':audit(book)
        elif mode!='check':raise ValueError(mode)
