#!/usr/bin/env python3
"""Add the recording of Rabbi Yaakov Haber's Tzidkas HaTzaddik shiur 133 (Ois 117) to the shiur already published
with its transcript: upload it to the audio store as haber-tzidkas-hatzaddik-133.mp3 and point the shiur at it."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
NAME = 'haber-tzidkas-133-audio-20261218'
release.ROOT = Path('.' + NAME + '-site')
release.META = Path(NAME + '-publication.json')
release.STATE = Path(NAME + '-baseline.json')
release.REPORT = Path(NAME + '-verification.json')
M = json.loads(Path('incoming/' + NAME + '/manifest.json').read_text())
MARK, ID, KEY = M['mark'], M['id'], M['key']
URL = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/' + KEY
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js', 'audio/shiurim-transcripts.json']
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/audio/shiurim-transcripts.json']


def upload():
    assert re.fullmatch(r'haber-tzidkas-hatzaddik-\d{3}\.mp3', KEY)
    source = Path(KEY)
    with source.open('wb') as output:
        for part in M['chunks']:
            chunk = Path(part['path'])
            assert chunk.stat().st_size == part['bytes'] and release.base.digest(chunk) == part['sha256'], 'Recording part differs'
            with chunk.open('rb') as stream:
                shutil.copyfileobj(stream, output)
    assert source.stat().st_size == M['audioBytes'] and release.base.digest(source) == M['audioSha256']
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    head = subprocess.run(['aws', 's3api', '--endpoint-url', endpoint, 'head-object', '--bucket', 'akiva-audio', '--key', KEY], capture_output=True, text=True)
    if head.returncode == 0:
        existing = json.loads(head.stdout)
        assert existing['ContentLength'] == M['audioBytes'], 'Existing audio size differs; refusing overwrite'
        assert existing.get('Metadata', {}).get('sha256') == M['audioSha256'], 'Existing audio hash differs; refusing overwrite'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, 'Cannot inspect audio storage: ' + head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + KEY, '--endpoint-url', endpoint,
                        '--content-type', 'audio/mpeg', '--metadata', 'sha256=' + M['audioSha256'], '--only-show-errors'], check=True)
    req = urllib.request.Request(URL + '?verify=' + str(time.time_ns()), headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(req, timeout=180) as response:
        digest, size = hashlib.sha256(), 0
        while block := response.read(1024 * 1024):
            size += len(block); digest.update(block)
    assert size == M['audioBytes'] and digest.hexdigest() == M['audioSha256']
    print('Verified audio', KEY, size, flush=True)


def apply():
    root = release.ROOT / 'library'
    idx = json.loads((root / 'audio/shiurim-transcripts.json').read_text())
    release.base.write_json(NAME + '-original.json', idx)
    row = next((x for x in idx if x['id'] == ID), None)
    assert row is not None, 'The shiur must already be published with its transcript'
    assert not row.get('audio') or row['audio'] == KEY
    row['audio'] = KEY
    row['duration'] = M['duration']
    # Join Rabbi Haber's existing Tzidkas HaTzaddik series as the Audio section lists it (sefer-extra-tracks).
    extra_path = root / 'audio/sefer-extra-tracks.json'
    extra = json.loads(extra_path.read_text()).get('tracks', []) if extra_path.exists() else []
    peers = [t for t in extra + idx if t['id'].startswith('haber-tzidkas-hatzaddik-') and t['id'] != ID]
    print('Earlier shiurim in the series:', len(peers), json.dumps(peers[-1], ensure_ascii=False)[:400] if peers else '')
    if peers:
        speaker, series = peers[-1]['speaker'], peers[-1]['series']
        tail = row['title'].split(' - ', 2)[-1]
        row['speaker'], row['series'] = speaker, series
        row['title'] = f"133 - {speaker} - {tail}" if re.match(r'\d{3} - ', peers[-1].get('title', '')) or True else tail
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
    print('The shiur now plays its recording', KEY)


def verify():
    release.verify()
    before = json.loads(Path(NAME + '-original.json').read_text())
    after = json.loads((release.ROOT / 'library/audio/shiurim-transcripts.json').read_text())
    assert [x for x in after if x['id'] != ID] == [x for x in before if x['id'] != ID]
    a = next(x for x in after if x['id'] == ID); b = next(x for x in before if x['id'] == ID)
    assert {k: v for k, v in a.items() if k not in ('audio', 'duration', 'speaker', 'series', 'title')} == {k: v for k, v in b.items() if k not in ('audio', 'duration', 'speaker', 'series', 'title')}
    print(json.dumps(a, ensure_ascii=False))
    print('Only the new shiur changed: it now has its recording.')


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
    req = urllib.request.Request(URL, headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(req, timeout=30) as response:
        assert response.status == 206 and response.headers['Content-Range'] == f"bytes 0-1023/{M['audioBytes']}"
    print('Live catalogue and audio seeking verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()
