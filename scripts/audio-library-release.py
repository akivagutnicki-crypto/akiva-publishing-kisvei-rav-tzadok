#!/usr/bin/env python3
"""Add the two authorized recordings to the current complete Pages artifact."""
import importlib.util
import json
import os
import re
from pathlib import Path, PurePosixPath
import shutil
import sys
import tarfile
import time
import urllib.request

spec = importlib.util.spec_from_file_location('preserved', Path(__file__).with_name('sefer-studio-release.py'))
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
ROOT = Path('.audio-library-site')
META = Path('audio-library-publication.json')
STATE = Path('audio-library-baseline.json')
REPORT = Path('audio-library-verification.json')
MANIFEST = Path('incoming/zakutinsky-audio-20261129/manifest.json')
ASSETS = ['audio-library.js', 'audio-library.css', 'audio/catalog.json']
GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/data/catalog.json']
MARK = 'audio-library-20261129'

def tracks():
    return json.loads(MANIFEST.read_text())['tracks']

def branch_guard(expected):
    current = base.api('/git/ref/heads/main')['object']['sha']
    if current == expected:
        return
    # The automatic mirror records its deployment on main without changing any site source.
    comparison = base.api(f'/compare/{expected}...{current}')
    assert comparison['merge_base_commit']['sha'] == expected, 'Main history changed'
    files = comparison.get('files', [])
    assert files and all(f['filename'] == 'cloudflare/site-version.txt' for f in files), 'Main source advanced; review before publication'

def patch_reader(root):
    html = root / 'library/index.html'
    text = html.read_text()
    if 'href="#/audio"' not in text:
        old = '<nav class="topnav" aria-label="Primary"><a href="#/">Texts</a>'
        assert text.count(old) == 1, 'Unknown reader navigation'
        text = text.replace(old, old + '<a href="#/audio">Audio</a>', 1)
    if 'audio-library.css' not in text:
        assert text.count('</head>') == 1
        text = text.replace('</head>', f'<link rel="stylesheet" href="audio-library.css?v={MARK}">\n</head>', 1)
    if 'audio-library.js' not in text:
        anchors = list(re.finditer(r'<script src="shiur-player\.js(?:\?[^"<>]*)?"></script>', text))
        assert len(anchors) == 1, 'Unknown reader script anchor'
        end = anchors[0].end()
        text = text[:end] + f'\n<script src="audio-library.js?v={MARK}"></script>' + text[end:]
    route = "if(kind==='audio' && window.AkivaAudioLibrary) return window.AkivaAudioLibrary.render(app,cleanupFns);"
    if route not in text:
        anchor = "if (kind === 'book')"
        assert text.count(anchor) == 1, 'Unknown reader route anchor'
        text = text.replace(anchor, route + '\n  ' + anchor, 1)
    text, count = re.subn(r'(src="responsive-ui\.js)\?[^"<>]*(")', rf'\1?v={MARK}\2', text)
    assert count == 1, 'Unknown responsive navigation script'
    html.write_text(text)
    sw = root / 'library/sw.js'
    text = sw.read_text()
    if MARK not in text:
        assert text.count('const SHELL = `') == 1
        text = text.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
        assert text.count('const SHELL_FILES = [') == 1
        text = text.replace('const SHELL_FILES = [', f"const SHELL_FILES = [\n  './audio-library.js?v={MARK}', './audio-library.css?v={MARK}',", 1)
    text, count = re.subn(r"('\./responsive-ui\.js)\?[^'<>]*(')", rf'\1?v={MARK}\2', text)
    assert count == 1, 'Unknown responsive navigation cache entry'
    sw.write_text(text)
    ui = root / 'library/responsive-ui.js'
    text = ui.read_text()
    old = "const active = support ? link.getAttribute('href') === '#/support' : link.getAttribute('href') === '#/';"
    new = "const active = support ? link.getAttribute('href') === '#/support' : location.hash.startsWith('#/audio') ? link.getAttribute('href') === '#/audio' : link.getAttribute('href') === '#/';"
    if new not in text:
        assert text.count(old) == 1, 'Unknown responsive navigation state'
        text = text.replace(old, new, 1)
    ui.write_text(text)

def assets():
    return ASSETS + [t['pdf'] for t in tracks()]

def allowed():
    return {'library/index.html', 'library/sw.js', 'library/responsive-ui.js'} | {'library/' + x for x in assets()} | {'library/' + t['audio'] for t in tracks()}

def guard():
    state = json.loads(STATE.read_text())
    branch_guard(state['expectedHead'])
    assert base.latest_publication()['artifactId'] == state['publication']['artifactId'], 'A newer publication needs to be preserved'
    for name in GUARDS:
        assert base.live_digest(name) == state['files'][name], 'Live baseline changed: ' + name
    print('Current source revision and complete live baseline are unchanged.')

def metadata():
    branch_guard(os.environ['GITHUB_SHA'])
    state = {'expectedHead': os.environ['GITHUB_SHA'], 'publication': base.latest_publication()}
    base.write_json(META, state)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
        output.write(f"run={state['publication']['runId']}\nartifact={state['publication']['artifactId']}\n")
    print(json.dumps(state['publication']))

def restore(archive):
    assert not ROOT.exists(), 'Staging folder already exists'
    with tarfile.open(archive, 'r:') as bundle:
        for m in bundle.getmembers():
            p = PurePosixPath(m.name)
            assert not p.is_absolute() and '..' not in p.parts and '\\' not in m.name
            assert m.isdir() or m.isfile(), 'Archive links or special files forbidden'
        ROOT.mkdir()
        bundle.extractall(ROOT, filter='data')
    state = json.loads(META.read_text())
    state['files'] = base.inventory(ROOT)
    assert all(x in state['files'] for x in GUARDS), 'Incomplete publication'
    base.write_json(STATE, state)
    guard()

def apply(root=ROOT):
    patch_reader(root)
    for name in assets():
        source, dest = Path('dist/library') / name, root / 'library' / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, dest)
    assert json.loads((root / 'library/audio/catalog.json').read_text())['tracks'] == [{k:v for k,v in t.items() if k != 'chunks'} for t in tracks()], 'Manifest/catalog mismatch'
    for track in tracks():
        dest = root / 'library' / track['audio']
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('wb') as output:
            for part in track['chunks']:
                source = Path(part['path'])
                assert source.stat().st_size == part['bytes'] and base.digest(source) == part['sha256'], 'Chunk mismatch: ' + str(source)
                with source.open('rb') as stream:
                    shutil.copyfileobj(stream, output)
        assert dest.stat().st_size == track['audioBytes'] and base.digest(dest) == track['audioSha256'], 'Recording differs from original'
        assert base.digest(root / 'library' / track['pdf']) == track['pdfSha256'], 'Transcript PDF mismatch'
    print('Two original recordings and their matching PDFs assembled with verified SHA-256 hashes.')

def verify():
    before = json.loads(STATE.read_text())['files']
    after = base.inventory(ROOT)
    assert not before.keys() - after.keys(), 'Existing files removed'
    changed = {k for k,v in after.items() if before.get(k) != v}
    assert changed <= allowed(), 'Unrelated files changed: ' + str(changed - allowed())
    assert allowed() <= after.keys(), 'Missing audio assets'
    base.write_json(REPORT, {'changed': sorted(changed), 'preservedFiles': len(before) - len(changed & before.keys()), 'expected': {k:after[k] for k in sorted(allowed())}})
    print(f'All {len(before)} existing files accounted for; only {len(changed)} authorized paths added or updated.')

def published():
    report = json.loads(REPORT.read_text())
    expected = report['expected'] | {k:v for k,v in json.loads(STATE.read_text())['files'].items() if k in GUARDS and k not in allowed()}
    for attempt in range(12):
        try:
            actual = {k:base.live_digest(k) for k in expected}
            assert actual == expected, 'Published bytes have not converged'
            ranges = []
            for track in tracks():
                req = urllib.request.Request(base.PUBLIC + 'library/' + track['audio'] + '?range_check=' + str(time.time_ns()), headers={'Range':'bytes=0-1023'})
                with urllib.request.urlopen(req, timeout=30) as response:
                    assert response.status == 206, 'Audio byte-range seeking unavailable'
                    assert response.headers['Content-Range'] == f"bytes 0-1023/{track['audioBytes']}"
                    assert response.read() == (ROOT / 'library' / track['audio']).open('rb').read(1024)
                    ranges.append({'id':track['id'], 'status':206})
            base.write_json('audio-library-live-verification.json', {'verified':True, 'files':actual, 'audioRanges':ranges})
            print('Live reader, audio, PDFs, byte-range playback and preserved catalog verified.')
            return
        except Exception as error:
            print(f'Live check {attempt + 1}: {error}', flush=True)
            if attempt == 11:
                raise
            time.sleep(15)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'metadata': metadata()
    elif mode == 'restore': restore(sys.argv[2])
    elif mode == 'apply': apply()
    elif mode == 'verify': verify()
    elif mode == 'guard': guard()
    elif mode == 'published': published()
    elif mode == 'patch-source': patch_reader(Path('dist'))
    else: raise SystemExit('Unknown command: ' + mode)
