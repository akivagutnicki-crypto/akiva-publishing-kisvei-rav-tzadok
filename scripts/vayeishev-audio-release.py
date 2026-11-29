#!/usr/bin/env python3
"""Publish nine paired shiurim while preserving every existing reader asset."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys

spec=importlib.util.spec_from_file_location('audio_release',Path(__file__).with_name('audio-library-release.py'))
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT=Path('.vayeishev-audio-site')
release.META=Path('vayeishev-audio-publication.json')
release.STATE=Path('vayeishev-audio-baseline.json')
release.REPORT=Path('vayeishev-audio-verification.json')
release.MANIFEST=Path('incoming/vayeishev-chanukah-20261129/manifest.json')
release.MARK='vayeishev-audio-20261129'
release.GUARDS=release.GUARDS+['library/audio/catalog.json']
manifest=json.loads(release.MANIFEST.read_text())
parts=json.loads(release.MANIFEST.with_name('audio-parts.json').read_text())
rendered={r['id']:r for r in json.loads(Path('review/vayeishev-shiurim/render-summary.json').read_text())}
assert len(manifest['tracks'])==9

def tracks():
    result=[]
    for source in manifest['tracks']:
        t={k:v for k,v in source.items() if not k.endswith('Local')}
        proof=rendered[t['id']]
        assert proof['allBodyContentReviewed'] and proof['allFootnotesPresent'],'Incomplete transcript: '+t['id']
        t.update(pdfPages=proof['pdfPages'],pdfSha256=proof['pdfSha256'],chunks=parts[str(t['shiur'])])
        result.append(t)
    return result

def assets():
    return ['audio-library.js','audio/catalog.json']+[t[k] for t in tracks()+[manifest['compendium']] for k in ('pdf','docx')]

def allowed():
    return {'library/index.html','library/sw.js','library/responsive-ui.js'}|{'library/'+x for x in assets()}|{'library/'+t['audio'] for t in tracks()}

def apply():
    root=release.ROOT
    release.patch_reader(root)
    html=root/'library/index.html'
    text=html.read_text()
    for name in ('audio-library.js','audio-library.css'):
        text,n=re.subn(r'('+re.escape(name)+r')(?:\?[^"<>]*)?(\")',rf'\1?v={release.MARK}\2',text)
        assert n==1,'Unknown audio asset reference: '+name
    html.write_text(text)
    original=json.loads((root/'library/audio/catalog.json').read_text())
    release.base.write_json('vayeishev-audio-original-catalog.json',original)
    added=tracks()
    ids={t['id'] for t in added}
    assert not ids & {t['id'] for t in original['tracks']},'Shiur IDs already published; review before replacing'
    for t in added:
        for k in ('pdf','docx'):
            source=Path('dist/library')/t[k]
            assert release.base.digest(source)==t[k+'Sha256'],k+' differs from proof: '+t['id']
        dest=root/'library'/t['audio'];dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('wb') as out:
            for part in t['chunks']:
                source=Path(part['path'])
                assert source.stat().st_size==part['bytes'] and release.base.digest(source)==part['sha256'],'Recording part mismatch'
                with source.open('rb') as stream:shutil.copyfileobj(stream,out)
        assert dest.stat().st_size==t['audioBytes'] and release.base.digest(dest)==t['audioSha256'],'Recording differs from original'
    for name in assets():
        if name=='audio/catalog.json':continue
        dest=root/'library'/name;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(Path('dist/library')/name,dest)
    comp=manifest['compendium'];proof=rendered['compendium']
    assert proof['allBodyContentReviewed'] and proof['allFootnotesPresent']
    assert release.base.digest(root/'library'/comp['pdf'])==proof['pdfSha256']
    assert release.base.digest(root/'library'/comp['docx'])==comp['docxSha256']
    original['tracks'] += [{k:v for k,v in t.items() if k not in ('chunks','sourceDocx')} for t in added]
    original.setdefault('collections',[]).append({'id':'vayeishev-chanukah','title':'Vayeishev and Chanukah — all nine shiurim','pdf':comp['pdf'],'docx':comp['docx'],'pdfPages':proof['pdfPages'],'footnotes':85})
    release.base.write_json(root/'library/audio/catalog.json',original)
    release.base.write_json('vayeishev-audio-catalog.json',original)
    print('Nine original recordings, matching PDFs/Word files and unified volume prepared; all earlier Audio entries retained.')

def verify():
    release.verify()
    before=json.loads(Path('vayeishev-audio-original-catalog.json').read_text())
    after=json.loads((release.ROOT/'library/audio/catalog.json').read_text())
    assert after['tracks'][:len(before['tracks'])]==before['tracks'],'Earlier Audio entries changed'
    assert len(after['tracks'])==len(before['tracks'])+9
    prior=before.get('collections',[])
    assert after['collections'][:len(prior)]==prior,'Earlier collections changed'
    print(f"Preserved {len(before['tracks'])} earlier Audio entries and added exactly nine matched shiurim.")

release.tracks=tracks
release.assets=assets
release.allowed=allowed
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='apply':apply()
    elif mode=='metadata':release.metadata()
    elif mode=='restore':release.restore(sys.argv[2])
    elif mode=='verify':verify()
    elif mode=='guard':release.guard()
    elif mode=='published':release.published()
    else:raise SystemExit('Unknown action')
