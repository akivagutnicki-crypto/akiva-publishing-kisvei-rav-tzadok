import json,sys
# usage: addtext.py <evidence.json> <n> <ref> <hebrew text file>
ev=json.load(open(sys.argv[1])); n=int(sys.argv[2]); ref=sys.argv[3]; he=open(sys.argv[4]).read()
for e in ev:
    if e['n']==n:
        e['texts']=[t for t in e['texts'] if t['ref']!=ref]+[{'ref':ref,'he':he,'en':''}]
json.dump(ev,open(sys.argv[1],'w'),ensure_ascii=False)
