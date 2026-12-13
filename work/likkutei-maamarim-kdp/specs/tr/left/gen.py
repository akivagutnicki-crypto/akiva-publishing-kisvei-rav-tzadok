# Applies hand-written (label, body) per group from R*.py to every occurrence of that group.
import json,runpy,glob,sys
G=json.load(open('/tmp/claude-0/left2G.json'))
R={}
for f in sorted(glob.glob('/home/claude/lm/specs/tr/left/L*.py')): R.update(runpy.run_path(f)['R'])
E={'I':[],'II':[]}
for n,val in R.items():
    if val is None: continue
    if val=='SPECIAL418':
        for v,i in G[n]['keys']: E[v].append(('fnpara_drop',i,G[n]['ps'][1]['t'][:70]))
        continue
    if val=='DROP':
        for v,i in G[n]['keys']:
            for p in G[n]['ps']: E[v].append(('fnpara_drop',i,p['t'][:70]))
        continue
    lab,body=val; g=G[n]
    for v,i in g['keys']:
        for j,p in enumerate(g['ps']):
            sw=p['t'][:70]
            if j==0: E[v].append(('fnpara_set',i,sw,lab,(': '+body) if lab else body))
            else: E[v].append(('fnpara_drop',i,sw))
for v in E:
    open('/home/claude/lm/specs/tr/%s_left.py'%v,'w').write('# generated from specs/tr/left/L*.py (hand-written texts)\nEDITS='+repr(E[v])+'\n')
    print(v,len(E[v]))
