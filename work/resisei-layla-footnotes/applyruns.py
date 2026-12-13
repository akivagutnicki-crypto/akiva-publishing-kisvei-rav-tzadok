# Applies a hand-written list of run-level text edits (exact old -> new) to a docx. Refuses if any old text is missing.
import zipfile,re,sys,shutil,importlib.util
from xml.sax.saxutils import escape
spec=importlib.util.spec_from_file_location('s',sys.argv[1]); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
files={'v1':'v1_work.docx','v2':'v2_work.docx'}
for key,fn in files.items():
    ed=[e for e in m.EDITS if e[0]==key]
    if not ed: continue
    z=zipfile.ZipFile(fn); x=z.read('word/document.xml').decode()
    pm=list(re.finditer(r'<w:p[ >].*?</w:p>',x,re.S))
    out=x; shift=0
    bypara={}
    for e in ed: bypara.setdefault(e[1],[]).append(e)
    pieces=[];last=0
    for i,pmatch in enumerate(pm):
        if i not in bypara: continue
        p=pmatch.group()
        tm=list(re.finditer(r'(<w:t[^>]*>)([^<]*)(</w:t>)',p))
        texts=[t.group(2) for t in tm]
        for _,_,ri,old,new in bypara[i]:
            o=escape(old,{'"':'&quot;'}) if old not in texts[ri] else old
            n=new if old in texts[ri] else escape(new,{'"':'&quot;'})
            assert texts[ri].count(o)==1, (key,i,ri,old,texts[ri])
            texts[ri]=texts[ri].replace(o,n)
        q=[];l=0
        for t,nt in zip(tm,texts):
            op=t.group(1)
            if (nt.startswith(' ') or nt.endswith(' ')) and 'xml:space' not in op: op=op.replace('<w:t','<w:t xml:space="preserve"',1)
            q.append(p[l:t.start()]+op+nt+t.group(3)); l=t.end()
        q.append(p[l:]); 
        pieces.append(x[last:pmatch.start()]); pieces.append(''.join(q)); last=pmatch.end()
    pieces.append(x[last:]); nx=''.join(pieces)
    tmp=fn+'.tmp'
    with zipfile.ZipFile(fn) as zin, zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as zo:
        for it in zin.infolist(): zo.writestr(it, nx.encode() if it.filename=='word/document.xml' else zin.read(it.filename))
    shutil.move(tmp,fn); print(key,'edits',len(ed))
