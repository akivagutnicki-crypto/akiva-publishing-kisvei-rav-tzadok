#!/usr/bin/env python3
"""Publish Rabbi Gutnicki's shiur on Resisei Layla 30 and Pri Tzaddik, Kedushas Shabbos 7: recording, transcript,
passage links, recent list, and a listen section on the Mikeitz blog post."""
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
release.ROOT = Path('.gutnicki-rl30-site')
release.META = Path('gutnicki-rl30-publication.json')
release.STATE = Path('gutnicki-rl30-baseline.json')
release.REPORT = Path('gutnicki-rl30-verification.json')
manifest = json.loads(Path('incoming/gutnicki-rl30-ks7-20261211/manifest.json').read_text())
ENTRIES, MARK, BLOG = manifest['entries'], manifest['mark'], manifest['blog']
TRACKS = [e['track'] for e in ENTRIES]
IDS = [t['id'] for t in TRACKS]
DOCS = [t[k] for t in TRACKS for k in ('pdf', 'docx')]
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json', BLOG['path']] + DOCS
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json', 'library/' + BLOG['path']]


def upload():
    """The recording was converted from the Drive original into R2; check the public copy byte for byte."""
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
    release.base.write_json('gutnicki-rl30-original.json', {'catalog': catalog, 'links': links})
    assert catalog.get('additionOrder'), 'Recent list order missing from the live catalog'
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
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    # The blog post: the live page must be the published essay unchanged; the new page adds only the listen section.
    page = root / BLOG['path']
    assert release.base.digest(page) == BLOG['before'], 'Live blog post differs from the published essay'
    src = Path('dist/library') / BLOG['path']
    assert release.base.digest(src) == BLOG['after'], 'Prepared blog post differs'
    shutil.copyfile(src, page)
    # Cache refresh only: the reader code itself is unchanged.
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
    print('Added the shiur to the catalog, recent list, both passages and the Mikeitz blog post.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('gutnicki-rl30-original.json').read_text())
    after = json.loads((root / 'audio/catalog.json').read_text())
    keep = lambda c: [t for t in c['tracks'] if t['id'] not in IDS]
    assert keep(after) == keep(before['catalog'])
    assert after.get('collections') == before['catalog'].get('collections')
    assert after['additionOrder'][-len(IDS):] == IDS
    assert [i for i in after['additionOrder'] if i not in IDS] == [i for i in before['catalog']['additionOrder'] if i not in IDS]
    assert len(after['additionOrder']) == len(set(after['additionOrder']))
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        assert links[ref][:len(ids)] == ids
    assert set(links) - set(before['links']) <= {r for e in ENTRIES for r in e['refs']}
    for e in ENTRIES:
        t = e['track']
        assert all(t['id'] in links[ref] for ref in e['refs'])
        assert t['audio'].endswith('/' + t['id'] + '.mp3') and t['pdf'].endswith(t['id'] + '.pdf') and t['docx'].endswith(t['id'] + '.docx')
        for kind in ['pdf', 'docx']:
            assert release.base.digest(root / t[kind]) == t[kind + 'Sha256']
    html = (root / BLOG['path']).read_text()
    assert html.count('<section class="listen"') == 1 and html.count('</style>') == 1
    for t in TRACKS:
        assert t['audio'] in html and '../../' + t['pdf'] in html and '../../' + t['docx'] in html
    for e in ENTRIES:
        for ref in e['refs']:
            assert '../../#/read/' + ref.replace(' ', '_') in html
    print('Earlier shiurim, links and the essay preserved; the recording is paired with its own transcript.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
    for t in TRACKS:
        request = urllib.request.Request(t['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
        with urllib.request.urlopen(request, timeout=30) as response:
            assert response.status == 206
            assert response.headers['Content-Range'] == f"bytes 0-1023/{t['audioBytes']}"
    print('Live shiur, transcript, passage links, recent list and blog post verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
