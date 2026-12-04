#!/usr/bin/env python3
"""Publish the supplied Haber recording and transcript in Chanukah and Resisei Layla 56.

Restore the latest complete Pages artifact and change only this publication's eight paths.
"""
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.request

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.haber-chanukah-site')
release.META = Path('haber-chanukah-publication.json')
release.STATE = Path('haber-chanukah-baseline.json')
release.REPORT = Path('haber-chanukah-verification.json')
MANIFEST = Path('incoming/haber-chanukah-resisei56/manifest.json')
manifest = json.loads(MANIFEST.read_text())
track = manifest['track']
MARK = manifest['mark']
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json', track['pdf'], track['docx']]
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def upload():
    source = Path(manifest['recording'])
    if manifest.get('chunks'):
        with source.open('wb') as output:
            for part in manifest['chunks']:
                chunk = Path(part['path'])
                assert chunk.stat().st_size == part['bytes']
                assert release.base.digest(chunk) == part['sha256'], 'Recording part checksum differs'
                with chunk.open('rb') as stream:
                    shutil.copyfileobj(stream, output)
    assert source.stat().st_size == track['audioBytes']
    assert release.base.digest(source) == track['audioSha256'], 'Original recording checksum differs'
    key = source.name
    assert re.fullmatch(r'[a-z0-9-]+\.mp3', key)
    assert track['audio'].endswith('/audio-files/' + key)
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    common = ['aws', 's3api', '--endpoint-url', endpoint]
    head = subprocess.run(common + ['head-object', '--bucket', 'akiva-audio', '--key', key], capture_output=True, text=True)
    if head.returncode == 0:
        existing = json.loads(head.stdout)
        assert existing['ContentLength'] == track['audioBytes'], 'Existing audio size differs; refusing overwrite'
        assert existing.get('Metadata', {}).get('sha256') == track['audioSha256'], 'Existing audio hash differs; refusing overwrite'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, 'Cannot inspect audio storage: ' + head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + key,
                        '--endpoint-url', endpoint, '--content-type', 'audio/mpeg',
                        '--metadata', 'sha256=' + track['audioSha256'], '--only-show-errors'], check=True)
    req = urllib.request.Request(track['audio'] + '?verify=' + str(time.time_ns()), headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(req, timeout=120) as response:
        import hashlib
        digest = hashlib.sha256()
        size = 0
        while block := response.read(1024 * 1024):
            size += len(block)
            digest.update(block)
    assert size == track['audioBytes'] and digest.hexdigest() == track['audioSha256']
    print('Original recording uploaded and verified in full, byte for byte.')


def apply():
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('haber-chanukah-original.json', {'catalog': catalog, 'links': links})
    existing = [t for t in catalog['tracks'] if t['id'] == track['id']]
    assert len(existing) <= 1
    if existing:
        assert existing[0] == track, 'An earlier entry differs; refusing to replace it'
    else:
        catalog['tracks'].append(track)
    for ref in manifest['refs']:
        ids = links.setdefault(ref, [])
        if track['id'] not in ids:
            ids.append(track['id'])
    release.base.write_json(root / 'audio/catalog.json', catalog)
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    for kind in ['pdf', 'docx']:
        src = Path('dist/library') / track[kind]
        assert release.base.digest(src) == track[kind + 'Sha256'], 'Transcript differs: ' + kind
        dest = root / track[kind]
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    # Change only cache versions inside the currently published scripts, retaining live code.
    p = root / 'audio-library.js'
    text, count = re.subn(r"audio/catalog\.json\?v=[^'\"]+", 'audio/catalog.json?v=' + MARK, p.read_text())
    assert count == 1
    p.write_text(text)
    p = root / 'sefer-shiurim.js'
    text, count = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", p.read_text())
    assert count == 1
    p.write_text(text)
    for name in ['index.html', 'sw.js']:
        p = root / name
        text = p.read_text()
        for asset in ['audio-library.js', 'sefer-shiurim.js']:
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js':
            text, count = re.subn(r'const SHELL = `[^`]+`', 'const SHELL = `' + MARK + '`', text)
            assert count == 1
        p.write_text(text)
    print('Added Haber shiur to Audio and Resisei Layla 56, preserving existing entries.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('haber-chanukah-original.json').read_text())
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    assert [t for t in catalog['tracks'] if t['id'] != track['id']] == [t for t in before['catalog']['tracks'] if t['id'] != track['id']]
    assert sum(t['id'] == track['id'] for t in catalog['tracks']) == 1
    assert {k: v for k, v in catalog.items() if k != 'tracks'} == {k: v for k, v in before['catalog'].items() if k != 'tracks'}
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        assert set(ids) <= set(links[ref]), 'An existing passage link was lost'
        if ref not in manifest['refs']:
            assert links[ref] == ids
    for ref in manifest['refs']:
        assert links[ref].count(track['id']) == 1
    print('All earlier audio entries and passage links retained; both destinations verified.')


def published():
    expected = json.loads(release.REPORT.read_text())['expected']
    for attempt in range(12):
        try:
            actual = {k: release.base.live_digest(k) for k in expected}
            assert actual == expected, 'Published bytes have not converged'
            req = urllib.request.Request(track['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
            with urllib.request.urlopen(req, timeout=45) as response:
                assert response.status == 206
                assert response.headers['Content-Range'] == f"bytes 0-1023/{track['audioBytes']}"
            release.base.write_json('haber-chanukah-live.json', {'verified': True, 'files': actual, 'audioRange': 206})
            print('Live catalog, passage link, matching transcripts and audio seeking verified.')
            return
        except Exception as error:
            print(f'Live check {attempt + 1}: {error}', flush=True)
            if attempt == 11:
                raise
            time.sleep(15)


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore':
        release.restore(sys.argv[2])
    else:
        {'metadata': release.metadata, 'guard': release.guard, 'upload': upload,
         'apply': apply, 'verify': verify, 'published': published}[mode]()
