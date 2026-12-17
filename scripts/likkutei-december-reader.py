"""Replace only the notes of Likkutei Maamarim in a preserved live Reader."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess

SLUG='likkutei-maamarim'
SITE=Path('dist')
LIB=SITE/'library'
DIR=LIB/'data'/SLUG
MCP=SITE/'mcp-data'
REV='lm-20261216-df6888e8'
EDITION='Akiva Publishing, Likkutei Maamarim, December 2026 Word footnotes'
INPUT=Path('sources/akiva/overlays/likkutei-maamarim-dec2026.json.gz')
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
            assert leaf['depth']==2 and len(leaf['shape'])==16
            for i,count in enumerate(leaf['shape'],1):
                if count:mapping[leaf['ref']+' '+str(i)]=str(leaf['id'])+'-'+str(i)+'.json'
    assert set(mapping)==set(data['sections']),(list(mapping),data['sections'])
    for ref in data['sections']:yield ref,DIR/mapping[ref]
def without_notes(rows):
    return [{k:v for k,v in row.items() if k not in ('footnotes','sourceVolume')} for row in rows]
def validate_input(data):
    assert data['revision']==REV and data['sha256']=='df6888e8a57f5ff71845bd2a118488c3891fe28bfda87d020dec8a780b24eaf1'
    assert len(data['sections'])==19 and {x['section'] for x in data['notes']}==set(range(19))
    assert [x['note']['number'] for x in data['notes']]==list(range(1,487))
    urls=[]
    for x in data['notes']:
        n=x['note']
        assert x['ref'].startswith(data['sections'][x['section']]) and key(x['he'])
        assert n['sourceId']=='LMW26-%04d'%n['number'] and n['placementId']==n['sourceId']+'-1'
        p,=n['paragraphs']
        assert p['text']==''.join(r['text'] for r in p['rich']) and p['text']
        assert [(r['href'],r['readerRef']) for r in p['rich'] if 'href' in r]==[(s['url'],s['ref']) for s in n['sources']]
        urls.extend(s['url'] for s in n['sources'])
    assert len(urls)==1825 and all(urls)
    assert sum(u.startswith('#/read/') for u in urls)==264
    assert sum(u.startswith('https://www.sefaria.org/') for u in urls)==1561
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
        s,count=re.subn(pat,lambda m:m[0]+"\n  if (data.book === 'Likkutei Maamarim' || String(data.sectionRef || '').startsWith('Likkutei Maamarim, ')) return;",s,count=1)
        assert count==1
        assert 'sourceAnchor.dataset.readerRef' in s
        # Four cited section numbers do not exist in this Reader. Never display
        # a neighbouring passage as the cited text. Keep the original wording,
        # and offer the exact existing Peri Tzadik sections within Connections.
        special={}
        for x in data['notes']:
            f=x['note']
            for link in f['sources']:
                if link['ref'] in ('Zohar Chadash','Megillat Taanit 13','Mishnat Chassidim'):
                    special[link['ref']]={'number':f['number'],'text':f['paragraphs'][0]['text'],
                        'related':[[a['ref'],a['url']] for a in f['sources'] if a['ref']!=link['ref']]}
        assert len(special)==3
        guard="""
  if (String(context?.originRef || '').startsWith('Likkutei Maamarim,')) {
    const lmSelection = ['Peri Tzadik, Purim 11','Peri Tzadik, Purim 12','Peri Tzadik, Purim 14','Peri Tzadik, Lech Lecha 15'].includes(ref);
    const lmNotes = __SUPPLIED_CONTEXT__;
    const lmContext = Object.prototype.hasOwnProperty.call(lmNotes,ref) ? lmNotes[ref] : null;
    if (lmSelection || lmContext) {
      openPanel(context.originRef, 'source');
      ++panelSeq;
      document.querySelector('#panel .panel-head .ttl').textContent = ref;
      const box = document.querySelector('#pContent');
      const title = ref.slice(0, ref.lastIndexOf(' '));
      const limit = title.endsWith('Purim') ? 8 : 11;
      const msg = lmSelection ? 'The footnote cites a section number that is unavailable in this edition. Choose one of the available sections below.' :
        'An exact passage is unavailable for this reference. The commentary below comes from footnote ' + lmContext.number + '.';
      box.innerHTML = '<div class="eyebrow">Source and connections</div><div class="link-item source-head full"><strong>' + esc(ref) + '</strong><p>' + esc(msg) + '</p>' +
        (lmContext ? '<p lang="en" dir="ltr">' + esc(lmContext.text) + '</p><h4>Other sources in this note</h4>' : '') +
        '<div class="acts" style="display:flex;flex-wrap:wrap;gap:8px"></div></div>';
      const options = lmSelection ? Array.from({length:limit},(_,i)=>{const dest=title+' '+(i+1);return [dest,'#/read/'+toHash(dest)]}) : lmContext.related;
      for(const [dest,url] of options){
        const choice = document.createElement('button');
        choice.type='button'; choice.textContent=dest;
        choice.onclick=()=>openSourceStudy(dest,context,url);
        box.querySelector('.acts').append(choice);
      }
      return;
    }
  }
""".replace('__SUPPLIED_CONTEXT__',json.dumps(special,ensure_ascii=False).replace('<',r'\u003c'))
        pat=r'async function openSourceStudy\(\s*ref,\s*context\s*=\s*\{\},\s*sourceUrl\s*=\s*[^)]*\)\s*\{'
        s,count=re.subn(pat,lambda m:m[0]+guard,s,count=1)
        assert count==1
        # Label the verified matching passage if the printed label is broader
        # or uses a different locator. Do not silently change the Word text.
        hook="  showLinkList(context.originRef || ref, 'Source and connections', list, c,"
        if hook in s:
            s=s.replace(hook, """  if (String(context.originRef || '').startsWith('Likkutei Maamarim,')) {
    if (ref === 'Kedushat Levi, Exodus, Tetzaveh 8') notice = 'The footnote cites Kedushat Levi on Purim. The matching passage appears under Tetzaveh 8 in this edition.';
    if (ref === 'Pri Etz Chaim, Gate of The New Month, Chanukah, and Purim') notice = 'This edition has six chapters in this gate. The seventh chapter cited in the note is unavailable.';
  }
"""+hook,1)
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
            anchor=ref+(':' if 1<=i<=16 else ' ')+str(row.get('n') or ordinal)
            for n in prior:
                old.update((anchor,s.get('ref')) for s in n.get('sources',[]))
                old_ids.update(v for v in [n.get('sourceId'),n.get('placementId')] if v)
            for k,(h,e) in enumerate(row['p']):
                assert 'footnote-marker' not in h+e
                for target in re.findall(r'data-ref="([^"]+)"',h+e):
                    anchors.add((anchor,html.unescape(target)))
                records.setdefault(anchor,[]).append((row,k,plain(h),plain(e)))
        keep=[]
        for item in all_links.get(ref,[]):
            pair=(item.get('a'),item.get('r'))
            if item.get('kind')=='word-source' or any(item.get(key) in old_ids for key in ['sourceId','placementId','noteId']):continue
            if pair in old and pair not in anchors:continue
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
    assert before in (3257,486),before
    write(DIR/'links.json',all_links)
    toc=read(DIR/'toc.json')
    toc['footnoteEdition']=REV
    write(DIR/'toc.json',toc)
    print('Replaced',before,'previous footnotes with 486 Word notes. All Hebrew and English body records preserved.')
    patch_shell(data)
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
    if(links!==1825) throw Error('Incorrect link count '+links);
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
        assert all(n['sourceId'].startswith('LMW26-') for row in rows for n in row.get('footnotes',[]))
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
    assert sorted(seen)==list(range(1,487))
    print('PASS: 19 sections and 486 exact Word notes, all Word IDs accounted for and matched to Hebrew phrases.')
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
    assert sorted(assigned)==list(range(1,487))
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
    write(Path('lm-reader-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
    print('PASS: previous notes absent, Reader, search and both ZIPs checked. All other book texts and tables of contents untouched.')
def live():
    pending=read(Path('lm-reader-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?lmverify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 19 Likkutei Maamarim sections, 486 notes, Connections index, TOC, version, caching, downloads index, search text.')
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
