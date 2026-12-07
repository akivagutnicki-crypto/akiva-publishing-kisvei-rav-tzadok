#!/usr/bin/env python3
"""Publish Rabbi Lieff's two Pri Tzaddik Chanukah 5787 shiurim (Os 2 and Os 3): recordings, transcripts, passage links and recent list."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import urllib.request

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.lieff-chanukah-5787-site')
release.META = Path('lieff-chanukah-5787-publication.json')
release.STATE = Path('lieff-chanukah-5787-baseline.json')
release.REPORT = Path('lieff-chanukah-5787-verification.json')
manifest = json.loads(Path('incoming/lieff-chanukah-5787/manifest.json').read_text())
ENTRIES, MARK = manifest['entries'], manifest['mark']
TRACKS = [e['track'] for e in ENTRIES]
IDS = [t['id'] for t in TRACKS]
OLD = [e['replaces'] for e in ENTRIES if e.get('replaces')]
DOCS = [t[k] for t in TRACKS for k in ('pdf', 'docx')]
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json'] + DOCS
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def upload():
    """The recordings were converted from the Drive originals into R2; check each public copy byte for byte."""
    for t in TRACKS:
        request = urllib.request.Request(t['audio'], headers={'User-Agent': 'akiva-audio-check'})
        with urllib.request.urlopen(request, timeout=180) as response:
            digest = hashlib.sha256(); size = 0
            while block := response.read(1024 * 1024):
                digest.update(block); size += len(block)
        assert size == t['audioBytes'] and digest.hexdigest() == t['audioSha256'], 'Recording differs: ' + t['id']
        print('Recording verified:', t['id'], size)


def apply():
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('lieff-chanukah-5787-original.json', {'catalog': catalog, 'links': links})
    assert catalog.get('additionOrder'), 'Recent list order missing from the live catalog'
    # No earlier names to replace for these two shiurim (OLD is empty); kept for parity with the Mikeitz release.
    catalog['tracks'] = [t for t in catalog['tracks'] if t['id'] not in OLD]
    catalog['additionOrder'] = [i for i in catalog['additionOrder'] if i not in OLD]
    for ref in list(links):
        links[ref] = [i for i in links[ref] if i not in OLD]
    for e in ENTRIES:
        t = e['track']
        old = next((x for x in catalog['tracks'] if x['id'] == t['id']), None)
        assert old is None or old == t, 'Existing shiur differs: ' + t['id']
        if old is None:
            catalog['tracks'].append(t)
        if t['id'] in catalog['additionOrder']:
            catalog['additionOrder'].remove(t['id'])
        catalog['additionOrder'].append(t['id'])
        for ref in e['refs']:
            ids = links.setdefault(ref, [])
            if t['id'] not in ids:
                ids.append(t['id'])
        for kind in ['pdf', 'docx']:
            src = Path('dist/library') / t[kind]
            assert release.base.digest(src) == t[kind + 'Sha256'], 'Document differs: ' + t[kind]
            dest = root / t[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
    # Written directly: the shared writer re-merges the live recent-list order, which would bring back the replaced ids.
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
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
    print('Added two Lieff Chanukah 5787 shiurim to the catalog, recent list and Pri Tzaddik passages.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('lieff-chanukah-5787-original.json').read_text())
    after = json.loads((root / 'audio/catalog.json').read_text())
    keep = lambda c: [t for t in c['tracks'] if t['id'] not in IDS + OLD]
    assert keep(after) == keep(before['catalog'])
    assert after.get('collections') == before['catalog'].get('collections')
    assert after["additionOrder"][-len(IDS):] == IDS
    assert len(after['additionOrder']) == len(set(after['additionOrder']))
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        ids = [i for i in ids if i not in OLD]
        assert links[ref][:len(ids)] == ids
    assert not any(i in OLD for ids in links.values() for i in ids)
    assert not any(t['id'] in OLD for t in after['tracks']) and not set(OLD) & set(after['additionOrder'])
    for e in ENTRIES:
        t = e['track']
        assert all(t['id'] in links[ref] for ref in e['refs'])
        assert t['audio'].endswith('/' + t['id'] + '.mp3') and t['pdf'].endswith(t['id'] + '.pdf') and t['docx'].endswith(t['id'] + '.docx')
        for kind in ['pdf', 'docx']:
            assert release.base.digest(root / t[kind]) == t[kind + 'Sha256']
    print('Earlier shiurim and links preserved; each recording paired with its own transcript.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
    for t in TRACKS:
        request = urllib.request.Request(t['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
        with urllib.request.urlopen(request, timeout=30) as response:
            assert response.status == 206
            assert response.headers['Content-Range'] == f"bytes 0-1023/{t['audioBytes']}"
    print('Live shiurim, transcripts, passage links and recent list verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
