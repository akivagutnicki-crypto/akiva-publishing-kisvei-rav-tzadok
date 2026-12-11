import sys,re,zipfile
sys.path.insert(0,'/home/claude/rl')
from fixlib import Doc,q
from lxml import etree
src,dst,orig,lo,hi=sys.argv[1],sys.argv[2],sys.argv[3],int(sys.argv[4]),int(sys.argv[5])
O={f.get(q('id')):''.join(f.itertext()).strip() for f in etree.fromstring(zipfile.ZipFile(orig).read('word/footnotes.xml')).findall(q('footnote'))}
D=Doc(src); siman=0; n=0
for p in D.P:
    t=''.join(p.itertext()); m=re.match(r'RESISEI LAYLASIMAN (\d+)',t)
    if m: siman=int(m.group(1))
    if not lo<=siman<=hi: continue
    for fr in p.iter(q('footnoteReference')):
        fid=fr.get(q('id')); b=O.get(fid,'')
        mm=re.match(r'^([^—“"]{3,60}?) (“.*”)(.*)$',b,re.S)
        if mm and re.match(r'\s*(Rav Tzadok|This |The |Tzidkas|Takanas|After |He |It |In his|Pri Tzaddik)',mm.group(3)):
            D.fill(D.note(fid),[(mm.group(1).strip()+' — ',True),(mm.group(2)+' '+mm.group(3).strip(),False)]); n+=1
D.save(dst); print('tails restored',n)
