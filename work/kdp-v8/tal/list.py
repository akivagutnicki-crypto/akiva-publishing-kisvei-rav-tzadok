# detection only: every kept KH note whose label cites a Bavli daf, with the Hebrew that follows (and precedes) its marker
import zipfile,re,json,glob,sys
from lxml import etree
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
NOTES={}
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/kh/k*.py')):
    g={}; exec(open(f).read(),g); NOTES.update(g['B'])
M={'Berachos':'berachos','Shabbos':'shabbos','Eruvin':'eruvin','Pesachim':'pesachim','Rosh Hashanah':'rosh-hashanah','Yoma':'yoma','Sukkah':'sukkah','Beitzah':'beitzah','Taanis':'taanis','Megillah':'megillah','Moed Katan':'moed-katan','Chagigah':'chagigah','Yevamos':'yevamos','Kesubos':'kesubos','Nedarim':'nedarim','Nazir':'nazir','Sotah':'sotah','Gittin':'gittin','Kiddushin':'kiddushin','Bava Kamma':'bava-kamma','Bava Metzia':'bava-metzia','Bava Basra':'bava-basra','Sanhedrin':'sanhedrin','Makkos':'makkos','Shevuos':'shevuos','Avodah Zarah':'avodah-zarah','Horayos':'horayos','Zevachim':'zevachim','Menachos':'menachos','Chullin':'chullin','Bechoros':'bechoros','Arachin':'arachin','Temurah':'temurah','Kerisos':'kerisus','Meilah':'meilah','Tamid':'tamid','Niddah':'niddah'}
src='/tmp/claude-0/v8/src/kometz-haminchah-with-sources.docx'
d=etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
ctx={}
for p in d.iter(W+'p'):
    parts=[]
    for r in p.iter(W+'r'):
        f=r.find(W+'footnoteReference')
        parts.append('[%s]'%f.get(W+'id') if f is not None else ''.join(t.text or '' for t in r.iter(W+'t')))
    s=re.sub(r'[֑-ׇ‎‏‪-‮]','',''.join(parts))
    for m in re.finditer(r'\[(\d+)\]',s):
        heb=lambda x:' '.join(re.findall(r'[א-ת"\'׳״]+',re.sub(r'\[\d+\]','',x)))
        ctx[int(m.group(1))]=(heb(s[max(0,m.start()-200):m.start()])[-80:],heb(s[m.end():m.end()+400])[:120])
out=[]
for k,v in NOTES.items():
    if not v: continue
    lab=v[0][0]
    for name,key in M.items():
        if lab.startswith('Tosafos') or lab.startswith('Rashi'): continue
        for mm in re.finditer(re.escape(name)+r' (\d+)([ab])(?:[–-](\d+)?([ab]))?',lab):
            out.append(dict(id=k,label=lab,body=v[0][1],key=key,daf=int(mm.group(1)),amud=mm.group(2),pre=ctx.get(k,('',''))[0],post=ctx.get(k,('',''))[1]))
json.dump(out,open('/tmp/claude-0/v8/tal/kh_tal.json','w'),ensure_ascii=False,indent=0)
import collections; c=collections.Counter(x['key'] for x in out); print(len(out),len(set(x['id'] for x in out)),c.most_common())
