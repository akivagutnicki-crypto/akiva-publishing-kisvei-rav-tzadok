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
