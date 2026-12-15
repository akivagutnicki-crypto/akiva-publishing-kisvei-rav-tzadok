#!/usr/bin/env python3
"""Publish the reader's accuracy work onto the current complete Pages artifact:
   - the side-panel preview and panel-title fix (dist/library/panel-preview.js, injected into the reader's own script);
   - the verified-connection data (dist/library/accuracy/), read by that same add-on.
Modes: metadata | restore <tar> | apply | verify | guard | published   (same pattern as shiurim-audio-release.py)."""
import importlib.util, json, os, re, sys, tarfile, time
from pathlib import Path, PurePosixPath

spec = importlib.util.spec_from_file_location('preserved', Path(__file__).with_name('sefer-studio-release.py'))
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
ROOT = Path('.reader-accuracy-site')
META, STATE, REPORT = Path('reader-accuracy-publication.json'), Path('reader-accuracy-baseline.json'), Path('reader-accuracy-verification.json')
MARK = 'reader-accuracy-20261215-footnote-dialog'
GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/data/catalog.json']
START, END = '/* panel-preview:start */', '/* panel-preview:end */'
ANCHOR = "/* The Android wrapper intentionally blocks third-party cookies."

DIRS = ['accuracy', 'meaning']     # meaning/: the meaning-search index read by the Worker's /search and the connector
def assets():
    out = []
    for name in DIRS:
        d = Path('dist/library') / name
        if d.exists(): out += [name + '/' + str(p.relative_to(d)) for p in sorted(d.rglob('*')) if p.is_file()]
    return out

def allowed():
    return {'library/index.html', 'library/sw.js'} | {'library/' + x for x in assets()}

def patch_reader(root):
    html = root / 'library/index.html'; text = html.read_text()
    snippet = START + '\n' + Path('dist/library/panel-preview.js').read_text().strip() + '\n' + END + '\n'
    if START in text:
        a = text.index(START); b = text.index(END, a) + len(END) + 1
        text = text[:a] + snippet + text[b:]
    else:
        i = text.index(ANCHOR)                       # the reader's own script: (() => { 'use strict'; ... })();
        j = text.index('\n})();\n</script>', i)
        text = text[:j + 1] + snippet + text[j + 1:]
    assert text.count(START) == 1 and text.count(END) == 1
    html.write_text(text)
    sw = root / 'library/sw.js'; s = sw.read_text()
    if MARK + '-' not in s:
        assert s.count('const SHELL = `') == 1
        s = s.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
    sw.write_text(s)

def restore(archive):
    assert not ROOT.exists()
    with tarfile.open(archive, 'r:') as bundle:
        for m in bundle.getmembers():
            p = PurePosixPath(m.name)
            assert not p.is_absolute() and '..' not in p.parts and (m.isdir() or m.isfile())
        ROOT.mkdir(); bundle.extractall(ROOT, filter='data')
    state = json.loads(META.read_text()); state['files'] = base.inventory(ROOT)
    assert all(x in state['files'] for x in GUARDS), 'Incomplete publication'
    if any(base.live_digest(n) != state['files'][n] for n in GUARDS):
        # The Audio release of 1 Dec deployed on its first attempt, then a re-run replaced that
        # attempt's record and artifact. Rebuild exactly that state (last artifact + the Audio
        # release) and accept it only if it is byte-identical to what is live.
        aspec = importlib.util.spec_from_file_location('audio', Path(__file__).with_name('shiurim-audio-release.py'))
        audio = importlib.util.module_from_spec(aspec); aspec.loader.exec_module(audio)
        audio.ROOT = ROOT; audio.apply()
        state['files'] = base.inventory(ROOT); state['rebuiltWith'] = audio.MARK
        print('Rebuilt the live Audio release on the baseline:', audio.MARK)
    base.write_json(STATE, state); guard()

def apply():
    import shutil
    patch_reader(ROOT)
    for name in assets():
        dest = ROOT / 'library' / name; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(Path('dist/library') / name, dest)
    print(f'Reader patched; {len(assets())} accuracy data files added.')

def verify():
    before = json.loads(STATE.read_text())['files']; after = base.inventory(ROOT)
    assert not before.keys() - after.keys(), 'Existing files removed'
    changed = {k for k, v in after.items() if before.get(k) != v}
    assert changed <= allowed(), 'Unrelated files changed: ' + str(sorted(changed - allowed())[:10])
    base.write_json(REPORT, {'changed': len(changed), 'expected': {k: after[k] for k in ['library/index.html', 'library/sw.js']}})
    print(f'All {len(before)} existing files kept; {len(changed)} paths added or updated.')

def guard():
    state = json.loads(STATE.read_text())
    assert base.latest_publication()['artifactId'] == state['publication']['artifactId'], 'A newer publication needs to be preserved'
    for name in GUARDS:
        if base.live_digest(name) != state['files'][name]:
            explain(name)
        assert base.live_digest(name) == state['files'][name], 'Live baseline changed: ' + name

def explain(name):
    """Show where the live file and the restored publication differ, before refusing."""
    import difflib, urllib.request, time
    try:
        req = urllib.request.Request(base.PUBLIC + name + '?diag=' + str(time.time_ns()), headers={'Cache-Control': 'no-cache'})
        with urllib.request.urlopen(req, timeout=20) as r:
            live = r.read().decode('utf-8', 'replace'); print('live headers:', dict(r.headers))
        local = (ROOT / name).read_text(errors='replace') if (ROOT / name).exists() else ''
        print('sizes live/restored:', len(live), len(local))
        for line in list(difflib.unified_diff(local.splitlines(), live.splitlines(), 'restored', 'live', n=0, lineterm=''))[:40]:
            print(line[:300])
    except Exception as e:
        print('diagnosis failed:', e)
    print('Live baseline unchanged.')

def metadata():
    state = {'expectedHead': os.environ['GITHUB_SHA'], 'publication': base.latest_publication()}
    base.write_json(META, state)
    with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
        out.write(f"run={state['publication']['runId']}\nartifact={state['publication']['artifactId']}\n")
    print(json.dumps(state['publication']))

def published():
    exp = json.loads(REPORT.read_text())['expected']
    for attempt in range(20):
        try:
            assert {k: base.live_digest(k) for k in exp} == exp, 'Published bytes have not converged'
            print('Live reader verified.'); return
        except Exception as e:
            print(f'Live check {attempt + 1}: {e}', flush=True)
            if attempt == 19: raise
            time.sleep(30)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'restore': restore(sys.argv[2])
    elif m == 'patch': patch_reader(Path(sys.argv[2]))     # local test: patch a site folder in place
    else: {'metadata': metadata, 'apply': apply, 'verify': verify, 'guard': guard, 'published': published}[m]()
