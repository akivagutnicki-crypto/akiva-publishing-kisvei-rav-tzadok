#!/usr/bin/env python3
"""Add Rabbi Akiva Gutnicki's Vayigash recording and supplied documents to the current Reader."""
import hashlib
import importlib.util
import json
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
release.ROOT = Path('.gutnicki-vayigash-site')
release.META = Path('gutnicki-vayigash-publication.json')
release.STATE = Path('gutnicki-vayigash-baseline.json')
release.REPORT = Path('gutnicki-vayigash-verification.json')
MANIFEST = Path('incoming/gutnicki-vayigash-20261217/manifest.json')
manifest = json.loads(MANIFEST.read_text())
ENTRY = manifest['entries'][0]
TRACK, MARK = ENTRY['track'], manifest['mark']
DOC_KINDS = ('pdf', 'docx', 'sourcePdf')
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json'] + [TRACK[k] for k in DOC_KINDS]
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/catalog.json', 'library/audio/sefer-shiurim.json']


def upload():
    source = Path(TRACK['id'] + '.m4a')
    with source.open('wb') as output:
        for part in ENTRY['chunks']:
            chunk = Path(part['path'])
            assert chunk.stat().st_size == part['bytes']
            assert release.base.digest(chunk) == part['sha256'], 'Recording part differs'
            with chunk.open('rb') as stream:
                shutil.copyfileobj(stream, output)
    assert source.stat().st_size == TRACK['audioBytes']
    assert release.base.digest(source) == TRACK['audioSha256'], 'Original recording differs'
    key = source.name
    assert re.fullmatch(r'[a-z0-9-]+\.m4a', key)
    assert TRACK['audio'] == 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/' + key
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    common = ['aws', 's3api', '--endpoint-url', endpoint]
    head = subprocess.run(common + ['head-object', '--bucket', 'akiva-audio', '--key', key], capture_output=True, text=True)
    if head.returncode == 0:
        existing = json.loads(head.stdout)
        assert existing['ContentLength'] == TRACK['audioBytes'], 'Existing audio size differs'
        assert existing.get('Metadata', {}).get('sha256') == TRACK['audioSha256'], 'Existing audio hash differs'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, 'Cannot inspect audio storage: ' + head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + key,
                        '--endpoint-url', endpoint, '--content-type', 'audio/mp4',
                        '--metadata', 'sha256=' + TRACK['audioSha256'], '--only-show-errors'], check=True)
    request = urllib.request.Request(TRACK['audio'] + '?verify=' + str(time.time_ns()), headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=120) as response:
        digest = hashlib.sha256(); size = 0
        while block := response.read(1024 * 1024):
            digest.update(block); size += len(block)
    assert size == TRACK['audioBytes'] and digest.hexdigest() == TRACK['audioSha256']
    print('Original M4A recording verified byte for byte.')


def replace_once(text, old, new):
    if new in text:
        return text
    assert text.count(old) == 1, 'Unexpected player code: ' + old[:90]
    return text.replace(old, new, 1)


def patch_ui(root):
    p = root / 'audio-library.js'; text = p.read_text()
    text = replace_once(text,
        'return {...tr, parsha, chumash: parsha ? chumashOf(parsha) : null, moed, sefer};',
        'const sefarim = Array.isArray(tr.sefarim) && tr.sefarim.length ? tr.sefarim : [sefer].filter(Boolean);\n    return {...tr, parsha, chumash: parsha ? chumashOf(parsha) : null, moed, sefer, sefarim};')
    text = replace_once(text,
        'date: t.date, audio: t.audio, pdf: t.pdf, docx: t.docx}));',
        'date: t.date, audio: t.audio, pdf: t.pdf, docx: t.docx, sourcePdf: t.sourcePdf, sefarim: t.sefarim}));')
    text = text.replace('t.sefer === s[0]', '(t.sefarim || [t.sefer]).includes(s[0])')
    text = text.replace('t.sefer === s', '(t.sefarim || [t.sefer]).includes(s)')
    text = replace_once(text,
        '<button type="button" class="btn" id="alShare">Share</button>',
        '${t.sourcePdf ? `<a class="btn" href="${esc(t.sourcePdf)}" download>↓ Interlinear source PDF</a>` : \'\'}<button type="button" class="btn" id="alShare">Share</button>')
    text, n = re.subn(r"audio/catalog\.json\?v=[^'\" ]+", 'audio/catalog.json?v=' + MARK, text)
    assert n == 1
    p.write_text(text)
    p = root / 'sefer-shiurim.js'; text = p.read_text()
    text = replace_once(text,
        '<details class="sefer-shiur-pdf"><summary>📄 Preview the shiur transcript</summary>',
        '${t.sourcePdf ? `<p><a class="btn" href="${esc(t.sourcePdf)}" target="_blank" rel="noopener noreferrer">Interlinear source PDF ↗</a></p>` : \'\'}\n      <details class="sefer-shiur-pdf"><summary>📄 Preview the shiur transcript</summary>')
    text, n = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", text)
    assert n == 1
    p.write_text(text)
    for name in ('index.html', 'sw.js'):
        p = root / name; text = p.read_text()
        for asset in ('audio-library.js', 'sefer-shiurim.js'):
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js' and MARK + '-' not in text:
            text = replace_once(text, 'const SHELL = `', 'const SHELL = `' + MARK + '-')
        p.write_text(text)


def apply():
    root = release.ROOT / 'library'
    catalog = json.loads((root / 'audio/catalog.json').read_text())
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    release.base.write_json('gutnicki-vayigash-original.json', {'catalog': catalog, 'links': links})
    assert catalog.get('additionOrder'), 'Recent list order missing'
    assert not any(t.get('audioSha256') == TRACK['audioSha256'] and t['id'] != TRACK['id'] for t in catalog['tracks']), 'Duplicate recording'
    old = next((t for t in catalog['tracks'] if t['id'] == TRACK['id']), None)
    assert old is None or old == TRACK, 'Existing shiur differs'
    if old is None:
        catalog['tracks'].append(TRACK)
    if TRACK['id'] not in catalog['additionOrder']:
        catalog['additionOrder'].append(TRACK['id'])
    for ref in ENTRY['refs']:
        ids = links.setdefault(ref, [])
        if TRACK['id'] not in ids:
            ids.append(TRACK['id'])
    for kind in DOC_KINDS:
        src = Path('dist/library') / TRACK[kind]
        assert release.base.digest(src) == TRACK[kind + 'Sha256'], 'Document differs'
        dest = root / TRACK[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    release.base.write_json(root / 'audio/sefer-shiurim.json', links)
    patch_ui(root)
    print('Added the shiur and all supplied documents to the recent list, both sefarim and three passages.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path('gutnicki-vayigash-original.json').read_text())
    after = json.loads((root / 'audio/catalog.json').read_text())
    keep = lambda c: [t for t in c['tracks'] if t['id'] != TRACK['id']]
    assert keep(after) == keep(before['catalog'])
    assert after.get('collections') == before['catalog'].get('collections')
    assert after['additionOrder'][-1] == TRACK['id']
    assert [i for i in after['additionOrder'] if i != TRACK['id']] == [i for i in before['catalog']['additionOrder'] if i != TRACK['id']]
    assert len(after['additionOrder']) == len(set(after['additionOrder']))
    links = json.loads((root / 'audio/sefer-shiurim.json').read_text())
    for ref, ids in before['links'].items():
        assert links[ref][:len(ids)] == ids
    assert {ref for ref, ids in links.items() if TRACK['id'] in ids} == set(ENTRY['refs'])
    for kind in DOC_KINDS:
        assert release.base.digest(root / TRACK[kind]) == TRACK[kind + 'Sha256']
    print('Earlier shiurim, passage links and recent order preserved; all document hashes match the attachments.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                break
            except (AssertionError, OSError):
                if attempt == 9:
                    raise
                time.sleep(8)
    request = urllib.request.Request(TRACK['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=30) as response:
        assert response.status == 206
        assert response.headers['Content-Range'] == f"bytes 0-1023/{TRACK['audioBytes']}"
        assert response.headers['Content-Type'].split(';')[0] == 'audio/mp4'
    print('Live documents, passage links, recent list and original audio seeking verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    elif mode == 'patch-ui': patch_ui(Path(sys.argv[2]))
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
