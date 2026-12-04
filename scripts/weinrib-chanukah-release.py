#!/usr/bin/env python3
"""Publish Rabbi Weinrib's matched recording, documents, passage link and recent list."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import urllib.request

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.weinrib-chanukah-site')
release.META = Path('weinrib-chanukah-publication.json')
release.STATE = Path('weinrib-chanukah-baseline.json')
release.REPORT = Path('weinrib-chanukah-verification.json')
manifest = json.loads(Path('incoming/weinrib-chanukah-20261204/manifest.json').read_text())
track, MARK = manifest['track'], manifest['mark']
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json', track['pdf'], track['docx']]
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def upload():
    source = Path(manifest['recording'])
    with urllib.request.urlopen(manifest['sourceAudio'], timeout=120) as response, source.open('wb') as output:
        shutil.copyfileobj(response, output)
    assert source.stat().st_size == track['audioBytes']
    assert release.base.digest(source) == track['audioSha256'], 'Source recording differs from supplied attachment'
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    common = ['aws', 's3api', '--endpoint-url', endpoint]
    head = subprocess.run(common + ['head-object', '--bucket', 'akiva-audio', '--key', source.name], capture_output=True, text=True)
    if head.returncode == 0:
        old = json.loads(head.stdout)
        assert old['ContentLength'] == track['audioBytes'] and old.get('Metadata', {}).get('sha256') == track['audioSha256'], 'Existing recording differs'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + source.name,
                        '--endpoint-url', endpoint, '--content-type', 'audio/mpeg',
                        '--metadata', 'sha256=' + track['audioSha256'], '--only-show-errors'], check=True)
    request = urllib.request.Request(track['audio'], headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=120) as response:
        digest = hashlib.sha256(); size = 0
        while block := response.read(1024 * 1024):
            digest.update(block); size += len(block)
    assert digest.hexdigest() == track['audioSha256'] and size == track['audioBytes']
    print('Published recording matches the supplied MP3 byte for byte.')


def apply():
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('weinrib-chanukah-original.json', {'catalog': catalog, 'links': links})
    # The existing catalogs append additions. Preserve that order across all sources.
    # The passage-only Chanukah-15 shiur was added immediately before Haber Chanukah.
    if not catalog.get('additionOrder'):
        idx = json.loads((root / 'audio/shiurim-transcripts.json').read_text())
        extra = json.loads((root / 'audio/sefer-extra-tracks.json').read_text()).get('tracks', [])
        previous = catalog['tracks']
        tail = [t for t in previous if t['id'] == 'haber-chanukah-resisei-layla-56']
        ordered = idx + [t for t in previous if t not in tail] + extra + tail
        catalog['additionOrder'] = list(dict.fromkeys(t['id'] for t in ordered))
    old = next((t for t in catalog['tracks'] if t['id'] == track['id']), None)
    assert old is None or old == track, 'Existing shiur differs'
    if old is None:
        catalog['tracks'].append(track)
    release.base.write_json(root / 'audio/catalog.json', catalog)
    for ref in manifest['refs']:
        ids = links.setdefault(ref, [])
        if track['id'] not in ids:
            ids.append(track['id'])
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    for kind in ['pdf', 'docx']:
        src = Path('dist/library') / track[kind]
        assert release.base.digest(src) == track[kind + 'Sha256']
        dest = root / track[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    shutil.copyfile('dist/library/audio-library.js', root / 'audio-library.js')
    p = root / 'sefer-shiurim.js'
    text, n = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", p.read_text())
    assert n == 1
    p.write_text(text)
    for name in ['index.html', 'sw.js']:
        p = root / name; text = p.read_text()
        for asset in ['audio-library.js', 'sefer-shiurim.js']:
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js' and MARK + '-' not in text:
            text = text.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
        p.write_text(text)
    print('Added the shiur at Sod Yesharim Vayeishev paragraph 7; recent list initialized.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('weinrib-chanukah-original.json').read_text())
    after = json.loads((root / 'audio/catalog.json').read_text())
    assert [t for t in after['tracks'] if t['id'] != track['id']] == [t for t in before['catalog']['tracks'] if t['id'] != track['id']]
    assert after.get('collections') == before['catalog'].get('collections')
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        assert links[ref][:len(ids)] == ids
    assert all(track['id'] in links[ref] for ref in manifest['refs'])
    assert after['additionOrder'][-1] == track['id']
    assert len(after['additionOrder']) == len(set(after['additionOrder']))
    for kind in ['pdf', 'docx']:
        assert release.base.digest(root / track[kind]) == track[kind + 'Sha256']
    print('Earlier shiurim, collections and passage links preserved; original documents verified.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
    request = urllib.request.Request(track['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=30) as response:
        assert response.status == 206
        assert response.headers['Content-Range'] == f"bytes 0-1023/{track['audioBytes']}"
    print('Live shiur, original documents, passage link and recent list verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
