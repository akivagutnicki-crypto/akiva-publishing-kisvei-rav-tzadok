import sys,re;sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
d=Doc(sys.argv[1]); order=[r.get(W+'id') for r in d.doc.iter(W+'footnoteReference')]
txt={f.get(W+'id'):''.join(x.text or '' for x in f.iter(W+'t')).strip() for f in d.fns.findall(W+'footnote')}
bad=0;n=0
for i,fid in enumerate(order):
    t=txt[fid]
    for m in re.finditer(r'See note (\d+)',t):
        n+=1;k=int(m.group(1))
        lab=t.split('—')[0].strip()[:12]
        tg=txt[order[k-1]] if k<=len(order) else ''
        if k>i+1 or lab.split()[0][:5] not in tg[:80]:
            bad+=1; print('N%d'%(i+1),t[:70],'|| target N%d:'%k,tg[:70])
print('checked',n,'bad',bad)
