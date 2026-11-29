#!/usr/bin/env python3
"""Publish the 72 sourced Zakutinsky shiurim (recordings in R2) while preserving every existing reader asset."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import time
import urllib.request

spec=importlib.util.spec_from_file_location('audio_release',Path(__file__).with_name('audio-library-release.py'))
release=importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT=Path('.zakutinsky-audio-site')
release.META=Path('zakutinsky-audio-publication.json')
release.STATE=Path('zakutinsky-audio-baseline.json')
release.REPORT=Path('zakutinsky-audio-verification.json')
release.MANIFEST=Path('incoming/zakutinsky-shiurim-20261129/manifest.json')
release.MARK='zakutinsky-audio-20261129'
release.GUARDS=release.GUARDS+['library/audio/catalog.json']
manifest=json.loads(release.MANIFEST.read_text())
REPLACED={'avraham-and-david','who-is-amalek-part-2'}  # earlier drafts of shiurim 17 and 2, superseded by the sourced edition
assert len(manifest['tracks'])==72

def tracks():
    return manifest['tracks']

def assets():
    names=['audio-library.js','audio/catalog.json']+[t[k] for t in tracks() for k in ('pdf','docx')]
    comp=manifest.get('compendium')
    if comp: names+=[comp[k] for k in ('pdf','docx') if comp.get(k)]
    return names

def allowed():
    return {'library/index.html','library/sw.js','library/responsive-ui.js'}|{'library/'+x for x in assets()}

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
    release.base.write_json('zakutinsky-audio-original-catalog.json',original)
    for t in tracks():
        for k in ('pdf','docx'):
            assert release.base.digest(Path('dist/library')/t[k])==t[k+'Sha256'],k+' differs from proof: '+t['id']
        assert t['audio'].startswith('https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/')
    for name in assets():
        if name=='audio/catalog.json':continue
        dest=root/'library'/name;dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(Path('dist/library')/name,dest)
    ids={t['id'] for t in tracks()}
    kept=[t for t in original['tracks'] if t['id'] not in REPLACED]
    assert not ids & {t['id'] for t in kept},'Shiur IDs already published; review before replacing'
    original['tracks']=kept+[{k:v for k,v in t.items() if k!='shiur'} for t in tracks()]
    comp=manifest.get('compendium')
    if comp:
        original.setdefault('collections',[]).append({'id':'zakutinsky-rav-tzadok','title':comp['title'],'pdf':comp.get('pdf',''),'docx':comp['docx'],'footnotes':comp['footnotes']})
    release.base.write_json(root/'library/audio/catalog.json',original)
    release.base.write_json('zakutinsky-audio-catalog.json',original)
    print(f'{len(ids)} sourced shiurim prepared with Word and PDF transcripts; {len(kept)} other Audio entries retained.')

def verify():
    release.verify()
    before=json.loads(Path('zakutinsky-audio-original-catalog.json').read_text())
    after=json.loads((release.ROOT/'library/audio/catalog.json').read_text())
    kept=[t for t in before['tracks'] if t['id'] not in REPLACED]
    assert after['tracks'][:len(kept)]==kept,'Earlier Audio entries changed'
    assert len(after['tracks'])==len(kept)+72
    prior=before.get('collections',[])
    assert after.get('collections',[])[:len(prior)]==prior,'Earlier collections changed'
    print(f'Preserved {len(kept)} earlier Audio entries and added 72 sourced shiurim.')

def published():
    report=json.loads(release.REPORT.read_text())
    expected=report['expected']|{k:v for k,v in json.loads(release.STATE.read_text())['files'].items() if k in release.GUARDS and k not in allowed()}
    for attempt in range(12):
        try:
            actual={k:release.base.live_digest(k) for k in expected}
            assert actual==expected,'Published bytes have not converged'
            for t in tracks():
                req=urllib.request.Request(t['audio'],headers={'Range':'bytes=0-1023','User-Agent':'akiva-audio-check'})
                with urllib.request.urlopen(req,timeout=30) as r:
                    assert r.status==206 and r.headers['Content-Range']==f"bytes 0-1023/{t['audioBytes']}",'R2 range check failed: '+t['id']
            print('Live catalog, 72 transcripts and R2 byte-range playback verified.')
            return
        except Exception as error:
            print(f'Live check {attempt+1}: {error}',flush=True)
            if attempt==11: raise
            time.sleep(15)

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
    elif mode=='published':published()
    else:raise SystemExit('Unknown action')
