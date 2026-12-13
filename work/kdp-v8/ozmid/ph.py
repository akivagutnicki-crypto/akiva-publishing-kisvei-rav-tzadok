import json,sys
B='/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
d=json.load(open(B+'Ohr_Zarua_LaTzadik.json'))
S={s['key']:s for s in d['sections']}
sec=sys.argv[1]
for k in sys.argv[2:]:
    it,pi=map(int,k.split('.'))
    item=next(x for x in S[sec]['items'] if x.get('n')==it)
    print(k,'|',item['p'][pi][0],'|',item['p'][pi][1])
