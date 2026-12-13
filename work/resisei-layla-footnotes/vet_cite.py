# detection only: Hebrew citation just before the marker vs the work named at the head of the note
import json,re,sys
strip=lambda s:re.sub('[֑-ׇ״׳"\']','',s)
M={'ברכות':'Ber','שבת':'Shab','עירובין':'Eruv','ערובין':'Eruv','פסחים':'Pes','יומא':'Yoma','סוכה':'Suk','סכה':'Suk','ביצה':'Bei','ראש השנה':'Rosh','תענית':'Ta','מגילה':'Meg','מגלה':'Meg','מועד קטן':'Moed','חגיגה':'Chag','יבמות':'Yev','כתובות':'Ket','נדרים':'Ned','נזיר':'Naz','סוטה':'Sot','גיטין':'Git','קידושין':'Kid','קדושין':'Kid','בבא קמא':'Bava K','בבא מציעא':'Bava M','בבא בתרא':'Bava B','סנהדרין':'Sanh','מכות':'Mak','שבועות':'Shev','עבודה זרה':'Avodah','הוריות':'Hor','זבחים':'Zev','מנחות':'Men','חולין':'Chul','בכורות':'Bech','ערכין':'Arach','נדה':'Nid','אבות':'Av','בראשית רבה':'Ber','שמות רבה':'Shem','ויקרא רבה':'Vay','במדבר רבה':'Bam','דברים רבה':'Dev','שוחר טוב':'Midrash Teh','תהלים':'Ps','משלי':'Prov','ישעיה':'Isa','ירמיה':'Jer','זהר':'Zohar','תנחומא':'Tanch'}
for v in (1,2):
    for x in json.load(open(f'/tmp/claude-0/vp{v}.json')):
        m=re.search(r'\(([^()]*)\)\s*$',strip(x['pre']))
        if not m: continue
        c=m.group(1); hits=[e for h,e in M.items() if c.startswith(h) or c.startswith('ב'+h) or c.startswith('מסכת '+h)]
        if not hits: continue
        lead=x['note'][:60]
        if lead.startswith('Parallels') or 'See ' in lead[:5]: continue
        alt={'Ber':['Bera','Bere'],'Shab':['Shab'],'Kid':['Kid','Qid'],'Ps':['Ps','Tehil'],'Av':['Av','Pirkei'],'Suk':['Suk'],'Ta':['Ta'],'Sot':['Sot']}
        ok=any(lead.startswith(h) or any(lead.startswith(a) for a in alt.get(h,[])) or (' '+h) in lead[:40] for h in hits)
        if not ok: print(v,x['n'],x['id'],'(',c,')','::',lead)
