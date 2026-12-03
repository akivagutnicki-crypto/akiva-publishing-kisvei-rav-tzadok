"""Maamar headlines and paragraph sub-headlines for Sod Yesharim, applied to the LIVE reader data (idempotent).

sources/akiva/emes-yesharim-editions/sod-yesharim-headings.json: {section key: {paragraph n: {"maamar": int, "headline": str|None, "sub": str}}}
Each maamar opens with a major heading ("§ Maamar k · Headline"); every paragraph gets its sub-headline. Rows this script
adds carry "sy": 1, so a re-run replaces them. The offline manifest (library/data/files.json) is refreshed.
"""
import json, hashlib
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / 'sources/akiva/emes-yesharim-editions/sod-yesharim-headings.json'
BOOK = 'Sod Yesharim'

def leaves(node):
    return [x for c in node.get('children', []) for x in leaves(c)] if node.get('children') else [node]

def manifest(site):
    data = site / 'library/data'; f = data / 'files.json'
    if not f.exists(): return
    old = json.loads(f.read_text(encoding='utf-8'))
    files = sorted(str(p.relative_to(data)) for p in data.rglob('*') if p.is_file() and p.name != 'files.json' and not p.is_symlink())
    h = hashlib.sha256(); total = 0
    for name in files:
        b = (data / name).read_bytes(); total += len(b); h.update(name.encode()); h.update(b'\0'); h.update(b)
    if isinstance(old, dict) and 'version' in old:
        old.update({'version': h.hexdigest()[:16], 'bytes': total, 'files': files})
        f.write_text(json.dumps(old), encoding='utf-8')

def apply(site):
    site = Path(site); heads = json.loads(SRC.read_text(encoding='utf-8'))
    d = site / 'library/data/sod-yesharim'
    toc = json.loads((d / 'toc.json').read_text(encoding='utf-8'))
    toc = toc.get('toc', toc)
    byref = {l.get('ref'): l for l in leaves(toc)}
    added = 0
    for key, paras in heads.items():
        leaf = byref.get(f'{BOOK}, {key}')
        assert leaf, 'No reader section for ' + key
        f = d / f"{leaf['id']}.json"
        rows = [r for r in json.loads(f.read_text(encoding='utf-8')) if not r.get('sy')]
        out = []
        for r in rows:
            h = paras.get(str(r.get('n'))) if r.get('p') else None
            if h:
                if h.get('headline'): out.append({'h': f"§ Maamar {h['maamar']} · {h['headline']}", 'sy': 1}); added += 1
                if h.get('sub'): out.append({'h': h['sub'], 'sy': 1}); added += 1
            out.append(r)
        f.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    manifest(site)
    print('Sod Yesharim headings:', added)
    return added
