"""Publish the weekly Torah releases (Vayeira, Chayei Sarah, Toldos, Chanukah, Vayeitzei, Vayishlach) over the current complete Pages artifact.

Verify every original Torah file and every unrelated site file remains identical.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

REPO = 'akivagutnicki-crypto/akiva-publishing-kisvei-rav-tzadok'
PUBLIC = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/'
ROOT = Path(os.environ.get('WEEKLY_STUDY_SITE', '.vayeira-study-site'))
STATE = Path('vayeira-study-baseline.json')
META = Path('vayeira-study-publication.json')
REPORT = Path('vayeira-study-verification.json')
SHELL = {'library/index.html', 'library/sw.js', 'library/blog/index.html', 'library/shiur-player.js', 'library/open/index.html'}
LIVE_GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/data/catalog.json', 'library/data/cited/index.json']


def digest(file):
    result = hashlib.sha256()
    with open(file, 'rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            result.update(block)
    return result.hexdigest()


def api(route):
    headers = {'Accept': 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28'}
    if os.environ.get('GITHUB_TOKEN'):
        headers['Authorization'] = 'Bearer ' + os.environ['GITHUB_TOKEN']
    request = urllib.request.Request('https://api.github.com/repos/' + REPO + route, headers=headers)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def publishers():
    result = {}
    for workflow in Path('.github/workflows').glob('*.yml'):
        last_name = ''
        for line in workflow.read_text().splitlines():
            if line.lstrip().startswith('- name:'):
                last_name = line.split('- name:', 1)[1].strip()
            if 'uses: actions/deploy-pages@' in line:
                assert last_name, 'Unnamed Pages deployment step'
                result[workflow.as_posix()] = last_name
    return result


def latest_publication():
    known = publishers()
    current_run = str(os.environ.get('GITHUB_RUN_ID', ''))
    candidates = []
    found_page = None
    # Every push starts dozens of skipped workflows, so the last deployment can be
    # several hundred runs back. Page until one is found, then read one more page
    # in case an older, longer run finished its deployment later.
    for page in range(1, 31):
        runs = api('/actions/runs?branch=main&per_page=100&page=' + str(page))['workflow_runs']
        for run in runs:
            if str(run['id']) == current_run or run['path'] not in known:
                continue
            if run['status'] != 'completed' or run['conclusion'] in ('skipped', 'cancelled'):
                continue
            # A post-deployment check can fail after a site was published. Inspect
            # the actual deploy-pages step, rather than treating run success as live.
            jobs = api('/actions/runs/' + str(run['id']) + '/jobs?per_page=100')['jobs']
            deployed = [step for job in jobs for step in job.get('steps', [])
                        if step['name'] == known[run['path']] and step['conclusion'] == 'success']
            if deployed:
                candidates.append((max(step['completed_at'] for step in deployed), run))
        if candidates and found_page is None:
            found_page = page
        if not runs or (found_page is not None and page > found_page):
            break
    assert candidates, 'No verified completed Pages deployment found; refusing a rebuild'
    completed_at, run = max(candidates, key=lambda item: item[0])
    artifacts = api('/actions/runs/' + str(run['id']) + '/artifacts')['artifacts']
    artifact = next((item for item in artifacts if item['name'] == 'github-pages' and not item['expired']), None)
    assert artifact, 'The current publication artifact is unavailable; refusing an older baseline'
    return {'runId': run['id'], 'headSha': run['head_sha'], 'artifactId': artifact['id'],
            'digest': artifact.get('digest'), 'bytes': artifact['size_in_bytes'], 'deployedAt': completed_at}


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
    url = PUBLIC + name + ('&' if '?' in name else '?') + 'vayeira_study_check=' + str(time.time_ns())
    request = urllib.request.Request(url, headers={'Cache-Control': 'no-cache'})
    with urllib.request.urlopen(request, timeout=60) as response:
        assert response.status == 200
        return hashlib.sha256(response.read()).hexdigest()


def guard(state):
    branch_guard(state['expectedHead'])
    current = latest_publication()
    assert current['artifactId'] == state['publication']['artifactId'], 'A newer site was published; rebase on that complete publication'
    for name in LIVE_GUARDS:
        assert live_digest(name) == state['files'][name], 'Live baseline changed: ' + name
    print('Current main and live homepage, reader, service worker, and catalog match the preserved baseline.')


def verify_inputs():
    files = ['library/vayeira-study.js', 'library/studies/vayeira-mesiras-nefesh.json',
             'library/downloads/vayeira-akeidah-mesiras-nefesh.pdf',
             'library/downloads/vayeira-akeidah-mesiras-nefesh-cover.webp',
             'library/blog/pdfs/even-the-world-to-come-vayeira.pdf',
             'library/blog/docs/even-the-world-to-come-vayeira.docx',
             'library/downloads/vayeira-mesiras-nefesh-shiur.pdf',
             'library/downloads/vayeira-mesiras-nefesh-shiur.docx',
             'library/audio/vayeira-mesiras-nefesh-shiur.m4a',
             'library/blog/from-the-east/ben-ish-chai.jpg',
             'library/blog/pdfs/from-the-east-chayei-sarah.pdf',
             'library/blog/docs/from-the-east-chayei-sarah.docx',
             'library/downloads/chayei-sarah-wisdom-outside-the-house-shiur.pdf',
             'library/downloads/chayei-sarah-wisdom-outside-the-house-shiur.docx',
             'library/chayei-sarah-study.js', 'library/studies/chayei-sarah-wisdom-outside-the-house.json',
             'library/blog/the-kings-table/kings-table.jpg', 'library/blog/pdfs/the-kings-table-toldos.pdf',
             'library/blog/docs/the-kings-table-toldos.docx',
             'library/blog/the-sealed-cruse/sealed-cruse.jpg', 'library/blog/pdfs/the-sealed-cruse-chanukah.pdf',
             'library/blog/docs/the-sealed-cruse-chanukah.docx',
             'library/blog/leaving-home-and-learning-to-dream/leaving-home-and-learning-to-dream.jpg',
             'library/blog/pdfs/leaving-home-and-learning-to-dream-vayeitzei.pdf',
             'library/blog/pdfs/leaving-home-and-learning-to-dream-vayeitzei-newsletter.pdf',
             'library/blog/docs/leaving-home-and-learning-to-dream-vayeitzei.docx',
             'library/downloads/vayeitzei-leaving-home-shiur.pdf',
             'library/downloads/kometz-haminchah-ii-70-72-interlinear-shiur.pdf',
             'library/audio/vayeitzei-leaving-home-shiur.m4a',
             'library/blog-data.json', 'library/blog-app.css',
             'library/blog/going-back-for-the-small-jars/going-back-for-the-small-jars.jpg',
             'library/blog/pdfs/going-back-for-the-small-jars-vayishlach.pdf',
             'library/blog/pdfs/going-back-for-the-small-jars-vayishlach-newsletter.pdf',
             'library/blog/docs/going-back-for-the-small-jars-vayishlach.docx',
             'library/downloads/kometz-haminchah-ii-79-small-jars-source.pdf']
    for folder in ['library/blog/even-the-world-to-come', 'library/blog/even-the-world-to-come/shiur',
                   'library/blog/from-the-east', 'library/blog/from-the-east/shiur', 'library/blog/the-kings-table', 'library/blog/the-sealed-cruse',
                   'library/blog/leaving-home-and-learning-to-dream', 'library/blog/going-back-for-the-small-jars',
                   'library/blog/going-back-for-the-small-jars/newsletter']:
        pages = sorted((Path('dist') / folder / 'pages').glob('page-*.webp'))
        assert pages, 'Missing page images: ' + folder
        files += [folder + '/index.html'] + [page.relative_to('dist').as_posix() for page in pages]
    inputs = {}
    for name in files:
        file = Path('dist') / name
        assert file.is_file() and not file.is_symlink() and file.stat().st_size > 100
        inputs[name] = digest(file)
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
    for name, marker in [('library/index.html', 'akiva-vayeira-study'), ('library/sw.js', '20261026-vayeira-mesiras-nefesh-v1'), ('library/blog/index.html', 'vayeira-feature-title'),
                         ('library/index.html', 'href="blog/even-the-world-to-come/"'), ('library/sw.js', '-20261030-vayeira-blog-shiur-v2'),
                         ('library/blog/index.html', 'href="even-the-world-to-come/shiur/"'), ('library/sw.js', '-20261030-vayeira-shiur-audio-v3'), ('library/sw.js', '-20261030-vayeira-audio-all-sections-v4'),
                         ('library/vayeira-study.js', 'audio/vayeira-mesiras-nefesh-shiur.m4a'),
                         ('library/index.html', 'href="blog/from-the-east/"'), ('library/index.html', 'id="chayei-sarah-weekly"'),
                         ('library/sw.js', '-20261101-chayei-sarah-v1'), ('library/blog/index.html', 'chayei-sarah-feature-title'),
                         ('library/index.html', 'chayei-sarah-study.js?v=20261101-chayei-sarah-native-v1'), ('library/index.html', 'window.AkivaChayeiSarahStudy.attachment(d)'),
                         ('library/sw.js', './chayei-sarah-study.js?v=20261101-chayei-sarah-native-v1'),
                         ('library/blog/index.html', 'Chayei_Sarah_Wisdom_Outside_the_House'),
                         ('library/index.html', 'id="toldos-weekly"'), ('library/index.html', 'href="blog/the-kings-table/"'),
                         ('library/sw.js', '-20261109-toldos-kings-table-v1'), ('library/blog/index.html', 'toldos-feature-title'),
                         ('library/index.html', 'id="chanukah-weekly"'), ('library/index.html', 'href="blog/the-sealed-cruse/"'),
                         ('library/sw.js', '-20261113-chanukah-sealed-cruse-v1'), ('library/blog/index.html', 'chanukah-feature-title'),
                         ('library/index.html', 'id="vayeitzei-weekly"'), ('library/index.html', 'href="blog/leaving-home-and-learning-to-dream/"'),
                         ('library/index.html', 'class="noach6-media kometz70-media"'), ('library/shiur-player.js', "'Kometz HaMinchah 2:70':"),
                         ('library/sw.js', '-20261119-vayeitzei-leaving-home-v1'), ('library/sw.js', '-20261119-kometz-interlinear-pdf-v2'),
                         ('library/index.html', 'kometz-haminchah-ii-70-72-interlinear-shiur.pdf'), ('library/blog/index.html', 'vayeitzei-feature-title'),
                         ('library/index.html', 'id="vayishlach-weekly"'), ('library/index.html', 'href="blog/going-back-for-the-small-jars/"'),
                         ('library/index.html', 'class="noach6-media kometz79-media"'), ('library/sw.js', '-20261127-vayishlach-small-jars-v1'),
                         ('library/index.html', 'const shelfCards = list =>'),
                         ('library/blog/index.html', 'vayishlach-feature-title')]:
        assert marker in (ROOT / name).read_text(), 'Missing study hook: ' + name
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
    Path('vayeira-study-live-verification.json').write_text(json.dumps({'verifiedFiles': len(report['expectedLive']), 'preservedCatalogs': True, 'publication': report['expectedHead']}, indent=2) + '\n')
    print('Verified exact public bytes for', len(report['expectedLive']), 'changed/new files and the unchanged live catalogs.')
else:
    raise SystemExit('Unknown mode: ' + mode)

