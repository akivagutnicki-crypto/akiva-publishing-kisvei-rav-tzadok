import csv,glob,json,sys,re
B='/home/claude/akiva-publishing-kisvei-rav-tzadok/sources/akiva/'
d=json.load(open(B+'Ohr_Zarua_LaTzadik.json'))
S={s['key']:s for s in d['sections']}
rows=[]
H=next(csv.reader(open(B+'overlays/ohr-zarua-latzadik/notes-01.csv')))
for f in sorted(glob.glob(B+'overlays/ohr-zarua-latzadik/*.csv')):
    for r in csv.reader(open(f)):
        if r[0]=='Footnote_Number': continue
        rows.append(dict(zip(H,r)))
sec=sys.argv[1]
for r in rows:
    if not r['Section_Ref'].endswith(sec): continue
    it=int(r['Item_Number']); pi=int(r['Phrase_Index'])
    items=S[sec]['items']; item=next(x for x in items if x.get('n')==it)
    ph=item['p'][pi] if pi<len(item['p']) else ['?','?']
    tr=re.sub(r'\s*Context and connection.*','',r['English_Source_Translation_And_Context'])
    print('#%s|%d.%d|%s|%s'%(r['Footnote_Number'],it,pi,r['Primary_Source_Ref'],ph[1][:120]))
    print('    ',tr[:170])
