import json, os, sys, glob
S = sys.argv[1]
for f in glob.glob(S + '/**/faq.json', recursive=True):
    d = json.load(open(f)); print(f, len(d))
    for x in (d[0], d[150], d[-1]): print(x['id'], x['q'][:90], len(x.get('shiurim', [])), 'shiurim')
    print('first-150 with shiurim:', sum(1 for x in d[:150] if x.get('shiurim')))
