# Applies hand-written footnote text edits and spacing fixes. Refuses if any old text is missing or not unique.
#   ('fn', note_id, old, new)     replace exact text inside one footnote (may span runs)
#   ('space_after', note_id)      add a missing space right after a footnote marker in the body
import zipfile,sys,importlib.util
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';q=lambda t:'{%s}%s'%(W,t)
XS='{http://www.w3.org/XML/1998/namespace}space'
def run(path,specfile):
    sp=importlib.util.spec_from_file_location('s',specfile);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
    z=zipfile.ZipFile(path); files=[(i.filename,z.read(i.filename)) for i in z.infolist()]
    doc=etree.fromstring(z.read('word/document.xml')); fns=etree.fromstring(z.read('word/footnotes.xml'))
    N={f.get(q('id')):f for f in fns.findall(q('footnote'))}
    for e in m.EDITS:
        if e[0]=='fn':
            _,fid,old,new=e; f=N[str(fid)]
            ts=[t for t in f.iter(q('t'))]; full=''.join(t.text or '' for t in ts)
            assert full.count(old)==1,(fid,old,full.count(old))
            s=full.find(old); en=s+len(old); acc=0; first=None
            for t in ts:
                tx=t.text or ''; a,b=acc,acc+len(tx); acc=b
                if b<=s or a>=en: continue
                lo,hi=max(s,a)-a,min(en,b)-a
                if first is None: t.text=tx[:lo]+new+tx[hi:]; first=t
                else: t.text=tx[:lo]+tx[hi:]
                t.set(XS,'preserve')
        elif e[0] in ('fnpara_drop','fnpara_set'):
            f=N[str(e[1])]; ps=[p for p in f.findall(q('p')) if ''.join(t.text or '' for t in p.iter(q('t'))).strip().startswith(e[2])]
            assert len(ps)==1,(e[1],e[2],len(ps)); p=ps[0]
            if e[0]=='fnpara_drop':
                ref=[r for r in p.findall(q('r')) if r.find(q('footnoteRef')) is not None]
                nxt=p.getnext()
                assert nxt is not None or not ref
                for r in ref:
                    pPr=nxt.find(q('pPr')); idx=1 if pPr is not None else 0
                    nxt.insert(idx,r)
                    t0=[t for t in nxt.iter(q('t'))]
                f.remove(p)
            else:
                # e = ('fnpara_set', id, startswith, label, body): first bold text -> label, first plain text after it -> body, rest cleared
                runs=[r for r in p.iter(q('r')) if r.find(q('t')) is not None and r.find(q('footnoteRef')) is None]
                isb=lambda r:(r.find(q('rPr')+'/'+q('b')) is not None and r.find(q('rPr')+'/'+q('b')).get(q('val'),'1') not in ('0','false'))
                for r in runs:
                    for x in r.findall(q('t'))[1:]: r.remove(x)
                    r.find(q('t')).set(XS,'preserve')
                if e[3] is not None and any(isb(r) and (r.find(q('t')).text or '').strip() for r in runs):
                    state=0
                    for r in runs:
                        t=r.find(q('t')); tx=t.text or ''
                        if state==0 and isb(r) and tx.strip(): t.text=e[3]; state=1
                        elif state==0: pass
                        elif state==1 and not isb(r): t.text=e[4]; state=2
                        else: t.text=''
                    if state==1:
                        nr=__import__('copy').deepcopy([r for r in runs if isb(r)][0]); b=nr.find(q('rPr')+'/'+q('b')); b.getparent().remove(b)
                        nr.find(q('t')).text=e[4]; [r for r in runs if isb(r)][0].addnext(nr)
                else:
                    lead=[r for r in runs if (r.find(q('t')).text or '').strip()]
                    first=lead[0]
                    for r in runs:
                        if r is first:
                            r.find(q('t')).text=(' ' if r.find(q('t')).text.startswith(' ') else '')+(e[3] or '')+e[4]
                            b=r.find(q('rPr')+'/'+q('b'))
                            if e[3] is None and b is not None: b.getparent().remove(b)
                        elif r in lead: r.find(q('t')).text=''
        elif e[0]=='space_after':
            fr=[x for x in doc.iter(q('footnoteReference')) if x.get(q('id'))==str(e[1])][0]
            r=fr.getparent(); nxt=r.getnext()
            while nxt is not None and nxt.find(q('t')) is None: nxt=nxt.getnext()
            t=nxt.find(q('t')); assert not t.text.startswith(' '); t.text=' '+t.text; t.set(XS,'preserve')
    zo=zipfile.ZipFile(path+'.tmp','w',zipfile.ZIP_DEFLATED)
    for n,dd in files:
        if n=='word/document.xml': dd=etree.tostring(doc,xml_declaration=True,encoding='UTF-8',standalone=True)
        if n=='word/footnotes.xml': dd=etree.tostring(fns,xml_declaration=True,encoding='UTF-8',standalone=True)
        zo.writestr(n,dd)
    zo.close(); import shutil; shutil.move(path+'.tmp',path); print('applied',len(m.EDITS))
if __name__=='__main__': run(sys.argv[1],sys.argv[2])
