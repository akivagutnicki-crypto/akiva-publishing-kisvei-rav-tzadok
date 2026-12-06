#!/usr/bin/env python3
"""Publish maamar navigation over the complete current Reader and update only its Sod Yesharim index entries."""
import importlib.util, json, re, shutil, sys
from pathlib import Path

def module(name, filename):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(filename));m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
release=module('audio_release','audio-library-release.py')
patcher=module('sy_patch','sod-yesharim-reader-patch.py')
headings=module('sy_headings','sod_yesharim_headings.py')
indexer=module('sy_index','merge-sod-yesharim-mafteach.py')
release.ROOT=Path('.sod-navigation-site');release.META=Path('sy-navigation-publication.json');release.STATE=Path('sy-navigation-baseline.json');release.REPORT=Path('sy-navigation-verification.json')
release.GUARDS+=['library/audio/catalog.json','library/data/sod-yesharim/toc.json','mcp-data/mafteach/glossary.json']
MARK=patcher.VERSION
DELTA=Path('sy-navigation-mafteach-delta.json')
STATIC=['library/index.html','library/sw.js','library/sefer-shiurim.js','library/sod-yesharim-navigation.js','library/sod-yesharim-navigation.css','library/data/files.json']
def allowed():
    out=set(STATIC)|{'library/data/sod-yesharim/'+name for name in json.loads(Path('sy-navigation-book-files.json').read_text())}
    out.update(json.loads(DELTA.read_text())['changed']);return out
release.allowed=allowed

def apply():
    root=release.ROOT;book=root/'library/data/sod-yesharim'
    original={p.name:json.loads(p.read_text()) for p in book.glob('*.json') if p.stem.isdigit()}
    headings.apply(root)
    for name, rows in original.items():
        after=json.loads((book/name).read_text())
        assert [r for r in rows if not r.get('sy')] == [r for r in after if not r.get('sy')], 'Body or source notes changed: '+name
    Path('sy-navigation-book-files.json').write_text(json.dumps(sorted([*original,'toc.json','navigation.json'])))
    nav=json.loads((book/'navigation.json').read_text());assert nav['counts']=={'sections':74,'maamarim':628,'paragraphs':1587}
    for kind in ['js','css']:shutil.copyfile('dist/library/sod-yesharim-navigation.'+kind,root/('library/sod-yesharim-navigation.'+kind))
    p=root/'library/index.html';p.write_text(patcher.patch(p.read_text()))
    p=root/'library/sefer-shiurim.js';p.write_text(patcher.patch_audio(p.read_text()))
    for name in ['index.html','sw.js']:
        p=root/'library'/name;text=p.read_text()
        for asset in ['sefer-shiurim.js','mafteach-search.js','sod-yesharim-navigation.js','sod-yesharim-navigation.css']:
            text=re.sub(re.escape(asset)+r"\?v=[^'\"<>\s]+",asset+'?v='+MARK,text)
        if name=='sw.js' and "rel.startsWith('data/sod-yesharim/')" not in text:
            text=text.replace("rel.startsWith('data/takanat-hashavin/')", "rel.startsWith('data/sod-yesharim/') || rel.startsWith('data/takanat-hashavin/')", 1)
        if name=='sw.js' and re.search(r"const SHELL = `sod-yesharim-maamarim-\d+-",text):
            # A new navigation version renames the cached shell, so installed Readers fetch the new contents.
            text=re.sub(r"(const SHELL = `)sod-yesharim-maamarim-\d+-",lambda m:m.group(1)+MARK+'-',text,count=1)
        elif name=='sw.js' and MARK+'-' not in text:
            text=text.replace('const SHELL = `','const SHELL = `'+MARK+'-',1)
        if name=='sw.js' and './sod-yesharim-navigation.js?v=' not in text:
            text=text.replace('const SHELL_FILES = [',"const SHELL_FILES = [\n  './sod-yesharim-navigation.js?v="+MARK+"', './sod-yesharim-navigation.css?v="+MARK+"', './data/sod-yesharim/navigation.json',",1)
        p.write_text(text)
    delta=indexer.merge(root);DELTA.write_text(json.dumps(delta))
    print('Prepared 628 maamar views and complete topic contents; original Hebrew, English, notes and citations preserved.')
    print('Mafteach heading entries:',delta['oldHeadingEntries'],'->',delta['newHeadingEntries'])

def verify():
    release.verify()
    root=release.ROOT;nav=json.loads((root/'library/data/sod-yesharim/navigation.json').read_text())
    entries=json.loads(Path('sources/mafteach/sod-yesharim-navigation.json').read_text())
    assert len(entries)==3697
    # Every heading resolves to one of the stable original paragraph references.
    valid={s['ref']+':'+str(p['n']) for s in nav['sections'] for m in s['maamarim'] for p in m['paragraphs']}
    assert all(e['r'][0][1] in valid for e in entries)
    for s in nav['sections']:
        nums=[p['n'] for m in s['maamarim'] for p in m['paragraphs']]
        assert len(nums)==s['paragraphs'] and len(nums)==len(set(nums))
    print('All 1,587 paragraphs have exactly one maamar; all 3,697 Mafteach entries resolve to canonical paragraphs.')

def published():
    report=json.loads(release.REPORT.read_text())
    names=STATIC+['library/data/sod-yesharim/toc.json','library/data/sod-yesharim/navigation.json','mcp-data/mafteach/text/axj.txt','mcp-data/mafteach/glossary.json','mcp-data/mafteach/passage/sod-yesharim-vayeshev-7.json']
    for name in names:assert release.base.live_digest(name)==report['expected'][name], 'Live content differs: '+name
    print('Live maamar contents, Reader integration and Mafteach navigation entries verified.')

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='restore':release.restore(sys.argv[2])
    else:{'metadata':release.metadata,'apply':apply,'verify':verify,'guard':release.guard,'published':published}[mode]()
