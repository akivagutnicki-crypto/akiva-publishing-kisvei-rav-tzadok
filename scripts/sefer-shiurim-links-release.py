#!/usr/bin/env python3
"""Publish the passage-to-shiur links (Shiurim on this passage) onto the current complete Pages artifact.

Only these paths may change: library/sefer-shiurim.js, library/audio/sefer-shiurim.json,
library/audio/shiur-titles.json, library/audio/sefer-extra-tracks.json with the Word and PDF transcripts
of the shiurim it lists, and the sefer-shiurim.js version tag in library/index.html. Everything else is kept byte for byte.
"""
import importlib.util, json, os, re, shutil, sys, tarfile, time
from pathlib import Path, PurePosixPath

spec = importlib.util.spec_from_file_location('preserved', Path(__file__).with_name('sefer-studio-release.py'))
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
ROOT = Path('.sefer-shiurim-links-site')
META, STATE, REPORT = Path('sefer-shiurim-links-publication.json'), Path('sefer-shiurim-links-baseline.json'), Path('sefer-shiurim-links-verification.json')
ASSETS = ['sefer-shiurim.js', 'audio/sefer-shiurim.json', 'audio/shiur-titles.json', 'audio/sefer-extra-tracks.json']
EXTRA = json.loads(Path('dist/library/audio/sefer-extra-tracks.json').read_text()).get('tracks', [])
R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
EXTERNAL = ('https://media.blubrry.com/gedoleitorah/media.blubrry.com/shiurimeshelpub/ins.blubrry.com/shiurimeshelpub/', 'https://pinecast.com/listen/', 'https://torahcdn.net/tdn/')
PAGES = ('https://shiurim.eshelpublications.com/', 'https://nesivos-olam-with-rabbi-aryeh-.pinecast.co/episode/', 'https://torahdownloads.org/shiur-')
for _t in EXTRA:
    if _t.get('external'):   # a recording streamed from its publisher, linked with its source page; no transcript
        assert _t['audio'].startswith(EXTERNAL) and re.fullmatch(r'[a-z0-9-]+', _t['id']) and _t['page'].startswith(PAGES), 'Bad external track: ' + _t['id']
        assert not _t.get('pdf') and not _t.get('docx'), 'External tracks carry no transcript: ' + _t['id']
        continue
    assert _t['audio'].startswith(R2) and re.fullmatch(r'[a-z0-9-]+', _t['id']), 'Bad extra track: ' + _t['id']
    for _k in ('pdf', 'docx'):
        assert re.fullmatch(r'audio/transcripts/shiurim/' + re.escape(_t['id']) + r'\.' + _k, _t[_k]), 'Bad transcript path: ' + _t[_k]
        assert base.digest(Path('dist/library') / _t[_k]) == _t[_k + 'Sha256'], _k + ' differs from its record: ' + _t['id']
        ASSETS.append(_t[_k])
GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/audio/catalog.json']

def version():
    m = re.search(r"const V = '([^']+)'", Path('dist/library/sefer-shiurim.js').read_text()); assert m, 'Version not found'
    return m.group(1)

def allowed():
    return {'library/index.html'} | {'library/' + x for x in ASSETS}

def patch_reader(root):
    html = root / 'library/index.html'; text = html.read_text()
    text, n = re.subn(r'sefer-shiurim\.js\?v=[^"<>]*', 'sefer-shiurim.js?v=' + version(), text)
    assert n == 1, 'sefer-shiurim.js tag not found once in the live reader'
    html.write_text(text)

def guard():
    state = json.loads(STATE.read_text())
    assert base.latest_publication()['artifactId'] == state['publication']['artifactId'], 'A newer publication needs to be preserved'
    for name in GUARDS:
        assert base.live_digest(name) == state['files'][name], 'Live baseline changed: ' + name
    print('Live baseline unchanged.')

def metadata():
    state = {'expectedHead': os.environ['GITHUB_SHA'], 'publication': base.latest_publication()}
    base.write_json(META, state)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        out.write(f"run={state['publication']['runId']}\nartifact={state['publication']['artifactId']}\n")
    print(json.dumps(state['publication']))

def restore(archive):
    assert not ROOT.exists()
    with tarfile.open(archive, 'r:') as bundle:
        for m in bundle.getmembers():
            p = PurePosixPath(m.name)
            assert not p.is_absolute() and '..' not in p.parts and (m.isdir() or m.isfile())
        ROOT.mkdir(); bundle.extractall(ROOT, filter='data')
    state = json.loads(META.read_text()); state['files'] = base.inventory(ROOT)
    assert all(x in state['files'] for x in GUARDS), 'Incomplete publication'
    base.write_json(STATE, state); guard()

def apply():
    patch_reader(ROOT)
    for name in ASSETS:
        dest = ROOT / 'library' / name; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path('dist/library') / name, dest)
    links = json.loads((ROOT / 'library/audio/sefer-shiurim.json').read_text())
    known = {t['id'] for t in json.loads((ROOT / 'library/audio/shiurim-transcripts.json').read_text())}
    known |= {t['id'] for t in json.loads((ROOT / 'library/audio/catalog.json').read_text()).get('tracks', [])}
    known |= {t['id'] for t in EXTRA}
    missing = sorted({i for ids in links.values() for i in ids} - known)
    assert not missing, 'Linked shiurim not published: ' + ', '.join(missing)
    print(f'{sum(map(len, links.values()))} passage links to {len(links)} passages, all to published shiurim.')

def verify():
    before = json.loads(STATE.read_text())['files']; after = base.inventory(ROOT)
    assert not before.keys() - after.keys(), 'Existing files removed'
    changed = {k for k, v in after.items() if before.get(k) != v}
    assert changed <= allowed(), 'Unrelated files changed: ' + str(sorted(changed - allowed())[:10])
    base.write_json(REPORT, {'changed': sorted(changed), 'expected': {k: after[k] for k in sorted(allowed())}})
    print(f'All {len(before)} existing files kept; changed: {sorted(changed)}')

def published():
    exp = json.loads(REPORT.read_text())['expected']
    for attempt in range(16):
        try:
            assert {k: base.live_digest(k) for k in exp} == exp, 'Published bytes have not converged'
            print('Live passage links verified.'); return
        except Exception as e:
            print(f'Live check {attempt + 1}: {e}', flush=True)
            if attempt == 15: raise
            time.sleep(20)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'restore': restore(sys.argv[2])
    else: {'metadata': metadata, 'apply': apply, 'verify': verify, 'guard': guard, 'published': published}[m]()
