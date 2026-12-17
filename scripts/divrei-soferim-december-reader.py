"""Replace only the notes of Divrei Soferim in a preserved live Reader."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SLUG='divrei-soferim'
SITE=Path('dist')
LIB=SITE/'library'
DIR=LIB/'data'/SLUG
MCP=SITE/'mcp-data'
REV='ds-20261217-0d1b8e75'
EDITION='Akiva Publishing, Divrei Soferim December 2026 Word footnotes'
INPUT=Path('sources/akiva/overlays/divrei-soferim-dec2026.json.gz')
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
    assert data['revision']==REV and data['sha256']=='0d1b8e7509cf87f72807e00ab124fb99ccb726e1ea0d883487cc5557deb91a13'
    assert len(data['sections'])==39 and {x['section'] for x in data['notes']}==set(range(39))
    assert [x['note']['number'] for x in data['notes']]==list(range(1,891))
    urls=[]
    for x in data['notes']:
        n=x['note']
        assert x['ref'].startswith(data['sections'][x['section']]) and key(x['he'])
        assert n['sourceId']=='DSW26-%04d'%n['number'] and n['placementId']==n['sourceId']+'-1'
        p,=n['paragraphs']
        assert p['text']==''.join(r['text'] for r in p['rich']) and p['text']
        assert [(r['href'],r['readerRef']) for r in p['rich'] if 'href' in r]==[(s['url'],s['ref']) for s in n['sources']]
        urls.extend(s['url'] for s in n['sources'])
    assert len(urls)==2546 and all(urls)
    assert sum(u.startswith('#/read/') for u in urls)==492
    assert sum(u.startswith('https://www.sefaria.org/') for u in urls)==2054
    assert not re.search(r'chatgpt\.com|account_id=|libfile_',json.dumps(data))
def normalize_display(data):
    # Two link destinations were clipped in Word and the final dotted
    # address was duplicated as plain text after the visible citation.
    for num,tail in [(5,'.1.1-3)'),(288,'.4.26)')]:
        p=data['notes'][num-1]['note']['paragraphs'][0]
        assert p['text'].count(tail)==1
        p['text']=p['text'].replace(tail,'')
        for r in p['rich']:
            if tail in r['text']:
                assert 'href' not in r
                r['text']=r['text'].replace(tail,'')
        assert p['text']==''.join(r['text'] for r in p['rich'])
def patch_shell(data):
    for p in (LIB/'index.html',LIB/'open/index.html'):
        if not p.is_file():continue
        s=p.read_text()
        anchor='const editionDataUrl = url => '
        if p.parent.name=='open' and anchor not in s:continue
        if REV in s:continue
        assert s.count(anchor)==1
        rule="(url.startsWith('data/cited/') || url.startsWith('data/"+SLUG+"/') || url === 'data/files.json' || url === 'data/parallels/"+SLUG+".json') ? url + '?edition="+REV+"' : "
        s=s.replace(anchor,anchor+rule,1)
        # Supplemental connected-idea markers must not supplement this edition.
        pat=r'async function mountConnectedIdeas\(\s*data,\s*sectionElement\s*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (data.book === 'Divrei Soferim' || String(data.sectionRef || '').startsWith('Divrei Soferim')) return;",s,count=1)
        assert count==1
        assert 'sourceAnchor.dataset.readerRef' in s
        # Extend the existing in-reader book chooser and Zohar folio handling
        # to the new edition. Narrow exceptions to Divrei Soferim footnotes.
        condition="String(context?.originRef || '').startsWith('Yisrael Kedoshim ')"
        ds="String(context?.originRef || '').startsWith('Divrei Soferim')"
        assert 'primary.ykFolio' in s and 'const ykGroups' in s
        assert s.count(condition)>=2
        s=s.replace(condition,'('+condition+' || '+ds+')')
        bookOnly="const bookOnly = ['Tikkunei Zohar','Bereishit Rabbah','Tanna Devei Eliyahu Rabbah','Midrash Tehillim'].includes(ref);"
        assert bookOnly in s
        s=s.replace(bookOnly,bookOnly[:-1]+" || ("+ds+" && ['Ohr HaChammah on Zohar','Zohar','Menorat HaMaor'].includes(ref));",1)
        s=s.replace('From the Yisrael Kedoshim footnote',"From the '+("+ds+" ? 'Divrei Soferim' : 'Yisrael Kedoshim')+' footnote",1)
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
# Paired sources on the same Hebrew line. Locate each word in the
# production text while allowing its exact vocalization to be preserved.
CUES={
    21:'שוחר טוב עו ב',
    22:'סוטה לז א',
    24:'שמות רבה מב ב',
    31:'על ידי שבועתו',
    38:'לא מלוה',
    66:'בסוטה כב א',
    120:'הכל מאמצין אותו',
    189:'תענית כז ב',
    203:'בראשית רבה סא א',
    345:'במדבר רבה טו כד',
    346:'עיני העדה',
    354:'קח את הלוים מתוך בני ישראל',
    402:'כקטן שנולד',
    404:'צורתו חקוקה בכסא הכבוד',
    413:'בגטין נז א',
    455:'ובהוריות יג ב',
    461:'ובמגילה יא ראש עמוד אלף',
    478:'במחשכים הושיבני',
    479:'בסנהדרין כד א',
    496:'חבקוק העמידן על אחת',
    708:'כי ביצחק יקרא לך זרע',
    712:'בתנחומא צו ב',
    721:'אין דין למעלה',
    730:'וחופר גומץ בו יפול',
    747:'בראשית רבה כ ה',
    748:'וצה ה',
    759:'במחשכים הושיבני',
    769:'ראו אור גדול',
    770:'בתנחומא נח ג',
    772:'בסנהדרין כד א',
    791:'מכהה גלגל חמה',
    822:'מי זה בא מאדום חמוץ בגדים',
    825:'בפרק עשרה יוחסין ע ב',
    826:'היה לא תהיה וגומר',
    840:'עיני העדה',
    855:'קיום טפי',
}
def end_of_anchor(n,h):
    if n not in CUES:return len(h)
    cue=key(CUES[n])
    assert key(h).count(cue)==1,(n,h,CUES[n])
    stop=key(h).index(cue)+len(cue)
    pos=list(re.finditer('[א-ת]',h))[stop-1].end()
    # Include combining marks, full stops and closing punctuation.
    while pos<len(h) and h[pos] not in ' \n\t' and not key(h[pos]):pos+=1
    return pos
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
            anchor=ref+(' ' if ref=='Divrei Soferim, Introduction' else ':')+str(row.get('n') or ordinal)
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
            pos=end_of_anchor(f['number'],h)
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
    assert before==890,before
    write(DIR/'links.json',all_links)
    toc=read(DIR/'toc.json')
    toc.pop('footnoteImportInfo',None)
    toc['footnoteEdition']=REV
    toc['footnoteImportInfo']={'edition':EDITION,'notes':890,'placements':890,'sectionsWithNotes':39,
        'sourceLinks':2546,'numbering':'Original Word numbers 1–890, placed by cited Hebrew text'}
    update_cited(all_links,data['sections'])
    write(DIR/'toc.json',toc)
    print('Replaced',before,'previous footnotes with 890 Word notes. All Hebrew and English body records preserved.')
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
            if not a or not r or not a.startswith(section+(' ' if section=='Divrei Soferim, Introduction' else ':')):continue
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
            if slug not in requested and b'Divrei Soferim' not in raw:continue
            original=json.loads(raw)
        else:original={}
        if not isinstance(original,dict):continue
        out={}
        for ref,values in original.items():
            if not isinstance(values,list):
                out[ref]=values
                continue
            v=[x for x in values if not (isinstance(x,str) and re.fullmatch(r'Divrei Soferim(?:, Introduction \d+| \d+:\d+)',x))]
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
    if(links!==2546) throw Error('Incorrect link count '+links);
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
        assert all(n['sourceId'].startswith('DSW26-') for row in rows for n in row.get('footnotes',[]))
        linked={(item['a'],item['r']) for item in routes[ref] if 'a' in item and 'r' in item}
        for row in rows:
            for n in row.get('footnotes',[]):
                x=data['notes'][n['number']-1]
                assert i==x['section'] and all(n[k]==v for k,v in x['note'].items())
                h,e=map(plain,row['p'][n['phraseIndex']])
                assert h[:n['heCharOffset']]==n['heAnchorPrefix'] and n['heCharOffset']==end_of_anchor(n['number'],h) and (key(x['he'])==key(h) or re.sub('[^א-תA-Za-z0-9]','',h+e)==x['pair'])
                assert e[:n['enCharOffset']]==n['enAnchorPrefix']
                assert all((x['ref'],s['ref']) in linked for s in n['sources'])
                seen.append(n['number'])
    assert sorted(seen)==list(range(1,891))
    print('Checked',len(CUES),'word-level placements within Hebrew phrases.')
    print('PASS: 39 sections and 890 Word notes, all Word IDs accounted for and matched to Hebrew phrases.')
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
            assert side=='h' and offset==end_of_anchor(int(num),p['p'][k][0]) and (key(p['p'][k][0])==key(x['he']) or re.sub('[^א-תA-Za-z0-9]','',''.join(p['p'][k]))==x['pair'])
    assert sorted(assigned)==list(range(1,891))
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
    write(Path('ds-reader-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
    print('PASS: previous notes absent, Reader, search and both ZIPs checked. All other book texts and tables of contents untouched.')
def live():
    pending=read(Path('ds-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?dsverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 39 Divrei Soferim sections, 890 notes, Connections index, TOC, version, caching, downloads index, search text.')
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
        normalize_display(data)
        if mode=='apply':apply(data)
        elif mode=='audit':audit(data)
        elif mode!='check':raise ValueError(mode)

