#!/usr/bin/env python3
"""Publish only the reader's Mafteach search script (dist/library/mafteach-search.js) over the complete current Reader.

The parsha source sheet's "+N more" under each pasuk opens the rest of that pasuk's sources (Dec 2026). Every other
published file stays byte for byte as it is live; library/index.html and library/sw.js change only in the script's
version, and the service worker's shell cache gets a new name so installed Readers fetch the new script.

Modes: metadata, restore ARCHIVE, apply, verify, guard, published (as scripts/sod-yesharim-navigation-release.py).
"""
import hashlib, importlib.util, json, re, shutil, sys, time
from pathlib import Path

def module(name, filename):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(filename))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

release = module('audio_release', 'audio-library-release.py')
release.ROOT = Path('.maf-search-site'); release.META = Path('maf-search-publication.json')
release.STATE = Path('maf-search-baseline.json'); release.REPORT = Path('maf-search-verification.json')
release.GUARDS += ['library/mafteach-search.js']
VERSION = '20261206-pasuk-sources-v20'
# the search script live before this release (dist/library/mafteach-search.js as of the Dec 2 Mafteach FAQ release):
# anything else live means another release patched it, and copying the repository's file would undo that
BASELINE_SHA256 = '37f6b98075805375a4f8e9fa19d9206afd11a727b79daae2ae72e0d976d54b68'
STATIC = ['library/index.html', 'library/sw.js', 'library/mafteach-search.js']
release.allowed = lambda: set(STATIC)

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def apply():
    root = release.ROOT
    live = root / 'library/mafteach-search.js'
    assert sha(live) in (BASELINE_SHA256, sha('dist/library/mafteach-search.js')), 'The live search script is not the one this release was built on'
    shutil.copyfile('dist/library/mafteach-search.js', live)
    for name in ('index.html', 'sw.js'):
        p = root / 'library' / name; text = p.read_text(encoding='utf-8')
        text, n = re.subn(r"mafteach-search\.js\?v=[A-Za-z0-9._-]+", 'mafteach-search.js?v=' + VERSION, text)
        assert n >= 1, 'Search script reference missing in ' + name
        if name == 'sw.js':
            m = re.search(r'const SHELL = `([^`]*)`;', text); assert m, 'Service worker SHELL not found'
            if VERSION not in m.group(1): text = text.replace(m.group(0), 'const SHELL = `' + m.group(1) + '-maf-' + VERSION + '`;', 1)
        p.write_text(text, encoding='utf-8')
    print('Search script', VERSION, 'staged; index.html and sw.js point to it.')

def published():
    expected = json.loads(release.REPORT.read_text())['expected']
    for attempt in range(40):          # GitHub Pages can take several minutes to serve a new deployment
        try:
            for name in STATIC: assert release.base.live_digest(name) == expected[name], 'Not live yet: ' + name
            print('Live:', ', '.join(STATIC)); return
        except Exception as e:
            print(f'Live check {attempt + 1}: {e}', flush=True); time.sleep(20)
    raise SystemExit('The new search script did not go live')

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'metadata': release.metadata, 'apply': apply, 'verify': release.verify, 'guard': release.guard, 'published': published}[mode]()
