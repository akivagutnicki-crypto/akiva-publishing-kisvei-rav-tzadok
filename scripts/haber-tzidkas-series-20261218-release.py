#!/usr/bin/env python3
"""List Rabbi Yaakov Haber's earlier Tzidkas HaTzaddik shiurim (1-132) in the Audio section, in the same series as
shiur 133, each with its recording and transcript. The recordings and transcripts are already published."""
import importlib.util
import json
from pathlib import Path
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
NAME = 'haber-tzidkas-series-20261218'
release.ROOT = Path('.' + NAME + '-site')
release.META = Path(NAME + '-publication.json')
release.STATE = Path(NAME + '-baseline.json')
release.REPORT = Path(NAME + '-verification.json')
M = json.loads(Path('incoming/' + NAME + '/manifest.json').read_text())
MARK, ROWS = M['mark'], M['rows']
IDS = [r['id'] for r in ROWS]
R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js', 'audio/shiurim-transcripts.json']
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/shiurim-transcripts.json']


def apply():
    root = release.ROOT / 'library'
    idx = json.loads((root / 'audio/shiurim-transcripts.json').read_text())
    release.base.write_json(NAME + '-original.json', idx)
    have = {x['id'] for x in idx}
    new = 0
    for r in ROWS:
        assert re.fullmatch(r'haber-tzidkas-hatzaddik-\d{3}\.mp3', r['audio'])
        for k in ('pdf', 'docx'):
            assert (root / r[k]).is_file(), 'Transcript not on the site: ' + r[k]
        if r['id'] not in have:
            idx.append(r); new += 1
    release.base.write_json(root / 'audio/shiurim-transcripts.json', idx)
    p = root / 'audio-library.js'
    text, n = re.subn(r"audio/shiurim-transcripts\.json\?v=[^'\" ]+", "audio/shiurim-transcripts.json?v=" + MARK, p.read_text()); assert n == 1
    p.write_text(text)
    p = root / 'sefer-shiurim.js'
    text, n = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", p.read_text()); assert n == 1
    p.write_text(text)
    for name in ['index.html', 'sw.js']:
        p = root / name; text = p.read_text()
        for asset in ['audio-library.js', 'sefer-shiurim.js']:
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js' and MARK + '-' not in text:
            text = text.replace('const SHELL = `', 'const SHELL = `' + MARK + '-', 1)
        p.write_text(text)
    same = [x for x in idx if x.get('series') == 'Tzidkas HaTzaddik' and x.get('speaker') == 'Rabbi Yaakov Haber']
    print('Listed', new, 'earlier shiurim; the series now holds', len(same))


def verify():
    release.verify()
    before = json.loads(Path(NAME + '-original.json').read_text())
    after = json.loads((release.ROOT / 'library/audio/shiurim-transcripts.json').read_text())
    assert after[:len(before)] == before, 'Earlier entries changed'
    assert all(x['id'] in IDS for x in after[len(before):])
    assert len({x['id'] for x in after}) == len(after), 'Duplicate shiur'
    print('Earlier entries unchanged;', len(after) - len(before), 'added.')


def published():
    report = json.loads(release.REPORT.read_text())
    def verify_live(item):
        name, digest = item
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                return
            except (AssertionError, OSError):
                if attempt == 9: raise
                time.sleep(8)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(verify_live, report['expected'].items()))
    def ranged(r):
        req = urllib.request.Request(R2 + r['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
        with urllib.request.urlopen(req, timeout=30) as response:
            assert response.status == 206, 'Recording not available: ' + r['audio']
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(ranged, ROWS))
    print('Live catalogue verified; all', len(ROWS), 'recordings answer byte-range requests.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
