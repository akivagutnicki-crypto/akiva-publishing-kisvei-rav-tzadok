#!/usr/bin/env python3
"""Publish Rabbi Binyomin Weinrib on Pri Tzaddik Vayigash Ois 3 and the Mei HaShiloach yahrzeit shiur on Vayigash with their transcripts on the current Reader."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.request

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.weinrib-vayigash-20261218-site')
release.META = Path('weinrib-vayigash-20261218-publication.json')
release.STATE = Path('weinrib-vayigash-20261218-baseline.json')
release.REPORT = Path('weinrib-vayigash-20261218-verification.json')
manifest = json.loads(Path('incoming/weinrib-vayigash-20261218/manifest.json').read_text())
ENTRIES, MARK = manifest['entries'], manifest['mark']
TRACKS = [e['track'] for e in ENTRIES]
IDS = [t['id'] for t in TRACKS]
DOCS = [t[k] for t in TRACKS for k in ('pdf', 'docx') if t.get(k)]
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json'] + DOCS
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def publish_audio(entry):
    track = entry['track']
    assert re.fullmatch(r'weinrib-[a-z0-9-]+', track['id'])
    source = Path(track['id'] + '.mp3')
    if entry.get('chunks'):
        with source.open('wb') as output:
            for part in entry['chunks']:
                chunk = Path(part['path'])
                assert chunk.stat().st_size == part['bytes']
                assert release.base.digest(chunk) == part['sha256'], 'Recording part checksum differs'
                with chunk.open('rb') as stream:
                    shutil.copyfileobj(stream, output)
    assert source.stat().st_size == track['audioBytes']
    assert release.base.digest(source) == track['audioSha256'], 'Original recording checksum differs'
    key = source.name
    assert re.fullmatch(r'[a-z0-9-]+\.mp3', key)
    assert track['audio'] == 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/' + key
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
        digest = hashlib.sha256()
        size = 0
        while block := response.read(1024 * 1024):
            size += len(block)
            digest.update(block)
    assert size == track['audioBytes'] and digest.hexdigest() == track['audioSha256']
    print('Verified audio', key, size, digest.hexdigest(), flush=True)


def upload():
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(publish_audio, ENTRIES))


def apply():
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('weinrib-vayigash-20261218-original.json', {'catalog': catalog, 'links': links})
    assert catalog.get('additionOrder'), 'Recent list order missing from the live catalog'
    for e in ENTRIES:
        t = e['track']
        assert not any(row.get('audioSha256') == t['audioSha256'] and row['id'] != t['id'] for row in catalog['tracks']), 'Duplicate audio: ' + t['id']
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
        for kind in [k for k in ('pdf', 'docx') if t.get(k)]:
            src = Path('dist/library') / t[kind]
            assert release.base.digest(src) == t[kind + 'Sha256'], 'Document differs: ' + t[kind]
            dest = root / t[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    # Keep the published player code, refreshing the audio catalogue and passage cache keys.
    p = root / 'audio-library.js'
    text, n = re.subn(r"audio/catalog\.json\?v=[^'\" ]+", "audio/catalog.json?v=" + MARK, p.read_text())
    assert n == 1, 'Unexpected audio catalogue loader'
    p.write_text(text)
    p = root / 'sefer-shiurim.js'
    text, n = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", p.read_text())
    assert n == 1
    # A shiur that has only a PDF transcript shows no Word button beside the passage.
    word = '<a class="btn" href="${esc(t.docx)}" download>↓ Word</a>'
    if word in text:
        assert text.count(word) == 1
        text = text.replace(word, "${t.docx ? `" + word + "` : ''}")
    assert "${t.docx ? `" in text, 'Word button is not conditional'
    p.write_text(text)
    for name in ['index.html', 'sw.js']:
        p = root / name; text = p.read_text()
        for asset in ['audio-library.js', 'sefer-shiurim.js']:
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js' and MARK + '-' not in text:
            text = text.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
        p.write_text(text)
    print('Added two shiurim to the catalog and recent list, with links at Pri Tzaddik Vayigash 3 and Mei HaShiloach Vayigash.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('weinrib-vayigash-20261218-original.json').read_text())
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
        assert t['audio'].endswith('/' + t['id'] + '.mp3') and t['pdf'].endswith(t['id'] + '.pdf') and (not t.get('docx') or t['docx'].endswith(t['id'] + '.docx'))
        for kind in [k for k in ('pdf', 'docx') if t.get(k)]:
            assert release.base.digest(root / t[kind]) == t[kind + 'Sha256']
        assert {ref for ref, ids in links.items() if t['id'] in ids} == set(e['refs'])
        print(t['id'], t['duration'], e['refs'], t['pdfPages'], 'pages')
    assert len(IDS) == len(set(IDS)) == 2
    assert len({t['audioSha256'] for t in TRACKS}) == 2
    print('Preserved all earlier shiurim, passage links and recent order.')


def published():
    report = json.loads(release.REPORT.read_text())
    def verify_live(item):
        name, digest = item
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                return
            except (AssertionError, OSError):
                if attempt == 9:
                    raise
                time.sleep(8)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(verify_live, report['expected'].items()))
    for t in TRACKS:
        request = urllib.request.Request(t['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
        with urllib.request.urlopen(request, timeout=30) as response:
            assert response.status == 206
            assert response.headers['Content-Range'] == f"bytes 0-1023/{t['audioBytes']}"
    print('Live files, transcripts, passage links, recent list and audio byte ranges verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
