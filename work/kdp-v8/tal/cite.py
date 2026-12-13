# detection only: compare each Talmud note's daf with the daf Rav Tzadok writes beside the marker, and with the original edition note
import json,re,sys
sys.path.insert(0,'/tmp/claude-0/v8'); from fn import notes
ORIG=notes('/tmp/claude-0/v8/src/kometz-haminchah-with-sources.docx')
G=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400])); G.update({'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90})
H={'berachos':'ברכות','shabbos':'שבת','eruvin':'ערובין|עירובין','pesachim':'פסחים','rosh-hashanah':'ראש השנה','yoma':'יומא','sukkah':'סוכה|סכה','beitzah':'ביצה','taanis':'תענית','megillah':'מגילה|מגלה','moed-katan':'מועד קטן','chagigah':'חגיגה','yevamos':'יבמות','kesubos':'כתובות|כתבות','nedarim':'נדרים','nazir':'נזיר','sotah':'סוטה','gittin':'גיטין|גטין','kiddushin':'קידושין|קדושין','bava-kamma':'בבא קמא','bava-metzia':'בבא מציעא','bava-basra':'בבא בתרא','sanhedrin':'סנהדרין','makkos':'מכות','shevuos':'שבועות','avodah-zarah':'עבודה זרה','horayos':'הוריות','zevachim':'זבחים','menachos':'מנחות','chullin':'חולין|חלין','bechoros':'בכורות','arachin':'ערכין','temurah':'תמורה','kerisus':'כריתות','meilah':'מעילה','tamid':'תמיד','niddah':'נדה'}
R=json.load(open('kh_match.json'))
st={'agree':0,'nocite':0,'diff':0}
out=[]
for r in R:
    txt=(r['pre'][-60:]+' | '+r['post'][:60]).replace('"','').replace("'",'').replace('׳','').replace('״','')
    m=re.search('(?:'+H[r['key']]+r')\s*(?:דף\s*)?([א-ת]{1,3})\s*(?:עמוד\s*([אב])|([.:]))?',txt)
    o=re.findall(r'\b(\d+)([ab])\b', ORIG.get(r['id'],'')[:200])
    od=[int(a) for a,b in o]
    if m and m.group(1) not in ('פרק','שם'):
        d=sum(G.get(c,0) for c in m.group(1)); a=m.group(2) or m.group(3)
        if abs(d-r['daf'])<=1: st['agree']+=1; continue
        st['diff']+=1; out.append(('TEXT',r['id'],r['label'],'text says',m.group(0),'orig',od[:3]))
    else:
        st['nocite']+=1
        if od and r['daf'] not in od and r['daf']+1 not in od and r['daf']-1 not in od:
            out.append(('ORIG',r['id'],r['label'],'orig note',ORIG.get(r['id'],'')[:90]))
print(st); 
for x in out: print(*x)
