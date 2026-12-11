import sys,re
sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc,q
D=Doc(sys.argv[1]); n=0; first={}; c=0
for p in D.P:
    for fr in p.iter(q('footnoteReference')):
        n+=1; f=D.note(fr.get(q('id'))); body=''.join(f.itertext()).strip()
        if len(body)<60 or body.startswith(('See note','Parallels')): continue
        if body in first:
            runs=[r for r in f.iter(q('r')) if r.find(q('t')) is not None]
            lab=next((''.join(t.text for t in r.findall(q('t'))) for r in runs if r.find(q('rPr')+'/'+q('b')) is not None),'')
            lab=lab.strip() or body.split('—')[0].strip()+' —'
            if not lab.endswith('—'): lab=lab.rstrip(':')+' —'
            D.fill(f,[(lab+' ',True),('See note %d.'%first[body],False)]); c+=1
        else: first[body]=n
D.save(sys.argv[2]); print('see-note',c,'of',n)
