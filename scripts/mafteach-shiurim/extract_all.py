import json,zipfile,re,urllib.parse,collections
L='/home/claude/akiva-publishing-kisvei-rav-tzadok/dist/library/'
I=json.load(open('/home/claude/mft2/all.json'))
def txt(x): return ''.join(re.findall(r'<w:t[^>]*>([^<]*)</w:t>',x))
def sref(u):
    if 'sefaria.org/' not in u: return None
    p=urllib.parse.unquote(u.split('sefaria.org/',1)[1].split('?')[0])
    m=re.match(r'(.+?)\.(\d+[ab]?(?:\.\d+)*(?:-\d+[ab]?(?:\.\d+)*)?)$',p)
    if not m: return p.replace('_',' ')
    t,a=m.groups(); parts=a.split('.')
    return t.replace('_',' ')+' '+parts[0]+(':'+':'.join(parts[1:]) if len(parts)>1 else '')
OUT=[]
for t in I:
    z=zipfile.ZipFile(t['local']); doc=z.read('word/document.xml').decode()
    paras=[]
    for p in re.findall(r'<w:p[ >].*?</w:p>',doc,re.S):
        s=txt(p).strip()
        if not s: continue
        st='heading' if (re.search(r'<w:outlineLvl w:val="[12]"',p) or re.search(r'<w:pStyle w:val="Heading[23]"',p)) else ''
        fns=re.findall(r'<w:footnoteReference w:id="(\d+)"',p)
        paras.append(dict(s=s,st=st,fn=fns))
    heads=[p['s'] for p in paras if p['st'].lower().startswith('heading') ]
    fnmap={}
    if 'word/footnotes.xml' in z.namelist():
        fx=z.read('word/footnotes.xml').decode()
        rels=dict(re.findall(r'Id="([^"]+)"[^>]*Target="([^"]+)"',z.read('word/_rels/footnotes.xml.rels').decode())) if 'word/_rels/footnotes.xml.rels' in z.namelist() else {}
        for fid,body in re.findall(r'<w:footnote [^>]*w:id="(\d+)"[^>]*>(.*?)</w:footnote>',fx,re.S):
            urls=[rels.get(r) for r in re.findall(r'r:id="([^"]+)"',body)]
            fnmap[fid]=dict(text=txt(body).strip(),refs=[x for x in (sref(u) for u in urls if u) if x])
    # footnote -> nearest heading context
    cur=None; notes=[]
    for i,p in enumerate(paras):
        if p['st'].lower().startswith('heading'): cur=p['s']
        for f in p['fn']:
            if f in fnmap and fnmap[f]['refs']: notes.append(dict(head=cur,para=i,**fnmap[f]))
    OUT.append(dict(id=t['id'],title=t['title'],speaker=t['speaker'],series=t['series'],heads=heads,notes=notes,nparas=len(paras)))
json.dump(OUT,open('/home/claude/mft2/extract_all.json','w'),ensure_ascii=False)
print(len(OUT),sum(len(o['heads']) for o in OUT),sum(len(o['notes']) for o in OUT))
print(collections.Counter(p for o in OUT[:3] for p in [1]))
print(OUT[0]['heads'][:6]); print(OUT[0]['notes'][:2])
