import json,re
A={a['id']:a for a in json.load(open('all.json'))}
C={t['id']:t for t in json.load(open('/home/claude/live-audio-export/library/audio/catalog.json'))['tracks']}
new={t['id'] for t in json.load(open('/home/claude/akiva-publishing-kisvei-rav-tzadok/dist/library/audio/shiurim-transcripts.json'))}
R=json.load(open('/home/claude/verify/para_all.json')); REFS=set(json.load(open('refs.json')))
PT={'Kedushas HaShabbos':'Sefer Kedushat Shabbat','Matos':'Matot','Vaeschanan':'Vaetchanan',"Re'eh":"Re'eh",'Korach':'Korach','Devarim':'Devarim','Rosh Hashanah':'Rosh Hashanah'}
def ok(r):
    if r in REFS: return True
    r=re.sub(r':\d+$','',r); sec=re.sub(r' \d+$','',r)
    return r in REFS or sec in REFS or r.startswith('Mei HaShiloach, Volume')
def nums(s): 
    out=[]
    for a,b in re.findall(r'(\d+)(?:\s*[–-]\s*(\d+))?',s): out+= list(range(int(a),int(b)+1)) if b else [int(a)]
    return out
P={};how={};bad=[]
for i,a in A.items():
    if i in new or 'Zakutinsky' in a['speaker']: continue
    t=C[i]; d=t['description'].split(' · ')[0]; L=[s['ref'] for s in t.get('sources',[])]
    m=re.search(r'Tzidkas HaTzaddik,? (?:os )?([\d,–\- and]+)$',d)
    if m: L+=['Tzidkat HaTzadik %d'%n for n in nums(m.group(1))]
    m=re.search(r'Pri Tzaddik, ([A-Za-z\' ]+?),? (?:os )?([\d,–\- and]+)$',d)
    if m: L+=['Peri Tzadik, %s %d'%(PT.get(m.group(1),m.group(1)),n) for n in nums(m.group(2))]
    m=re.search(r'Resisei Layla (\d+)',d)
    if m: L.append('Resisei Layla '+m.group(1))
    src='stated'
    if not L:
        src='matched'
        for ref,k,cov,ab in R.get(i,[]):
            if (cov>=0.6 or (cov>=0.45 and ab>=150)) and ref not in L: L.append(ref)
    for r in L:
        if not ok(r): bad.append((i,r))
    P[i]=[r for r in dict.fromkeys(L) if ok(r)]; how[i]=src
json.dump(dict(P=P,how=how),open('passages.json','w'),ensure_ascii=False)
import collections
c=collections.defaultdict(lambda:[0,0,0])
for i in P: s=A[i]['speaker']; c[s][0]+=1; c[s][1]+=bool(P[i]); c[s][2]+=len(P[i])
for k,v in c.items(): print(k,v)
print('bad',bad[:10],len(bad))
