#!/usr/bin/env python3
"""Apply rewritten Kometz HaMinchah KDP v8 notes from JSONL batches to kh.json.gz.

Each line: {"n": <note number>, "paragraphs": ["text with [[Label|sefaria:Ref]], [[Label|kisvei:Ref]], **bold**"]}.
Keeps every note's fid, w and ctx (so placement on the reader's Hebrew is unchanged); replaces paragraphs and sources.
usage: kometz-notes-apply.py BATCH.jsonl [...]   (rewrites sources/akiva/overlays/kdp-v8-notes/kh.json.gz in place)"""
import gzip, json, re, sys
from pathlib import Path
from urllib.parse import quote

P = Path(__file__).resolve().parent.parent / 'sources/akiva/overlays/kdp-v8-notes/kh.json.gz'
READER = 'https://akivagutnicki-crypto.github.io/akiva-publishing-kisvei-rav-tzadok/library/#/read/'
TOK = re.compile(r'\[\[([^\]|]+)\|(sefaria|kisvei):([^\]]+)\]\]|\*\*(.+?)\*\*')


def sef(ref):
    ref = ref.strip()
    m = re.match(r'^(.*?)[ ]((?:\d+[ab]?)(?::\d+)*(?:-[\d:ab]+)?)$', ref)
    if not m:
        return 'https://www.sefaria.org/' + quote(ref.replace(' ', '_'), safe=",_()'") + '?lang=bi'
    t, a = m.groups()
    return 'https://www.sefaria.org/' + quote(t.replace(' ', '_'), safe=",_()'") + '.' + a.replace(':', '.') + '?lang=bi'


def kis(ref):
    return READER + ref.strip().replace(' ', '_')


def parse(par, refs):
    runs, i = [], 0
    for m in TOK.finditer(par):
        if m.start() > i:
            runs.append({'text': par[i:m.start()], 'bold': False, 'href': None})
        if m.group(4) is not None:
            runs.append({'text': m.group(4), 'bold': True, 'href': None})
        else:
            label, lib, ref = m.group(1).strip(), m.group(2), m.group(3).strip()
            url = sef(ref) if lib == 'sefaria' else kis(ref)
            runs.append({'text': label, 'bold': True, 'href': url})
            if ref not in [r['ref'] for r in refs]:
                refs.append({'ref': ref, 'url': url,
                             'connectionsUrl': url + '&with=all' if lib == 'sefaria' else url, 'library': lib})
        i = m.end()
    if i < len(par):
        runs.append({'text': par[i:], 'bold': False, 'href': None})
    return runs


def main(paths):
    data = json.load(gzip.open(P))
    byn = {n['n']: n for n in data['notes']}
    done = 0
    for p in paths:
        for line in open(p, encoding='utf-8'):
            if not line.strip():
                continue
            x = json.loads(line)
            n = byn[int(x['n'])]
            refs = []
            paras = [parse(par, refs) for par in x['paragraphs'] if par.strip()]
            assert paras and any(r['href'] for r in paras[0]) or refs, f"note {x['n']}: no source link"
            n['paragraphs'], n['sources'] = paras, refs
            done += 1
    raw = json.dumps(data, ensure_ascii=False, separators=(',', ':')).encode()
    with open(P, 'wb') as f:
        with gzip.GzipFile(fileobj=f, mode='wb', mtime=0, filename='') as g:
            g.write(raw)
    print('notes rewritten:', done)


if __name__ == '__main__':
    main(sys.argv[1:])
