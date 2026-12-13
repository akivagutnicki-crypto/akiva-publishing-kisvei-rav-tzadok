# detect: bunched footnote refs (two+ refs with no text between), refs anchored in English runs, notes containing Hebrew, empty notes
import sys,zipfile,re,json
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
HEB=re.compile('[א-ת]'); LAT=re.compile('[A-Za-z]')
def scan(f):
    z=zipfile.ZipFile(f); d=etree.fromstring(z.read('word/document.xml'))
    fn={n.get(W+'id'):''.join(t.text or '' for t in n.iter(W+'t')).strip() for n in etree.fromstring(z.read('word/footnotes.xml')).findall(W+'footnote')}
    bunch=0; eng=0; heb=0; groups=[]; refs=0
    for p in d.iter(W+'p'):
        runs=list(p.iter(W+'r')); prev_ref=False; cur=[]
        for k,r in enumerate(runs):
            fr=r.find(W+'footnoteReference')
            if fr is not None:
                refs+=1
                cur.append(fr.get(W+'id'))
                # anchor language: text of the preceding text run
                j=k-1; t=''
                while j>=0 and not t.strip():
                    t=''.join(x.text or '' for x in runs[j].iter(W+'t')); j-=1
                tail=t.strip()[-15:]
                if LAT.search(tail) and not HEB.search(tail): eng+=1
                else: heb+=1
            else:
                txt=''.join(x.text or '' for x in r.iter(W+'t'))
                if txt.strip(' ‎‏‪‫‬—-'):
                    if len(cur)>1: groups.append(cur)
                    cur=[]
        if len(cur)>1: groups.append(cur)
    notes=[v for k,v in fn.items() if k not in('-1','0')]
    return dict(file=f.split('/')[-1],refs=refs,notes=len(notes),bunched_groups=len(groups),bunched_notes=sum(len(g) for g in groups),
                max_bunch=max([len(g) for g in groups] or [0]),anchored_english=eng,anchored_hebrew=heb,
                notes_with_hebrew=sum(1 for v in notes if HEB.search(v)),empty=sum(1 for v in notes if not v.strip()))
for f in sys.argv[1:]: print(json.dumps(scan(f),ensure_ascii=False))
