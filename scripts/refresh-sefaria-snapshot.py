"""Prepare and validate the five Reader source packs without touching the live site."""
import concurrent.futures as cf
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import tempfile
import zipfile

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

spec = importlib.util.spec_from_file_location('builder', Path(__file__).with_name('build-sefaria-zips.py'))
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
REV = 'b271cadec2cb978599a7742a7626eefc37a41cfa'
BLOB = 'd838e3a90536a79afbef70d73a686fbf2c54b1ce'
DATE = '2026-12-02T06:04:40Z'
URL = f'https://raw.githubusercontent.com/Sefaria/Sefaria-Export/{REV}/books.json'
MIN = {'tanakh': 630, 'shas': 1230, 'yerushalmi': 480, 'midrash': 125, 'halakhah': 2000}
STRICT = [k for k in MIN if k != 'halakhah']
OUTPUT = Path('fresh-sefaria')


def source_index():
    with requests.Session() as session:
        session.mount('https://', HTTPAdapter(max_retries=Retry(
            total=4, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))))
        response = session.get(URL, timeout=(20, 120))
        response.raise_for_status()
        raw = response.content
    if hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != BLOB:
        raise ValueError('Unexpected Sefaria books.json blob')
    data = json.loads(raw)
    if data['generated_at'] != DATE or data['base_url'] != 'https://storage.googleapis.com/sefaria-export':
        raise ValueError('Wrong Sefaria snapshot')
    return data, builder.digest(raw)


def prepare(tmp, cache, data):
    # Match the original scope. The four Reader inventories carry individual
    # editions. Halakhah also carries the export's merged source files.
    entries = [v for v in data['books']
               if v['versionTitle'] != 'merged' or v['categories'][:1] == ['Halakhah']]
    normalized = tmp / 'reader-editions.json'
    normalized.write_text(json.dumps({'books': entries, 'base_url': data['base_url']}))
    snapshot = dict(revision='20261202-sefaria-export-v1', generated_at=DATE,
                    source='https://github.com/Sefaria/Sefaria-Export', index_url=URL,
                    index_sha256=builder.digest(normalized.read_bytes()), books=[])
    old = json.loads(gzip.decompress((builder.SOURCE / 'exports.json.gz').read_bytes()))
    prior = {b['title']: b for b in old['books'] + old['unavailable']}
    # The Reader also carries works outside these categories, e.g. R. Hartman's
    # notes on Ohr Chadash are classified under Jewish Thought. Carry forward
    # the linked titles, with their new December editions and original categories.
    prefixes = [builder.DEFINITIONS[k][1] for k in STRICT]
    indexed = [b for b in builder.index_books(normalized, snapshot, [[]])
               if b['title'] in prior or any(b['categories'][:len(p)] == p for p in prefixes)]
    seen = {b['title'] for b in indexed}
    snapshot['unavailable'] = [{k: v for k, v in b.items() if k not in ('versions', 'schema_url')}
                               for title, b in prior.items() if title not in seen]

    def schema(book):
        job = dict(kind='schema', title=book['title'], url=book['schema_url'])
        _, file, _ = builder.source_file(job, cache)
        builder.fill_from_schema(book, json.loads(file.read_bytes()))
        before = prior.get(book['title'], {}).get('base_text_titles') or []
        book['base_text_titles'] = list(dict.fromkeys(
            t for t in book['base_text_titles'] + before if isinstance(t, str) and t))
        # Some schema exports omit relationships present in the catalog.
        for field in ('he', 'dependence', 'collectiveTitle', 'base_text_titles'):
            if not book[field] and book['title'] in prior:
                book[field] = prior[book['title']].get(field, book[field])
        return book

    print(f'Checking {len(indexed)} source schemas against the December inventory', flush=True)
    with cf.ThreadPoolExecutor(max_workers=10) as pool:
        snapshot['books'] = list(pool.map(schema, indexed))
    for key in STRICT:
        prefix = builder.DEFINITIONS[key][1]
        old_titles = {b['title'] for b in builder.select_books(old['books'], prefix)}
        new_titles = {b['title'] for b in builder.select_books(snapshot['books'], prefix)}
        assert not old_titles - new_titles, (key, 'lost works', sorted(old_titles - new_titles))
        print(key, 'retained', len(old_titles), 'added', sorted(new_titles - old_titles))
    (tmp / 'exports.json.gz').write_bytes(gzip.compress(json.dumps(snapshot).encode()))
    shutil.copyfile(builder.SOURCE / 'SEFARIA-LICENSE.md', tmp / 'SEFARIA-LICENSE.md')
    return normalized, snapshot


def verify(stage, snapshot, raw_sha):
    path = stage / 'index.json'
    index = json.loads(path.read_text())
    assert set(index['collections']) == set(MIN) and index['sourceDate'] == DATE
    index.update(sourceCommit=REV, indexSha256=raw_sha, indexUrl=URL)
    for key, record in index['collections'].items():
        assert record['books'] >= MIN[key] and record['versions'] >= record['books'], key
        with zipfile.ZipFile(stage / Path(record['file']).name) as z:
            meta = json.loads(z.read('manifest.json'))
            assert len(z.namelist()) == len(set(z.namelist())), key
            assert z.read('SEFARIA-LICENSE.md') == (builder.SOURCE / 'SEFARIA-LICENSE.md').read_bytes()
            assert meta['sourceDate'] == DATE and len(meta['missing']) == record['missing']
            assert len(meta['notInPublicExport']) == record['unavailable']
            assert not meta['missing'] or (key == 'halakhah' and len(meta['missing']) <= 40), key
            # No network timeout, rate limit, or server failure qualifies as unavailable.
            for failure in meta['missing']:
                if not re.search(r'(404|410) Client Error|Wrong source title|Missing schema|Missing or wrong edition|Wrong edition language|Expecting value|Invalid control character|Unterminated string|Expecting .+ delimiter', failure['error']):
                    raise RuntimeError(failure)
                print('Unusable Halakhah export:', failure['title'], failure['error'], flush=True)
            works = {b['title']: b for b in meta['books']}
            assert len(works) == record['books']
            if key in STRICT:
                expected = builder.select_books(snapshot['books'], builder.DEFINITIONS[key][1])
                for book in expected:
                    expected_urls = {book['schema_url']} | {v['json_url'] for v in book['versions']}
                    assert expected_urls == {f['sourceURL'] for f in works[book['title']]['files']}, book['title']
            versions = [f for b in works.values() for f in b['files'] if 'versionTitle' in f]
            assert len(versions) == record['versions'] and {f['language'] for f in versions} == {'Hebrew', 'English'}
            assert all('license' in f and 'versionSource' in f for f in versions)
            print(key, 'works', len(works), 'versions', len(versions), 'not exported', record['unavailable'],
                  'unusable', record['missing'], flush=True)
    path.write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n')


def main():
    if OUTPUT.exists():
        raise FileExistsError(OUTPUT)
    with tempfile.TemporaryDirectory(dir='.', prefix='.sefaria-') as folder:
        tmp = Path(folder)
        cache, stage = tmp / 'cache', tmp / 'output'
        cache.mkdir()
        data, sha = source_index()
        normalized, snapshot = prepare(tmp, cache, data)
        # The standard builder verifies schema, title, edition, language, CRC
        # and all file digests. Only the separate Halakhah set allows omissions.
        builder.SOURCE = tmp
        builder.build(list(MIN), cache, stage, normalized)
        verify(stage, snapshot, sha)
        stage.rename(OUTPUT)


if __name__ == '__main__':
    main()
