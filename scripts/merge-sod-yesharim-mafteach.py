#!/usr/bin/env python3
"""Replace only Sod Yesharim editorial heading entries in the current published index."""
from collections import Counter, defaultdict
import json, re, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

def norm(s):
    s = re.sub('[֑-ׇ]', '', s)
    s = s.translate(str.maketrans('ךםןףץ','כמנפצ'))
    s = re.sub('[׳״\'"`´ʼ‘’“”]', '', s)
    return ' ' + re.sub(r'\s+', ' ', re.sub('[^א-תa-z0-9]+',' ',s,flags=re.I).lower()).strip() + ' '

def key(s):
    return re.sub('[^a-z0-9]+','-',unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()).strip('-')

def is_sy(entry): return str(entry.get('id','')).startswith('ax-sy-')
def write(path, value): path.write_text(json.dumps(value,ensure_ascii=False,separators=(',',':')))
def grouped(entries, field):
    groups = defaultdict(list)
    for e in entries:
        if field == 'topic':
            for n in set(x for x in [e.get('T'),e.get('U')] if x is not None): groups[str(n)].append(e)
        else:
            for r in e['r']:
                if r[1]: groups[key(r[1])].append({**e,'r':[r],'nr':len(e['r'])})
    return groups

def merge(site):
    base = Path(site) / 'mcp-data/mafteach'
    source = json.loads((ROOT/'sources/mafteach/sod-yesharim-navigation.json').read_text())
    text = base/'text/axj.txt'; old_lines=[line for line in text.read_text().splitlines() if line]
    entries = [json.loads(line.split('\t',1)[1]) for line in old_lines if line]
    old = [e for e in entries if is_sy(e)]
    assert old, 'Published Sod Yesharim heading entries missing'
    kept = [line for line,e in zip(old_lines,entries) if not is_sy(e)]
    additions = [norm(e['t']+(' '+e['e'] if e.get('e') else ''))+'\t'+json.dumps(e,ensure_ascii=False,separators=(',',':')) for e in source]
    text.write_text('\n'.join(kept+additions)+'\n')
    changed=[str(text.relative_to(site))]
    for field in ['topic','passage']:
        before, after = grouped(old,field), grouped(source,field)
        for name in sorted(before.keys()|after.keys()):
            path=base/field/(name+'.json')
            rows=json.loads(path.read_text()) if path.exists() else []
            preserve=[e for e in rows if not is_sy(e)]
            result=preserve+after.get(name,[])
            assert [e for e in result if not is_sy(e)] == preserve
            path.parent.mkdir(exist_ok=True,parents=True);write(path,result);changed.append(str(path.relative_to(site)))
    glossary_path=base/'glossary.json';g=json.loads(glossary_path.read_text())
    old_topics=Counter(e.get('T') for e in old if e.get('T') is not None)
    new_topics=Counter(e.get('T') for e in source if e.get('T') is not None)
    for t in g['terms']:t['n']=t.get('n',0)+new_topics[t['id']]-old_topics[t['id']]
    before=Counter(r[1] for e in old for r in e['r'] if r[1]);after=Counter(r[1] for e in source for r in e['r'] if r[1])
    for ref in before.keys()|after.keys():g['passages'][ref]=g['passages'].get(ref,0)+after[ref]-before[ref]
    g['stats']['entries']+=len(source)-len(old)
    g['stats']['refs']+=sum(len(e['r']) for e in source)-sum(len(e['r']) for e in old)
    g['stats']['linked']+=sum(after.values())-sum(before.values())
    write(glossary_path,g);changed.append(str(glossary_path.relative_to(site)))
    assert len({e['id'] for e in source})==len(source)
    return {'oldHeadingEntries':len(old),'newHeadingEntries':len(source),'changed':changed}

if __name__=='__main__':
    import sys
    print(json.dumps(merge(Path(sys.argv[1]))))
