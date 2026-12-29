#!/usr/bin/env python3
"""Point Rabbi Oelbaum's 30 Rav Tzadok HaKohen shiurim in the live Audio catalog at the higher-quality
TorahAnytime recordings, already copied to R2 as oelbaum-reb-tzadok-hakohen-part-NN-ta.mp3.
Only library/audio/catalog.json changes (audio URL and duration of those 30 entries); everything else is kept."""
import importlib.util, json, os, re, sys, tarfile, time, urllib.request
from pathlib import Path, PurePosixPath

spec = importlib.util.spec_from_file_location('preserved', Path(__file__).with_name('sefer-studio-release.py'))
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
ROOT = Path('.oelbaum-ta-site')
META, STATE, REPORT = Path('oelbaum-ta-publication.json'), Path('oelbaum-ta-baseline.json'), Path('oelbaum-ta-verification.json')
R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
M = json.loads(Path('incoming/oelbaum-ta-r2/manifest.json').read_text())
assert len(M['files']) == 30
GUARDS = ['index.html', 'library/index.html', 'library/sw.js', 'library/audio/catalog.json']
ALLOWED = {'library/audio/catalog.json'}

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

def restore(archive):
    assert not ROOT.exists()
    with tarfile.open(archive, 'r:') as bundle:
        for m in bundle.getmembers():
            p = PurePosixPath(m.name)
            assert not p.is_absolute() and '..' not in p.parts and (m.isdir() or m.isfile())
        ROOT.mkdir(); bundle.extractall(ROOT, filter='data')
    state = json.loads(META.read_text()); state['files'] = base.inventory(ROOT)
    base.write_json(STATE, state); guard()

def r2_check(key, size):
    req = urllib.request.Request(R2 + key, headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(req, timeout=60) as r:
        assert r.status == 206 and r.headers['Content-Range'] == f'bytes 0-1023/{size}', 'R2 check failed: ' + key

def apply():
    path = ROOT / 'library/audio/catalog.json'
    cat = json.loads(path.read_text())
    base.write_json('oelbaum-ta-original-catalog.json', cat)
    done = 0
    for f in M['files']:
        r2_check(f['key'], f['bytes'])
        old = R2 + f"oelbaum-reb-tzadok-hakohen-part-{f['part']:02d}.mp3"
        hits = [t for t in cat['tracks'] if t.get('audio') in (old, R2 + f['key'])]
        assert len(hits) == 1, f"Expected one catalog entry for part {f['part']}, found {len(hits)}"
        t = hits[0]
        assert t['speaker'] == 'Rabbi Noach Isaac Oelbaum' and re.match(rf"{f['part']}\. ", t['title']), t['title']
        t['audio'] = R2 + f['key']; t['duration'] = f['duration']
        done += 1
    base.write_json(path, cat)
    print(f'{done} Oelbaum entries now play the TorahAnytime recordings.')

def verify():
    before = json.loads(STATE.read_text())['files']; after = base.inventory(ROOT)
    assert not before.keys() - after.keys(), 'Existing files removed'
    changed = {k for k, v in after.items() if before.get(k) != v}
    assert changed <= ALLOWED, 'Unrelated files changed: ' + str(sorted(changed - ALLOWED))
    a = json.loads(Path('oelbaum-ta-original-catalog.json').read_text())['tracks']
    b = json.loads((ROOT / 'library/audio/catalog.json').read_text())['tracks']
    assert len(a) == len(b) and [t['id'] for t in a] == [t['id'] for t in b]
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    assert len(diff) == 30 and all({k for k in set(x) | set(y) if x.get(k) != y.get(k)} <= {'audio', 'duration'} for x, y in diff)
    base.write_json(REPORT, {'changed': sorted(changed), 'expected': {k: after[k] for k in sorted(ALLOWED)}})
    print('Only the 30 Oelbaum audio links and durations changed.')

def published():
    exp = json.loads(REPORT.read_text())['expected']
    for attempt in range(16):
        try:
            assert {k: base.live_digest(k) for k in exp} == exp, 'Published bytes have not converged'
            print('Live catalog verified.'); return
        except Exception as e:
            print(f'Live check {attempt + 1}: {e}', flush=True)
            if attempt == 15: raise
            time.sleep(20)

if __name__ == '__main__':
    m = sys.argv[1]
    if m == 'restore': restore(sys.argv[2])
    else: {'metadata': metadata, 'apply': apply, 'verify': verify, 'guard': guard, 'published': published}[m]()
