#!/usr/bin/env python3
"""Publish the new Audio section (all shiur transcripts, recordings served from R2) onto the current complete Pages artifact."""
import importlib.util, json, os, re, shutil, sys, tarfile, time
from pathlib import Path, PurePosixPath

spec = importlib.util.spec_from_file_location('preserved', Path(__file__).with_name('sefer-studio-release.py'))
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
ROOT = Path('.shiurim-audio-site')
META, STATE, REPORT = Path('shiurim-audio-publication.json'), Path('shiurim-audio-baseline.json'), Path('shiurim-audio-verification.json')
MARK = 'audio-library-20261201c'
GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/data/catalog.json']

def assets():
    names = ['audio-library.js', 'audio-library.css', 'audio/shiurim-transcripts.json', 'sefer-shiurim.js', 'audio/sefer-shiurim.json'] + ['vendor/pdfjs/' + p.name for p in sorted(Path('dist/library/vendor/pdfjs').iterdir())]
    return names + ['audio/transcripts/shiurim/' + p.name for p in sorted(Path('dist/library/audio/transcripts/shiurim').iterdir())]

def allowed():
    return {'library/index.html', 'library/sw.js'} | {'library/' + x for x in assets()}

def patch_reader(root):
    html = root / 'library/index.html'; text = html.read_text()
    old = "return window.AkivaAudioLibrary.render(app,cleanupFns);"
    if old in text: text = text.replace(old, "return window.AkivaAudioLibrary.render(app,cleanupFns,rest);", 1)
    assert "window.AkivaAudioLibrary.render(app,cleanupFns,rest)" in text, 'Audio route not found'
    text, n = re.subn(r'(audio-library\.(?:js|css))\?v=[^"<>]*', rf'\1?v={MARK}', text); assert n == 2, 'Audio assets not referenced'
    tag = '<script src="sefer-shiurim.js?v=sefer-shiurim-20261201b"></script>'
    if 'sefer-shiurim.js' not in text:
        anchor = re.search(r'<script src="audio-library\.js\?v=[^"<>]*"></script>', text); assert anchor, 'Audio script anchor not found'
        text = text[:anchor.end()] + '\n' + tag + text[anchor.end():]
    html.write_text(text)
    sw = root / 'library/sw.js'; text = sw.read_text()
    text = re.sub(r"(\./audio-library\.(?:js|css))\?v=[^'<>]*", rf'\1?v={MARK}', text)
    if MARK + '-' not in text:
        assert text.count('const SHELL = `') == 1
        text = text.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
    sw.write_text(text)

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
    for name in assets():
        dest = ROOT / 'library' / name; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path('dist/library') / name, dest)
    idx = json.loads((ROOT / 'library/audio/shiurim-transcripts.json').read_text())
    for t in idx:
        for k in ('pdf', 'docx'):
            assert (ROOT / 'library' / t[k]).exists(), 'Missing transcript ' + t[k]
    print(f'{len(idx)} shiurim with transcripts added.')

def verify():
    before = json.loads(STATE.read_text())['files']; after = base.inventory(ROOT)
    assert not before.keys() - after.keys(), 'Existing files removed'
    changed = {k for k, v in after.items() if before.get(k) != v}
    assert changed <= allowed(), 'Unrelated files changed: ' + str(sorted(changed - allowed())[:10])
    base.write_json(REPORT, {'changed': len(changed), 'expected': {k: after[k] for k in ['library/index.html', 'library/audio-library.js', 'library/audio/shiurim-transcripts.json']}})
    print(f'All {len(before)} existing files kept; {len(changed)} audio-section paths added or updated.')

def published():
    exp = json.loads(REPORT.read_text())['expected']
    for attempt in range(16):
        try:
            assert {k: base.live_digest(k) for k in exp} == exp, 'Published bytes have not converged'
            print('Live Audio section verified.'); return
        except Exception as e:
            print(f'Live check {attempt + 1}: {e}', flush=True)
            if attempt == 15: raise
            time.sleep(20)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'restore': restore(sys.argv[2])
    else: {'metadata': metadata, 'apply': apply, 'verify': verify, 'guard': guard, 'published': published}[m]()
