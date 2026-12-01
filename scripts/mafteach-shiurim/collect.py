# Every shiur transcript the reader carries: the new series (shiurim-transcripts.json) and the earlier sets
# (the live Audio catalog exported to the live-audio-export branch), with the local path of each Word file.
import json,os,re,glob
R='/home/claude/akiva-publishing-kisvei-rav-tzadok/dist/library/'
X='/home/claude/live-audio-export/library/'
ALL={}
for t in json.load(open(R+'audio/shiurim-transcripts.json')):
    ALL[t['id']]=dict(t,local=R+t['docx'])
cat=json.load(open(X+'audio/catalog.json')) if os.path.exists(X+'audio/catalog.json') else {'tracks':[]}
for t in cat.get('tracks',[]):
    d=t.get('docx')
    if not d or t['id'] in ALL: continue
    loc=next((p for p in (R+d, X+d) if os.path.exists(p)),None)
    if not loc: continue
    ALL[t['id']]=dict(id=t['id'],title=t.get('title',''),speaker=t.get('speaker',''),series=t.get('series',''),pdf=t.get('pdf'),docx=d,audio=t.get('audio'),description=t.get('description',''),local=loc)
json.dump(list(ALL.values()),open('all.json','w'),ensure_ascii=False)
import collections; print(len(ALL)); print(collections.Counter(v['speaker'] for v in ALL.values()))
