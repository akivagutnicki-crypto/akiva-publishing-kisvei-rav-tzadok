"""Publish the two print editions over the actual current Pages artifact.

The release never rebuilds Torah data. Only three existing shell files and the
explicit edition assets may change. All other original files must match exactly.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.error
import urllib.request

REPO = 'akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok'
PUBLIC = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/'
ROOT = Path(os.environ.get('NEW_BOOKS_SITE', '.new-books-site'))
STATE = Path('new-books-baseline.json')
META = Path('new-books-publication.json')
REPORT = Path('new-books-verification.json')
SHELL = {'index.html', 'library/index.html', 'library/sw.js'}
LIVE_GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/data/catalog.json', 'library/data/cited/index.json']


def digest(file):
    result = hashlib.sha256()
    with open(file, 'rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def api(route):
    headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    # A workflow with 'deployments: read' sets DEPLOYMENTS_READ, so this lookup is not subject to the anonymous rate limit.
    if os.environ.get('GITHUB_TOKEN') and (os.environ.get('DEPLOYMENTS_READ') or not route.startswith('/deployments')):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    request = urllib.request.Request('https://api.github.com/repos/' + REPO + route, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def latest_publication():
    # Each successful Pages environment status links directly to its workflow run.
    # Skipped workflows on busy branches are irrelevant to the active publication.
    for deployment in api('/deployments?environment=github-pages&per_page=50'):
        statuses = api('/deployments/' + str(deployment['id']) + '/statuses')
        published = next((status for status in statuses if status['state'] == 'success'), None)
        if not published:
            continue
        prefix = 'https://github.com/' + REPO + '/actions/runs/'
        run_url = published['log_url']
        assert run_url.startswith(prefix), 'Unknown Pages deployment workflow'
        run_id = int(run_url[len(prefix):].split('/')[0])
        artifacts = api('/actions/runs/' + str(run_id) + '/artifacts')['artifacts']
        artifact = next((a for a in artifacts if a['name'] == 'github-pages' and not a['expired']), None)
        assert artifact, 'Current Pages artifact unavailable'
        return {'runId': run_id, 'headSha': deployment['sha'], 'artifactId': artifact['id'],
                'digest': artifact.get('digest'), 'bytes': artifact['size_in_bytes'],
                'deployedAt': published['created_at']}
    raise RuntimeError('No successful Pages environment deployment found')


def branch_guard(expected):
    current = api('/git/ref/heads/main')['object']['sha']
    assert current == expected, 'Main advanced; review the new head before publishing this release'


def inventory(root):
    result = {}
    for file in sorted(root.rglob('*')):
        assert not file.is_symlink(), 'Unexpected link in publication: ' + str(file)
        if file.is_file():
            result[file.relative_to(root).as_posix()] = digest(file)
    return result


def live_digest(name):
    # GitHub Pages sometimes answers 403 (rate limit), 429 or 5xx for a moment: retry those with a growing pause.
    for attempt in range(8):
        url = PUBLIC + name + ('&' if '?' in name else '?') + 'new_books_check=' + str(time.time_ns())
        request = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                assert response.status == 200
                return hashlib.sha256(response.read()).hexdigest()
        except urllib.error.HTTPError as error:
            if error.code not in (403, 429, 500, 502, 503, 504) or attempt == 7:
                raise
        except urllib.error.URLError:
            if attempt == 7:
                raise
        time.sleep(15 * (attempt + 1))


def guard(state):
    branch_guard(state['expectedHead'])
    current = latest_publication()
    assert current['artifactId'] == state['publication']['artifactId'], 'A newer site was published; rebase on that complete publication'
    for name in LIVE_GUARDS:
        assert live_digest(name) == state['files'][name], 'Live baseline changed: ' + name
    print('Current main and live homepage, reader, service worker, and catalog match the preserved baseline.')


def verify_inputs():
    catalog = json.loads(Path('dist/editions/catalog.json').read_text())
    assert len(catalog['books']) == 2
    needed = ['new-books.css', 'catalog.json', 'sample.html', 'sample.css', 'sample.js',
              'sample-provenance.json', 'akiva-seven-book-collection.webp']
    for book in catalog['books']:
        assert book['samplePages'] == 20 and len(book['sourcePages']) == 20
        needed.extend(book[key] for key in ['front', 'back', 'scene', 'pdf'])
        needed.extend(book['pageDirectory'] + '/page-' + str(page).zfill(2) + '.webp' for page in range(1, 21))
    for name in needed:
        file = Path('dist/editions') / name
        assert file.is_file() and not file.is_symlink() and file.stat().st_size > 20, 'Missing release asset: ' + name
    refresh = json.loads(Path('dist/editions/print-refresh.json').read_text())
    assert len(refresh['books']) == 4, 'Expected two Takanas and two Shemos volumes'
    refresh_needed = ['print-refresh.json', 'print-refresh-provenance.json', 'print-refresh.css']
    for book in refresh['books']:
        assert book['samplePages'] == 20 and len(book['sourcePages']) == 20
        refresh_needed.extend(book[key] for key in ['front', 'back', 'pdf'])
        refresh_needed.extend(book['pageDirectory'] + '/page-' + str(page).zfill(2) + '.webp' for page in range(1, 21))
    for name in refresh_needed:
        file = Path('dist/editions') / name
        assert file.is_file() and not file.is_symlink() and file.stat().st_size > 20, 'Missing print asset: ' + name
    inputs = {'editions/' + name: value for name, value in inventory(Path('dist/editions')).items()}
    viewer = Path('dist/library/editions/sample.html')
    assert viewer.is_file(), 'Missing in-app sample viewer'
    inputs['library/editions/sample.html'] = digest(viewer)
    return inputs


mode = sys.argv[1]
if mode == 'metadata':
    head = os.environ.get('GITHUB_SHA') or subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    branch_guard(head)
    state = {'publication': latest_publication(), 'expectedHead': head, 'inputs': verify_inputs()}
    META.write_text(json.dumps(state, indent=2) + '\n')
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as output:
            output.write('artifact=' + str(state['publication']['artifactId']) + '\n')
            output.write('run=' + str(state['publication']['runId']) + '\n')
    print(json.dumps(state['publication'], indent=2))
elif mode == 'capture':
    state = json.loads(META.read_text())
    state['files'] = inventory(ROOT)
    assert all(name in state['files'] for name in LIVE_GUARDS)
    STATE.write_text(json.dumps(state, indent=2) + '\n')
    guard(state)
    print('Captured', len(state['files']), 'original published files.')
elif mode == 'verify':
    state = json.loads(STATE.read_text())
    after = inventory(ROOT)
    before = state['files']
    removed = sorted(set(before) - set(after))
    changed = {name for name in after if before.get(name) != after[name]}
    allowed = SHELL | set(state['inputs'])
    assert not removed, 'Original publication files removed: ' + repr(removed)
    assert changed <= allowed, 'Unexpected publication change: ' + repr(sorted(changed - allowed))
    for name, expected in state['inputs'].items():
        assert after.get(name) == expected, 'Input asset was changed or omitted: ' + name
    for name in SHELL:
        assert '20261023-new-books-v1' in (ROOT / name).read_text(), 'Missing new edition shell hook: ' + name
    report = {'publication': state['publication'], 'expectedHead': state['expectedHead'],
              'changed': sorted(changed), 'removed': [],
              'preservedFiles': len(before) - len(changed & set(before)),
              'unchangedTorahFiles': sum(name.startswith(('library/data/', 'mcp-data/')) and before[name] == after.get(name) for name in before),
              'expectedLive': {name: after[name] for name in sorted(changed)}}
    REPORT.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: value for key, value in report.items() if key != 'expectedLive'}, indent=2))
elif mode == 'guard':
    guard(json.loads(STATE.read_text()))
elif mode == 'published':
    report = json.loads(REPORT.read_text())
    pending = dict(report['expectedLive'])
    for attempt in range(18):
        for name, expected in list(pending.items()):
            try:
                if live_digest(name) == expected:
                    pending.pop(name)
            except Exception:
                pass
        if not pending:
            break
        if attempt < 17:
            time.sleep(10)
    assert not pending, 'Published bytes did not match: ' + repr(sorted(pending))
    state = json.loads(STATE.read_text())
    for name in ['library/data/catalog.json', 'library/data/cited/index.json']:
        assert live_digest(name) == state['files'][name], 'An unchanged live catalog differs: ' + name
    Path('new-books-live-verification.json').write_text(json.dumps({'verifiedFiles': len(report['expectedLive']), 'preservedCatalogs': True, 'publication': report['expectedHead']}, indent=2) + '\n')
    print('Verified exact public bytes for', len(report['expectedLive']), 'changed/new files and the unchanged live catalogs.')
else:
    raise SystemExit('Unknown mode: ' + mode)
