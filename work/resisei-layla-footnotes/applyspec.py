import sys,re,importlib.util
sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
def order(d):
    return [r.get(W+'id') for r in d.doc.iter(W+'footnoteReference')]
def run(path,specfile):
    d=Doc(path)
    before=order(d); b_id={i+1:fid for i,fid in enumerate(before)}
    # record see-note targets by id before changes
    tgt={}
    for f in d.fns.findall(W+'footnote'):
        t=''.join(x.text or '' for x in f.iter(W+'t'))
        for m in re.finditer(r'See note (\d+)',t):
            tgt.setdefault(f.get(W+'id'),[]).append(b_id.get(int(m.group(1))))
    sp=importlib.util.spec_from_file_location('s',specfile);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
    for e in m.SPEC:
        if e[0]=='drop': d.detach(e[1])
    d.apply([e for e in m.SPEC if e[0]!='drop'])
    after=order(d); a_num={fid:i+1 for i,fid in enumerate(after)}
    fixed=0
    for f in d.fns.findall(W+'footnote'):
        fid=f.get(W+'id')
        if fid not in tgt: continue
        ts=[x for x in f.iter(W+'t') if x.text and 'See note' in x.text]
        targets=iter(tgt[fid])
        for x in ts:
            def rep(mm):
                t=next(targets,None)
                return 'See note %d'%a_num[t] if t in a_num else mm.group(0)
            new=re.sub(r'See note (\d+)',rep,x.text)
            if new!=x.text: fixed+=1; x.text=new
    for f in d.fns.findall(W+'footnote'):
        for x in f.iter(W+'t'):
            if x.text and '{id:' in x.text:
                x.text=re.sub(r'\{id:(\d+)\}',lambda mm:str(a_num[mm.group(1)]),x.text)
    d.save(path); print('applied',specfile,'renumbered runs',fixed,'notes',len(after))
if __name__=='__main__': run(sys.argv[1],sys.argv[2])
