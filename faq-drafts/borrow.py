import json,sys
# usage: borrow.py <evidence.json> <to_n> <ref> : copy an opened passage already in the evidence of another question
ev=json.load(open(sys.argv[1])); to=int(sys.argv[2]); ref=sys.argv[3]
src=next((t for e in ev for t in e['texts'] if t['ref']==ref),None)
assert src, 'not opened anywhere: '+ref
for e in ev:
    if e['n']==to and all(t['ref']!=ref for t in e['texts']): e['texts'].append(src)
json.dump(ev,open(sys.argv[1],'w'),ensure_ascii=False)
