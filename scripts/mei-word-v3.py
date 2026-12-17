"""Publish the December Mei HaShiloach Word edition as a complete replacement."""
from pathlib import Path
from zipfile import ZipFile
from tempfile import TemporaryDirectory
from collections import Counter,defaultdict
import concurrent.futures, copy, gzip, hashlib, html, json, re, sys, time, urllib.request, subprocess
import urllib.parse as up, xml.etree.ElementTree as ET, bisect, io, lzma
SITE=Path('dist')
LIB=SITE/'library'
MCP=SITE/'mcp-data'
REV='mei-word-v3-20261217'
TITLE='Mei HaShiloach'
SLUG='mei-hashiloach'
DIR=LIB/'data'/SLUG
SRC=Path('sources/akiva/overlays/mei-word-v3-20261217')
SHA='bd18fa8f3c61a62cc4157b5d0607246c203887016bdff88d6da8ed44bac2da15'
DOWNLOAD=LIB/'downloads/mei-hashiloach-complete.docx'
EDITION='Mei HaShiloach, expanded English footnotes v3 (December 2026)'
w='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
r='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
def sep(ref):return ' '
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

def wt(node):return ''.join(t.text or '' for t in node.iter(w+'t'))
def raw(s):return html.unescape(re.sub(r'<[^>]*>','',s))
def letters(s):return norm(raw(s))
def section(s):return TITLE+', '+s['key']

def align(z,source):
    # Orders differ: the printed numbering follows the references in the body,
    # not the numerical IDs in footnotes.xml. Keep the XML ID for verification.
    pieces=[];length=0;marks=[];legacy=[]
    with z.open('word/document.xml') as doc:
        pi=-1
        for _,p in ET.iterparse(doc,events=('end',)):
            if p.tag!=w+'p':continue
            pi+=1
            if pi<1785:
                assert p.find('.//'+w+'footnoteReference') is None
                p.clear()
                continue
            ids={t.get(w+'id') for t in p.iter(w+'footnoteReference')}
            for run in p.iter(w+'r'):
                sup=run.find(w+'rPr/'+w+'vertAlign')
                for x in run:
                    if x.tag==w+'footnoteReference':
                        marks.append((int(x.get(w+'id')),length,pi))
                    elif x.tag==w+'t' and x.text:
                        s=norm(x.text)
                        if sup is not None and sup.get(w+'val')=='superscript':
                            assert x.text.isdigit() and x.text in ids,(pi,x.text)
                            legacy.append((length,s))
                        pieces.append(s);length+=len(s)
            p.clear()
    assert len(legacy)==835 and sorted(n for n,_,_ in marks)==list(range(1,8298))
    stream=''.join(pieces)
    starts=[];pairs=[];p=0
    for sec in source:
        ref=section(sec)
        for row in sec['items']:
            for k,(h,e) in enumerate(row.get('p',[])):
                a,b=letters(h),letters(e)
                v=a+b
                idx=stream.find(v,p,p+len(v)+1100)
                assert idx!=-1 and v,(ref,k,p,v[:45])
                starts.append(idx)
                p=idx+len(v)
                pairs.append((ref,row['n'],k,idx,idx+len(a),p,h,e))
    assert len(pairs)==22494
    # Strip only typed superscripts that repeat a real reference in the very
    # same paragraph. They would otherwise show as unclickable legacy numbers.
    drops=defaultdict(list)
    for off,number in legacy:
        t=bisect.bisect_right(starts,off)-1
        ref,i,k,start,mid,end,h,e=pairs[t]
        assert off+len(number)<=end
        side=int(off>=mid)
        s=(h,e)[side]
        loc=off-(mid if side else start)
        at=[m.start() for m in re.finditer('[א-תA-Za-z0-9]',s)][loc]
        assert s[at:at+len(number)]==number,(ref,i,k,at,number)
        drops[(ref,i,k,side)].append((at,number))
    def clean(s,d):
        for at,number in sorted(d,reverse=True):
            assert s[at:at+len(number)]==number
            s=s[:at]+s[at+len(number):]
        return s
    plan=defaultdict(list);text={};kinds=Counter()
    for ref,i,k,start,mid,end,h,e in pairs:
        text[(ref,i,k)]=tuple(clean(v,drops.get((ref,i,k,side),[])) for side,v in enumerate((h,e)))
    for number,(wid,pos,pi) in enumerate(marks,1):
        t=bisect.bisect_left(starts,pos)-1
        ref,i,k,start,mid,end,h,e=pairs[t]
        heading=False;first=False
        if pos>end:
            t+=1
            ref,i,k,start,mid,end,h,e=pairs[t]
            first=True
            heading=pi in (4852,5416)
            assert k==0 and (pos==start or (heading and i==1))
            if heading:assert ref.endswith((', Melachim I',', For Shabbat'))
        he,en=map(plain,text[(ref,i,k)])
        assert he and len(he.encode('utf-16-le'))==len(he)*2,(ref,i,k)
        if first:
            cut=0
            kind='section heading' if heading else 'paragraph start'
        elif pos>=mid:
            cut=len(he)
            kind='paired Hebrew' if pos>mid else 'Hebrew phrase'
        else:
            # Keep the exact Hebrew word before a parenthesis, comma or verse number.
            target=pos-start
            for at,token in drops.get((ref,i,k,0),[]):
                if len(letters(h[:at]))<pos-start:target-=len(token)
            chars=[m.end() for m in re.finditer('[א-תA-Za-z0-9]',he)]
            cut=chars[target-1] if target else 0
            while cut<len(he) and '\u0591'<=he[cut]<='\u05c7' and he[cut] not in '־׀׃':cut+=1
            assert len(norm(he[:cut]))==target,(ref,i,k,target)
            kind='Hebrew word'
        kinds[kind]+=1
        plan[(ref,i)].append((number,wid,k,cut,kind,he,en))
    print('Aligned every Word reference',dict(kinds),'and identified',len(legacy),'duplicate superscripts.',flush=True)
    return plan,text

def expand(z,maps,plan):
    urls={v.get('Id'):v.get('Target') for v in ET.fromstring(z.read('word/_rels/footnotes.xml.rels')) if 'hyperlink' in v.get('Type')}
    notes={};count=Counter()
    seen=set();seen_specific=set()
    for item in ET.fromstring(z.read('word/footnotes.xml')):
        n=int(item.get(w+'id'))
        if n<1:continue
        assert n not in notes
        p,=item.findall(w+'p')
        rich=[];sources=[]
        for child in p:
            s=wt(child)
            if not s:continue
            run=child if child.tag==w+'r' else child.find(w+'r')
            assert run is not None and wt(run)==s
            d={'text':s}
            for flag,name in [('b','bold'),('i','italic')]:
                prop=run.find(w+'rPr/'+w+flag)
                if prop is not None and prop.get(w+'val') not in ('0','false','off'):d[name]=True
            if child.tag==w+'hyperlink':
                url=urls[child.get(r+'id')]
                if url.startswith(WEB+'library/'):
                    uri='#'+url.split('#',1)[1]
                    assert uri.startswith(('#/book/','#/read/')),uri
                    key=f'{n}|{uri}|{s}'
                    if key in maps['internal-specific']:seen_specific.add(key)
                    ref=maps['internal-specific'].get(key,maps['internal'].get(uri,up.unquote(uri[7:]).replace('_',' ')))
                    url=maps['books'].get(ref,'#/read/'+up.quote(ref.replace(' ','_'),safe=",:'-()_"))
                    con=url
                    count['internal']+=1
                    if ref in maps['books']:count['books']+=1
                    if ref in maps['missing']:count['unconfirmed']+=1
                else:
                    assert url.startswith('https://www.sefaria.org/'),url
                    path=up.unquote(up.urlsplit(url).path[1:]).replace('_',' ')
                    book,_,loc=path.partition('.')
                    ref=(book+' '+loc.replace('.',':')).strip()
                    key=f'{n}|{ref}|{s}'
                    if key in maps['sefaria']:
                        seen.add(key)
                        ref=maps['sefaria'][key]
                        url='https://www.sefaria.org/'+up.quote(ref.replace(' ','_'),safe=",:'-()_")
                        count['repointed']+=1
                    con='https://www.sefaria.org/api/links/'+up.quote(ref,safe='')+'?with=all'
                    count['sefaria']+=1
                assert ref.strip() and not re.search(r'[\s<>"]',url),(n,url)
                d.update(href=url,readerRef=ref)
                sources.append(dict(ref=ref,url=url,connectionsUrl=con,role='source',readerRef=ref))
            rich.append(d)
        while rich and not rich[0]['text'].strip():rich.pop(0)
        while rich and not rich[-1]['text'].strip():rich.pop()
        rich[0]['text']=rich[0]['text'].lstrip()
        rich[-1]['text']=rich[-1]['text'].rstrip()
        s=wt(item).strip()
        assert s and ''.join(d['text'] for d in rich)==s
        notes[n]=(dict(language='en',text=s,rich=rich),sources)
    assert len(notes)==8297 and count['internal']==4746 and count['sefaria']==3916
    assert set(maps['sefaria'])==seen,sorted(set(maps['sefaria'])-seen)[:5]
    assert set(maps['internal-specific'])==seen_specific,sorted(set(maps['internal-specific'])-seen_specific)[:5]
    print('Word extraction: all 8,297 notes and 8,662 link captions checked.',dict(count),flush=True)
    byrow=defaultdict(list)
    numbers=[]
    for anchor,ls in plan.items():
        for num,wid,k,cut,kind,he,en in ls:
            p,sources=notes[wid]
            sid=f'MHV3-{num:04d}'
            f=dict(number=num,sourceId=sid,placementId=sid+'-1',kind='source',paragraphs=[p],sources=sources,
                   nativeConnections=[],provenance=dict(edition=REV,printedNumber=num,wordId=wid,placement=kind),
                   phraseIndex=k,heCharOffset=cut,heWord=len(he[:cut].split()),heAnchorPrefix=he[:cut])
            byrow[anchor].append(f)
            numbers.append(num)
    assert numbers==list(range(1,8298))
    return byrow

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


"""Install the bundled Mei HaShiloach v3 note and cache behavior, scoped to its sections."""
import json as _json
import re as _re
import subprocess as _subprocess
from pathlib import Path as _Path
from tempfile import TemporaryDirectory as _TemporaryDirectory


def patch_shell(lib, rev, scope, missing=(), books=None):
    books = books or {}
    assert all(_re.fullmatch(r'#/book/[^<>"\s]+',url) for url in books.values())
    lib = _Path(lib)
    assert _re.fullmatch(r'[A-Za-z0-9._-]+', rev)
    refs = sorted(set(scope))
    assert refs and all(x.startswith('Mei HaShiloach, ') for x in refs)
    encode = lambda a: _json.dumps(a, separators=(',', ':')).replace('<', '\\u003c')
    marker = '/* Mei Word notes ' + rev + ' */'
    hook = "const primary = {sourceRef:ref, category:'Cited source', sourceUrl};"
    data = 'const editionDataUrl = url => '
    targets = [lib/'index.html', lib/'open/index.html']
    for page in targets:
        if not page.exists():
            continue
        s = page.read_text()
        if marker in s or (page.parent.name=='open' and data not in s):
            continue
        assert s.count(data)==1 and s.count(hook)==1
        assert 'sourceAnchor.dataset.readerRef' in s and 'it.footnotes' in s
        # Keep paragraph and permalinks on the November bundled edition.
        s = _re.sub(r'const meiStudyRefs = new Set\(\[[\s\S]*?\]\);',
                    'const meiStudyRefs = new Set([]);',s,count=1)
        s = s.replace('Interlinear · Bereishit–Bo</span>', 'Complete interlinear edition</span>')
        s = _re.sub(r"\n\s*: d\.sectionRef\.startsWith\('Mei HaShiloach,'\) && d\.sectionRef\.endsWith\(', Lech Lecha'\)\n\s*\? 'mei-hashiloach-lech-lecha-interlinear\.docx' : null;",' : null;',s)
        s = _re.sub(r"\$\{title === 'Mei HaShiloach' \? [^\n]*?mei-hashiloach-lech-lecha-interlinear\.docx[^\n]*?\}",'',s)
        s = _re.sub(r"(?m)^(\s*'Mei HaShiloach': \{d:')[^\n]*?('\},?\s*)$",
                    r'\g<1>Teachings of Rabbi Mordechai Yosef Leiner of Izbica on the Torah, the festivals, Tanach and the Talmud. Volumes I and II and the Likkutim in Hebrew and English, with 8,297 expanded source notes.\g<2>',s)
        defs = marker + '\n' + r"""
const meiWordSections = new Set(WORD_SECTIONS);
const meiWordMissing = WORD_MISSING;
const meiWordBooks = new Map(WORD_BOOKS);
const meiWordRef = value => {
  const t = String(value || '');
  return meiWordSections.has(t) || meiWordSections.has(t.replace(/[ :]\d+$/, ''));
};
const meiWordDownload = path => typeof path === 'string' && /^(?:downloads\/mei-hashiloach-complete\.docx|downloads\/books\/mei-hashiloach\.zip)$/.test(path)
  ? path + '?edition=REVISION' : path;
""".replace('WORD_SECTIONS',encode(refs)).replace('WORD_MISSING',encode(sorted(set(missing)))).replace('WORD_BOOKS',encode(sorted(books.items()))).replace('REVISION',rev)
        rule = ("(url.startsWith('data/mei-hashiloach/') || url.startsWith('data/cited/') || "
                "url==='data/catalog.json' || url==='data/files.json' || url==='data/parallels/mei-hashiloach.json' || "
                "url==='data/packs/sources.json') ? url + (url.includes('?') ? '&' : '?') + 'edition=" + rev + "' : ")
        s = s.replace(data,defs+data+rule,1)
        if books:
            safe = 'const safeFootnoteUrl = url => '
            assert s.count(safe)==1
            s = s.replace(safe,safe+encode(sorted(set(books.values())))+'.includes(String(url || "")) || ',1)
            s = s.replace("String(run.href).startsWith('#/read/') ? ''", "(String(run.href).startsWith('#/read/') || String(run.href).startsWith('#/book/')) ? ''")
        for name in ('d.file','d.downloadDocx','book.file'):
            s = s.replace('href="'+chr(36)+'{esc('+name+')}"','href="'+chr(36)+'{esc(meiWordDownload('+name+'))}"')
        q=chr(96)
        name=q+'downloads/books/'+chr(36)+'{slug}.zip'+q
        s=s.replace('const bookZipFile = slug => '+name+';', 'const bookZipFile = slug => meiWordDownload('+name+');')
        mount=r'async function mountConnectedIdeas\(\s*data,\s*sectionElement\s*\)\s*\{'
        s,count = _re.subn(mount,lambda m:m[0]+"\n  if (meiWordSections.has(data.sectionRef)) return;\n  ",s,count=1)
        assert count==1
        # When the chapter cannot be established, retain the original Word note
        # in the Connections panel and give a search route instead of guessing.
        fallback=r"""
  if (meiWordRef(context?.originRef)) {
    if (/^Zohar [1-3]:\d+[ab]$/.test(ref)) primary.ykFolio=ref;
    const book = meiWordBooks.get(ref) || (sourceUrl.startsWith('#/book/') && [...meiWordBooks.values()].includes(sourceUrl) ? sourceUrl : '');
    const missing = meiWordMissing.some(value => sourceConnections.normalizeRef(value) === ref);
    const broad = /^https:\/\/(?:www\.)?sefaria\.org\//.test(sourceUrl) && !/\d/.test(ref);
    if ((book || missing || broad) && context.ykNote) {
      c.innerHTML='<div class="eyebrow">Source and connections</div><section class="link-item source-head full"><strong></strong><p class="connection-status"></p><div class="acts"><a target="_blank" rel="noopener noreferrer"></a></div><h4>From the Mei HaShiloach footnote</h4><p lang="en" dir="ltr" class="mei-note-quote"></p></section>';
      c.querySelector('strong').textContent=ref;
      c.querySelector('.mei-note-quote').textContent=context.ykNote;
      c.querySelector('.connection-status').textContent=book?'This citation opens at the book level. Use the table of contents to choose a passage.':missing?'This edition has no confirmed match for the cited passage.':'This link identifies a work or section without a passage number.';
      const link=c.querySelector('.acts a');
      if (book) {
        link.removeAttribute('target');
        link.href=book;
        link.textContent='Open table of contents in the Reader';
        return;
      }
      link.href=missing?'https://www.sefaria.org/search?q='+encodeURIComponent(ref):sourceUrl;
      link.textContent=missing?'Search Sefaria for this citation ↗':'Browse the source on Sefaria ↗';
      return;
    }
  }
"""
        s = s.replace(hook,hook+fallback,1)
        js = max(_re.findall(r'<script[^>]*>(.*?)</script>',s,flags=_re.S),key=len)
        with _TemporaryDirectory() as tmp:
            code=_Path(tmp)/'reader.mjs'
            code.write_text(js)
            _subprocess.run(['node','--check',str(code)],check=True)
        page.write_text(s)
    sw=lib/'sw.js'
    text=sw.read_text()
    if rev not in text:
        pattern='const SHELL = '+chr(96)+'([^'+chr(96)+']+)'+chr(96)
        text,n=_re.subn(pattern,lambda m:m[0][:-1]+'-'+rev+chr(96),text,count=1)
        assert n==1
        sw.write_text(text)
    assert marker in (lib/'index.html').read_text() and rev in sw.read_text()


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
            v=[x for x in values if not (isinstance(x,str) and x.rpartition(' ')[0] in sections and x.rpartition(' ')[2].isdigit())]
            if v or not values:out[ref]=v
        for ref,items in requested.get(slug,{}).items():
            out.setdefault(ref,[]).extend(sorted(items))
        if out!=original:
            write(p,out);updated+=1
            registered.add(slug)
    if index.exists() and registered!=set(read(index)):write(index,sorted(registered))
    print('Reconciled reverse citations for this book in',updated,'index files.')


def replace_info(v):
    if isinstance(v,list):return [replace_info(x) for x in v]
    if isinstance(v,dict):return {k:replace_info(x) for k,x in v.items()}
    if isinstance(v,str):return v.replace('5,173','8,297').replace('5173 numbered','8297 numbered').replace('Akiva Publishing interlinear edition with source notes and parallels (November 2026)',EDITION)
    return v

def build(mode,source,word,maps):
    assert len(source)==286 and digest(word)==SHA
    scope={section(s) for s in source}
    with ZipFile(io.BytesIO(word)) as z:
        plan,cleaned=align(z,source)
        notes=expand(z,maps,plan)
    assert len(scope)==286 and len(notes)==1368
    toc=read(DIR/'toc.json')
    indexed={l['ref']:l for l in leaves(toc['toc'])}
    assert set(indexed)==scope,(len(indexed),sorted(scope-set(indexed))[:3],sorted(set(indexed)-scope)[:3])
    apply=mode=='apply'
    prior=0;paths=[];seen=[];expected={};changes=0
    routes=read(DIR/'links.json') if (DIR/'links.json').is_file() else {}
    old_routes=set(routes)-scope
    if apply:
        patch_shell(LIB,REV,scope,maps['missing'],maps['books'])
        DOWNLOAD.write_bytes(word)
    assert DOWNLOAD.read_bytes()==word
    assert REV in (LIB/'index.html').read_text()
    render_test({'notes':[{'note':n} for l in notes.values() for n in l]})
    for sec in source:
        ref=section(sec)
        leaf=indexed[ref]
        assert leaf.get('sep',' ' )==' ' and leaf.get('depth',1)==1,(ref,leaf)
        path=DIR/(str(leaf['id'])+'.json')
        paths.append(path)
        rows=read(path)
        saved=copy.deepcopy(without_notes(rows))
        original={r['n']:r['p'] for r in sec['items'] if 'p' in r}
        assert len(original)==sum('p' in row for row in rows),ref
        old=set();oldids=set();anchors=set();incoming=[]
        for ix,row in enumerate(rows):
            if apply:
                was=row.pop('footnotes',[])
                prior+=len(was)
                row.pop('sourceVolume',None)
                if 'p' not in row:assert not was
            if 'p' not in row:
                assert not row.get('footnotes')
                continue
            i=row['n']
            a=ref+' '+str(i)
            assert a not in expected
            assert len(original[i])==len(row['p']),(a,'phrase count')
            for k,pair in enumerate(row['p']):
                before=original[i][k]
                after=list(cleaned[ref,i,k])
                assert list(map(plain,pair)) in (list(map(plain,before)),list(map(plain,after))),(a,k,'unexpected text',str(pair)[:100])
                for side in [0,1]:
                    if before[side]!=after[side]:
                        changes+=1
                        if apply:
                            pair[side]=after[side]
                            saved[ix]['p'][k][side]=after[side]
                assert list(map(plain,pair))==list(map(plain,after)),(a,k)
                assert 'footnote-marker' not in ''.join(pair)
                for target in re.findall(r'data-ref="([^"]+)"',''.join(pair)):
                    anchors.add((a,html.unescape(target)))
            target=notes.get((ref,i),[])
            if apply:
                for f in was:
                    old.update((a,s.get('ref')) for s in f.get('sources',[]))
                    oldids.update(v for v in [f.get('sourceId'),f.get('placementId')] if v)
                anchors.update((a,s['ref']) for s in row.get('connections',[]) if s.get('ref'))
                if target:
                    row['footnotes']=target
                    row['sourceVolume']=EDITION
            assert row.get('footnotes',[])==target,(a,'Reader notes differ from Word')
            expected[a]=[]
            for n in target:
                num=n['number'];k=n['phraseIndex']
                he=plain(row['p'][k][0])
                p=n['heCharOffset']
                assert 0<=p<=len(he) and he[:p]==n['heAnchorPrefix'],(a,num)
                expected[a].append([str(num),plain(n['paragraphs'][0]['text']),k,'h',p])
                seen.append(num)
                for link in n['sources']:incoming.append((a,link['ref'],link['url']))
        if apply:
            assert without_notes(rows)==saved,ref
            keep=[]
            for item in routes.get(ref,[]):
                pair=(item.get('a'),item.get('r'))
                if item.get('kind')=='word-source' or any(item.get(key) in oldids for key in ['sourceId','placementId','noteId']):continue
                if pair not in anchors and (pair in old or item.get('c')=='Other'):continue
                keep.append(item)
            linked={(l.get('a'),l.get('r')) for l in keep}
            for a,r,url in incoming:
                if (a,r) in linked:continue
                linked.add((a,r))
                keep.append(dict(a=a,r=r,c='Primary Sources',kind='word-source',sourceUrl=url))
            routes[ref]=keep
            write(path,rows)
        linked={(l.get('a'),l.get('r')) for l in routes[ref]}
        assert all((a,r) in linked for a,r,_ in incoming),ref
    assert seen==list(range(1,8298)),[(a,b) for a,b in enumerate(seen,1) if a!=b][:6]
    assert len(expected)==1508 and changes>0
    if apply:
        print('Replaced',prior,'prior annotations with',len(seen),'Word notes. Matched all 22,494 pairs. Cleaned',changes,'phrase sides of duplicate superscripts.',flush=True)
        assert prior>0
        write(DIR/'links.json',routes)
        update_cited(routes,scope)
        toc=replace_info(toc)
        toc['footnoteEdition']=REV
        toc['footnoteImportInfo']=dict(edition=EDITION,notes=len(seen),firstNumber=1,lastNumber=len(seen),sourceLinks=8662,sha256=SHA)
        write(DIR/'toc.json',toc)
        catalog=read(LIB/'data/catalog.json')
        book,=[b for b in catalog if b['slug']==SLUG]
        book.update(replace_info(book))
        book['footnoteEdition']=REV
        if 'footnoteImportInfo' in book:book['footnoteImportInfo']=toc['footnoteImportInfo']
        write(LIB/'data/catalog.json',catalog)
    else:
        assert toc['footnoteEdition']==REV and toc['footnoteImportInfo']['notes']==8297
        audit(expected,scope,paths)

def audit(expected,scope,paths):
    index=MCP/'text'/f'{SLUG}.json'
    info=read(index)
    parts=[index.with_name(SLUG+f'.part{i}.json') for i in range(1,info.get('parts',0)+1)] or [index]
    found=set()
    for part in parts:
        for p in read(part)['paras']:
            a=p['r']
            if 'p' not in p or a.rpartition(' ')[0] not in scope:continue
            assert a in expected and a not in found,('Unexpected paragraph',a,part.name)
            found.add(a)
            notes=p.get('f',[])
            assert len(notes)==len(expected[a]),(a,len(notes),len(expected[a]))
            for actual,wanted in zip(notes,expected[a]):
                assert str(actual[0])==wanted[0] and actual[2:]==wanted[2:],(a,actual[0],actual[2:],wanted[0],wanted[2:])
                assert actual[1].split()==wanted[1].split(),(a,actual[0],'Search text mismatch')
    assert found==set(expected),(len(found),'missing search paragraphs',sorted(set(expected)-found)[:4])
    paths+=[DIR/'toc.json',DIR/'links.json',DOWNLOAD]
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
    print('PASS: 8,297 new placements, all previous notes gone. Search and ZIPs checked. All other text files unchanged.')
    write(Path('mei-word-v3-proof.json'),{name:digest((SITE/name).read_bytes()) for name in watch})
def live():
    pending=read(Path('mei-word-v3-proof.json'))
    def probe(name):
        try:
            req=urllib.request.Request(WEB+name+'?meiv3verify='+str(time.time_ns()),headers={'Cache-Control':'no-cache'})
            with urllib.request.urlopen(req,timeout=35) as r:
                return r.status==200 and digest(r.read())==pending[name]
        except OSError:return False
    for attempt in range(15):
        names=list(pending)
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            for name,ok in zip(names,pool.map(probe,names)):
                if ok:del pending[name]
        if not pending:
            print('LIVE VERIFIED: All 286 Mei HaShiloach sections, 8,297 notes, v3 Word download, Connections index, TOC, version, caching, downloads index, search text.')
            return
        print('Waiting for publication:',len(pending),list(pending)[:4],flush=True)
        time.sleep(10)
    raise RuntimeError('Publication still pending: '+str(list(pending)[:10]))
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='live':live()
    else:
        assert mode in ('apply','audit')
        source=json.loads(gzip.decompress(Path("sources/akiva/mei-edition/Mei_HaShiloach.part1.json.gz").read_bytes()))
        word=(SRC/'mei-hashiloach-expanded-footnotes-v3.docx').read_bytes()
        data=(SRC/'links.json.xz').read_bytes()
        assert digest(data)=='ae21e2ad6e3add895d07afc26a3575f3ea8c4297720fd73deb0fd9b50d843a95'
        build(mode,source,word,json.loads(lzma.decompress(data)))
