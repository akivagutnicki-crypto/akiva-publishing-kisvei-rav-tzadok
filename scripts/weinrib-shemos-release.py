#!/usr/bin/env python3
"""Publish three supplied shiurim with their own transcripts on the current Reader."""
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

spec = importlib.util.spec_from_file_location('audio_release', Path(__file__).with_name('audio-library-release.py'))
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)
release.ROOT = Path('.weinrib-shemos-site')
release.META = Path('weinrib-shemos-publication.json')
release.STATE = Path('weinrib-shemos-baseline.json')
release.REPORT = Path('weinrib-shemos-verification.json')
MANIFEST = Path('incoming/weinrib-shemos-20261231/manifest.json')
manifest = json.loads(MANIFEST.read_text())
ALL = manifest['entries']
ENTRY = ALL[0]
HABER = ALL[1:]
DATA = ['audio/catalog.json', 'audio/sefer-shiurim.json', 'audio/shiurim-transcripts.json', 'audio/shiur-titles.json']

TRACK, MARK = ENTRY['track'], manifest['mark']
DOC_KINDS = ('pdf', 'docx')
ASSETS = ['index.html', 'sw.js', 'audio-library.js', 'sefer-shiurim.js',
          'audio/catalog.json', 'audio/sefer-shiurim.json'] + DATA[2:] + [e['track'][k] for e in ALL for k in DOC_KINDS]
release.assets = lambda: ASSETS
release.allowed = lambda: {'library/' + name for name in ASSETS}
release.GUARDS += ['library/' + n for n in DATA]


def upload():
    for item in ALL:
        upload_one(item, item['track'])


def upload_one(ENTRY, TRACK):
    source = Path(TRACK['audio'].rsplit('/',1)[-1])
    assert re.fullmatch(r'[a-z0-9-]+\.mp3',source.name)
    with source.open('wb') as output:
        for part in ENTRY['chunks']:
            chunk = Path(part['path'])
            assert chunk.stat().st_size == part['bytes']
            assert release.base.digest(chunk) == part['sha256'], 'Recording part differs'
            with chunk.open('rb') as stream:
                shutil.copyfileobj(stream, output)
    assert source.stat().st_size == TRACK['audioBytes']
    assert release.base.digest(source) == TRACK['audioSha256'], 'Original recording differs'
    key = source.name
    assert re.fullmatch(r'[a-z0-9-]+\.mp3', key)
    assert TRACK['audio'] == 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/' + key
    endpoint = 'https://a0d02d4a20cbc470a8d4c8efd601f930.r2.cloudflarestorage.com'
    common = ['aws', 's3api', '--endpoint-url', endpoint]
    head = subprocess.run(common + ['head-object', '--bucket', 'akiva-audio', '--key', key], capture_output=True, text=True)
    if head.returncode == 0:
        existing = json.loads(head.stdout)
        assert existing['ContentLength'] == TRACK['audioBytes'], 'Existing audio size differs'
        assert existing.get('Metadata', {}).get('sha256') == TRACK['audioSha256'], 'Existing audio hash differs'
    else:
        assert '404' in head.stderr or 'Not Found' in head.stderr, 'Cannot inspect audio storage: ' + head.stderr
        subprocess.run(['aws', 's3', 'cp', str(source), 's3://akiva-audio/' + key,
                        '--endpoint-url', endpoint, '--content-type', 'audio/mpeg',
                        '--metadata', 'sha256=' + TRACK['audioSha256'], '--only-show-errors'], check=True)
    request = urllib.request.Request(TRACK['audio'] + '?verify=' + str(time.time_ns()), headers={'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=120) as response:
        digest = hashlib.sha256(); size = 0
        while block := response.read(1024 * 1024):
            digest.update(block); size += len(block)
    assert size == TRACK['audioBytes'] and digest.hexdigest() == TRACK['audioSha256']
    print('Original MP3 recording verified byte for byte.')


def replace_once(text, old, new):
    if new in text:
        return text
    assert text.count(old) == 1, 'Unexpected player code: ' + old[:90]
    return text.replace(old, new, 1)


def patch_ui(root):
    p = root / 'audio-library.js'; text = p.read_text()
    # Preserve the running Reader version, including links belonging to earlier shiurim.
    for name in reversed(TRACK['sefarim']):
        assert re.fullmatch('[A-Za-z ]+', name)
        if "['" + name + "'," not in text:
            text = replace_once(text, 'const SEFARIM = [',
                                f"const SEFARIM = [['{name}', /{name.lower()}/i], ")
    assert 'readerSources: t.readerSources' in text and 'group.note ?' in text
    assert 'Kedushas Levi' in text and 'al-passage-pdf' in text
    text, n = re.subn(r"audio/catalog\.json\?v=[^'\" ]+", 'audio/catalog.json?v=' + MARK, text)
    assert n == 1
    text, n = re.subn(r"audio/shiurim-transcripts\.json\?v=[^'\" ]+", "audio/shiurim-transcripts.json?v=" + MARK, text)
    assert n == 1
    anchor = 'audio: t.audio ? R2 + t.audio : null, pdf: t.pdf, docx: t.docx'
    text = replace_once(text, anchor, anchor + ', readerSources: t.readerSources')
    p.write_text(text)
    p = root / 'sefer-shiurim.js' ; text = p.read_text()
    text, n = re.subn(r"const V = '[^']+'", "const V = '" + MARK + "'", text)
    assert n == 1
    p.write_text(text)
    for name in ('index.html', 'sw.js'):
        p = root / name; text = p.read_text()
        for asset in ('audio-library.js', 'sefer-shiurim.js'):
            text = re.sub(re.escape(asset) + r"\?v=[^'\"<>\s]+", asset + '?v=' + MARK, text)
        if name == 'sw.js' and MARK + '-' not in text:
            text = replace_once(text, 'const SHELL = `', 'const SHELL = `' + MARK + '-')
        p.write_text(text)


def apply():
    root = release.ROOT / 'library'
    original = {d: json.loads((root / d).read_text()) for d in DATA}
    release.base.write_json('weinrib-shemos-original.json', original)
    c, links, idx, titles = (json.loads(json.dumps(original[d])) for d in DATA)
    prior = next(t for t in c['tracks'] if t['id'] == 'gutnicki-shemos-leaders-speech-three-signs')
    assert prior['illustratedEssay']['title'] == 'The Sentence That Changed the Terms'
    assert (root / prior['illustratedEssay']['pdf']).is_file() and c['additionOrder']
    extra = json.loads((root / 'audio/sefer-extra-tracks.json').read_text())['tracks']
    series = next(row for row in idx if row['id'].startswith('haber-tzidkas-hatzaddik-133-'))
    for e in ALL:
        t = e['track']
        uid = t['id']
        assert not any(q.get('audioSha256') == t['audioSha256'] and q['id'] != uid for q in idx + c['tracks'] + extra)
        if e is ENTRY:
            target, row = c['tracks'], t
        else:
            assert (series['speaker'], series['series']) == (t['speaker'],t['series'])
            prefix = 'haber-tzidkas-hatzaddik-' + t['num']
            assert not any(q['id'].startswith(prefix) and q['id'] != uid for q in idx + c['tracks'] + extra)
            target = idx
            row = dict(t)
            row['title'] = f"{t['num']} - {t['speaker']} - {t['title']}"
            row['audio'] = t['audio'].rsplit('/',1)[-1]
            assert row['audio'] == prefix + '.mp3'
            assert titles.get(uid,t['about']) == t['about']
            titles[uid] = t['about']
        old = [q for q in idx + c['tracks'] + extra if q['id'] == uid]
        assert not old or old == [row], 'Mismatched shiur: ' + uid
        if not old:
            target.append(row)
        if uid not in c['additionOrder']:
            c['additionOrder'].append(uid)
        for ref in e['refs']:
            ids = links.setdefault(ref, [])
            if uid not in ids:
                ids.append(uid)
        for kind in DOC_KINDS:
            src = Path('dist/library') / t[kind]
            assert release.base.digest(src) == t[kind + 'Sha256']
            dest = root / t[kind]
            dest.parent.mkdir(parents=True, exist_ok=True)
            assert not dest.exists() or release.base.digest(dest) == t[kind+'Sha256'], 'Transcript collision'
            shutil.copyfile(src,dest)
    for d, obj in zip(DATA,(c, links, idx, titles)):
        (root / d).write_text(json.dumps(obj,indent=2)+'\n')
    patch_ui(root)
    print('Added three recordings with their six transcripts and passage links.')


def verify():
    release.verify()
    root = release.ROOT / 'library'
    original = json.loads(Path('weinrib-shemos-original.json').read_text())
    c, links, idx, titles = (json.loads((root / d).read_text()) for d in DATA)
    prev, refs, old_idx, old_titles = (original[d] for d in DATA)
    wanted = [e['track']['id'] for e in ALL]
    for name in ('additionOrder','tracks'):
        assert c[name][:len(prev[name])] == prev[name]
    assert c.get('collections') == prev.get('collections')
    assert c['additionOrder'][-3:] == wanted
    assert idx[:len(old_idx)] == old_idx
    assert all(titles[k] == v for k,v in old_titles.items())
    assert all(links[ref][:len(items)] == items for ref,items in refs.items())
    for e in ALL:
        t = e['track']; uid = t['id']
        assert c['additionOrder'].count(uid) == 1
        assert {ref for ref, ids in links.items() if uid in ids} == set(e['refs'])
        rows = [x for x in c['tracks'] + idx if x['id'] == uid]
        assert len(rows) == 1 and rows[0]['audio'].rsplit('/',1)[-1] == t['audio'].rsplit('/',1)[-1]
        for k in DOC_KINDS:
            assert rows[0][k] == t[k] and release.base.digest(root/t[k]) == t[k+'Sha256']
    print('All existing entries preserved. Three recordings and six documents verified.')


def published():
    report = json.loads(release.REPORT.read_text())
    for name, digest in report['expected'].items():
        for attempt in range(10):
            try:
                assert release.base.live_digest(name) == digest, 'Live content differs: ' + name
                break
            except (AssertionError, OSError):
                if attempt == 9:
                    raise
                time.sleep(8)
    for item in ALL:
        verify_audio(item['track'])


def verify_audio(TRACK):
    request = urllib.request.Request(TRACK['audio'], headers={'Range': 'bytes=0-1023', 'User-Agent': 'akiva-audio-check'})
    with urllib.request.urlopen(request, timeout=30) as response:
        assert response.status == 206
        assert response.headers['Content-Range'] == f"bytes 0-1023/{TRACK['audioBytes']}"
        assert response.headers['Content-Type'].split(';')[0] == 'audio/mpeg'
    print('Live documents, passage links, recent list and original audio seeking verified.')


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'restore': release.restore(sys.argv[2])
    elif mode == 'patch-ui': patch_ui(Path(sys.argv[2]))
    else: {'upload': upload, 'apply': apply, 'verify': verify, 'metadata': release.metadata,
           'guard': release.guard, 'published': published}[mode]()


