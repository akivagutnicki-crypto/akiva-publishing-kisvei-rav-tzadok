#!/usr/bin/env python3
"""Publish Rabbi Yaakov Haber's Tzidkas HaTzaddik shiur 133 (Ois 117, Anger, Desire and the Balance of Fire and Water)
with its Word and PDF transcript on the current Reader: in his Tzidkas HaTzaddik series, at Tzidkas HaTzaddik 117,
and at the top of Recently Added. There is no recording yet, so the shiur is listed with its transcript only."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import sys
import time
from concurrent.futures import ThreadPoolExecutor

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
NAME = 'haber-tzidkas-117-20261218'
release.ROOT = Path('.' + NAME + '-site')
release.META = Path(NAME + '-publication.json')
release.STATE = Path(NAME + '-baseline.json')
release.REPORT = Path(NAME + '-verification.json')
manifest = json.loads(Path('incoming/' + NAME + '/manifest.json').read_text())
ENTRIES, MARK = manifest['entries'], manifest['mark']
TRACKS = [e['track'] for e in ENTRIES]
IDS = [t['id'] for t in TRACKS]
DOCS = [t[k] for t in TRACKS for k in ('pdf', 'docx')]
DATA = ['audio/catalog.json', 'audio/sefer-shiurim.json', 'audio/shiurim-transcripts.json', 'audio/shiur-titles.json']
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js'] + DATA + DOCS
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/' + d for d in DATA if not d.endswith('shiur-titles.json')]


def apply():
    root = release.ROOT / 'library'
    original = {d: json.loads((root / d).read_text()) if (root / d).exists() else {} for d in DATA}
    release.base.write_json(NAME + '-original.json', original)
    catalog, links, idx, titles = (json.loads(json.dumps(original[d])) for d in DATA)
    assert catalog.get('additionOrder'), 'Recent list order missing from the live catalog'
    for e in ENTRIES:
        t = e['track']
        assert not any(x['id'] == t['id'] for x in idx), 'Shiur already listed: ' + t['id']
        # Join his existing Tzidkas HaTzaddik series exactly as it is written there.
        series = [x for x in idx if x['id'].startswith('haber-tzidkas-hatzaddik-')]
        if series:
            speaker, name = series[-1]['speaker'], series[-1]['series']
            nums = [int(m.group(1)) for x in series if (m := re.match(r'(\d{3}) - ', x['title']))]
            assert not nums or int(t['num']) not in nums, 'Shiur number already used: ' + t['num']
        else:
            speaker, name = t['speaker'], t['series']
        row = {'id': t['id'], 'title': f"{t['num']} - {speaker} - {t['title']}", 'speaker': speaker, 'series': name,
               'duration': t['duration'], 'docx': t['docx'], 'pdf': t['pdf']}
        idx.append(row)
        print('Series:', speaker, '/', name, '(' + str(len(series)) + ' earlier shiurim)')
        if t['id'] in catalog['additionOrder']:
            catalog['additionOrder'].remove(t['id'])
        catalog['additionOrder'].append(t['id'])
        for ref in e['refs']:
            ids = links.setdefault(ref, [])
            if t['id'] not in ids:
                ids.append(t['id'])
        titles[t['id']] = t['about']
        for kind in ('pdf', 'docx'):
            src = Path('dist/library') / t[kind]
            assert release.base.digest(src) == t[kind + 'Sha256'], 'Document differs: ' + t[kind]
            dest = root / t[kind]; dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
    (root / 'audio/catalog.json').write_text(json.dumps(catalog, indent=2) + '\n')
    for d, obj in (('audio/sefer-shiurim.json', links), ('audio/shiurim-transcripts.json', idx), ('audio/shiur-titles.json', titles)):
        release.base.write_json(root / d, obj)
    # Refresh the cache keys of the catalogues so readers see the new shiur at once.
    p = root / 'audio-library.js'; text = p.read_text()
    text, n = re.subn(r"audio/catalog\.json\?v=[^'\" ]+", "audio/catalog.json?v=" + MARK, text); assert n == 1, 'Unexpected audio catalogue loader'
    text, n = re.subn(r"audio/shiurim-transcripts\.json\?v=[^'\" ]+", "audio/shiurim-transcripts.json?v=" + MARK, text); assert n == 1, 'Unexpected transcript catalogue loader'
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
    print('Added the shiur to the Haber Tzidkas HaTzaddik series, Recently Added, and Tzidkas HaTzaddik 117.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    before = json.loads(Path(NAME + '-original.json').read_text())
    after = {d: json.loads((root / d).read_text()) for d in DATA}
    cat0, cat1 = before['audio/catalog.json'], after['audio/catalog.json']
    assert cat1['tracks'] == cat0['tracks'] and cat1.get('collections') == cat0.get('collections')
    assert cat1['additionOrder'][-len(IDS):] == IDS
    assert [i for i in cat1['additionOrder'] if i not in IDS] == [i for i in cat0['additionOrder'] if i not in IDS]
    idx0, idx1 = before['audio/shiurim-transcripts.json'], after['audio/shiurim-transcripts.json']
    assert idx1[:len(idx0)] == idx0 and [x['id'] for x in idx1[len(idx0):]] == IDS
    links0, links1 = before['audio/sefer-shiurim.json'], after['audio/sefer-shiurim.json']
    for ref, ids in links0.items():
        assert links1[ref][:len(ids)] == ids
    for e in ENTRIES:
        t = e['track']
        assert {ref for ref, ids in links1.items() if t['id'] in ids} == set(e['refs'])
        for kind in ('pdf', 'docx'):
            assert release.base.digest(root / t[kind]) == t[kind + 'Sha256']
    t0, t1 = before['audio/shiur-titles.json'], after['audio/shiur-titles.json']
    assert {k: v for k, v in t1.items() if k not in IDS} == t0
    print('Preserved every earlier shiur, passage link, title and the recent order.')


def published():
    report = json.loads(release.REPORT.read_text())
    def verify_live(item):
        name, digest = item
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                return
            except (AssertionError, OSError):
                if attempt == 9:
                    raise
                time.sleep(8)
    with ThreadPoolExecutor(max_workers=5) as pool:
        list(pool.map(verify_live, report['expected'].items()))
    print('Live transcripts, series listing, passage link and recent list verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
