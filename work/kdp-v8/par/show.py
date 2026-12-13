# usage: show.py key start end  -> compact view of the best candidates per section
import json,re,sys
C=json.load(open('/tmp/claude-0/v8/par/cands2.json')); T=json.load(open('/tmp/claude-0/v8/par/text.json'))
key,a,b=sys.argv[1],int(sys.argv[2]),int(sys.argv[3])
def eng(t,n):
    parts=t.split('||'); e=parts[0] if re.search('[A-Za-z]{4}',parts[0]) else (parts[1] if len(parts)>1 else parts[0])
    return re.sub(r'\s+',' ',e)[:n]
secs=list(C[key].items())
def k(s):
    m=re.findall(r'\d+',s[0]); return [int(x) for x in m]
secs.sort(key=k)
for s,v in secs[a:b]:
    print('##',s,'|',eng(T[v['paras'][0]],85))
    for c in v['cands'][:3]:
        if c['final']<float(__import__('os').environ.get('MIN','0.78')): continue
        print('   %.2f %s ~%s | %s | %s'%(c['final'],c['sec'],c['cand'].split(':')[-1],'; '.join(c['shared'][:3]),eng(T[c['cand']],120)))
