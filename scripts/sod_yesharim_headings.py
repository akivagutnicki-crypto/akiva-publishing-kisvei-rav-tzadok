"""Maamar headlines and paragraph sub-headlines for Sod Yesharim, applied to the LIVE reader data (idempotent).

sources/akiva/emes-yesharim-editions/sod-yesharim-headings.json: {section key: {paragraph n: {"maamar": int, "headline": str|None, "sub": str}}}
Each maamar opens with a major heading ("§ Maamar א · Headline", numbered in Hebrew letters and kept left-to-right with a Unicode isolate); in a maamar of more than one paragraph each paragraph
is marked as its os ("אות א", "אות ב", ...), counted afresh in every maamar; every paragraph gets its sub-headline. Rows this script
adds carry "sy": 1, so a re-run replaces them (scripts/mafteach-release.py checks for the isolated heading). The offline manifest (library/data/files.json) is refreshed.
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

def os_letters(n):
    """Hebrew numeral for an os (1 → א, 15 → טו, 16 → טז), without geresh."""
    out = ''
    for v, l in ((400, 'ת'), (300, 'ש'), (200, 'ר'), (100, 'ק')):
        while n >= v: out += l; n -= v
    if n in (15, 16): return out + ('טו' if n == 15 else 'טז')
    tens = ' יכלמנסעפצ'; ones = ' אבגדהוזחט'
    return out + (tens[n // 10] if n >= 10 else '') + (ones[n % 10] if n % 10 else '')

def os_numbers(paras):
    """{paragraph n: os} for the paragraphs of maamarim that have more than one paragraph."""
    by = {}
    for n in sorted(paras, key=int): by.setdefault(paras[n].get('maamar'), []).append(n)
    return {n: i + 1 for ns in by.values() if len(ns) > 1 for i, n in enumerate(ns)}

def apply(site):
    site = Path(site); heads = json.loads(SRC.read_text(encoding='utf-8'))
    d = site / 'library/data/sod-yesharim'
    toc_document = json.loads((d / 'toc.json').read_text(encoding='utf-8'))
    toc = toc_document.get('toc', toc_document)
    byref = {l.get('ref'): l for l in leaves(toc)}
    added = 0; navigation = []
    for key, paras in heads.items():
        leaf = byref.get(f'{BOOK}, {key}')
        assert leaf, 'No reader section for ' + key
        f = d / f"{leaf['id']}.json"
        rows = [r for r in json.loads(f.read_text(encoding='utf-8')) if not r.get('sy')]
        maamarim = []
        for row in rows:
            if not row.get('p'): continue
            number = row['n']; h = paras[str(number)]
            if not maamarim or maamarim[-1]['number'] != h['maamar']:
                assert h.get('headline'), 'Missing maamar headline'
                maamarim.append({'number':h['maamar'], 'title':h['headline'], 'start':number, 'end':number, 'paragraphs':[]})
            m = maamarim[-1]; m['end'] = number
            m['paragraphs'].append({'n':number, 'os':len(m['paragraphs']) + 1, 'title':h.get('sub') or h['headline']})
        leaf['maamarim'] = maamarim
        navigation.append({'key':key, 'ref':leaf['ref'], 'en':leaf['en'], 'he':leaf['he'],
                           'paragraphs':sum(len(m['paragraphs']) for m in maamarim), 'maamarim':maamarim})
        out = []; osn = os_numbers(paras)
        for r in rows:
            h = paras.get(str(r.get('n'))) if r.get('p') else None
            if h:
                if h.get('headline'): out.append({'h': f"§ \u2066Maamar {os_letters(h['maamar'])} · {h['headline']}\u2069", 'sy': 1}); added += 1
                if str(r.get('n')) in osn: out.append({'h': 'אות ' + os_letters(osn[str(r.get('n'))]), 'sy': 1}); added += 1
                if h.get('sub'): out.append({'h': h['sub'], 'sy': 1}); added += 1
            out.append(r)
        f.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    toc['syMaamarToc'] = True
    (d / 'toc.json').write_text(json.dumps(toc_document, ensure_ascii=False, separators=(',', ':')))
    (d / 'navigation.json').write_text(json.dumps({'version':'sod-yesharim-maamarim-2026120602', 'book':BOOK, 'editorial':True,
        'sections':navigation, 'counts':{'sections':len(navigation), 'maamarim':sum(len(s['maamarim']) for s in navigation),
                                        'paragraphs':sum(s['paragraphs'] for s in navigation)}}, ensure_ascii=False, separators=(',', ':')))
    manifest(site)
    print('Sod Yesharim headings:', added)
    return added
