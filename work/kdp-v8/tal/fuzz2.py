# detection only: OCR-tolerant search for the note's quoted words on the cited amud, with a control region elsewhere in the masechta
import json,re,collections
from rapidfuzz import fuzz
exec(open('rank.py').read().split('out=[]')[0])
BAD=re.compile(r'(?:זכרונם|לברכה|עמוד|כמו|שכתוב|שאמרו|ואמרו|וכמו|כמש|בפרק|פרק|מסכת|תהלים|משלי|בראשית|שמות|ויקרא|במדבר|דברים|ישעיה|ירמיה|יחזקאל|^\d|ברכות|שבת|עירובין|ערובין|פסחים|יומא|סוכה|סכה|מגילה|מגלה|יבמות|כתובות|נדרים|סוטה|גיטין|גטין|קידושין|קדושין|בבא|סנהדרין|מכות|זרה|חולין|חלין|נדה|מנחות|זבחים|ערכין|בכורות|תענית|חגיגה|נזיר|השנה|ביצה|קטן|מציעא|בתרא|קמא|כולי|וכולי|וגומר|עיין|עין)')
def wins(r):
    pre=r['pre'].split()[-12:]; post=r['post'].split()[:16]
    out=[]
    for seq in (pre,post):
        for i in range(len(seq)-3):
            w=seq[i:i+4]
            if any(BAD.fullmatch(re.sub('[^א-ת]','',t)) or re.fullmatch(r'[א-ת]{1,3}[׳״][א-ת]?',t) for t in w): continue
            q=N(''.join(w))
            if len(q)>=12: out.append(q)
    return list(dict.fromkeys(out))
def best(W,P,rng):
    b=(0,None,None)
    for q in W:
        for i in rng:
            s=fuzz.partial_ratio(q,P[i])
            if s>b[0]: b=(s,i,q)
    return b
out=[]
for r in R:
    k=r['key']; o=OFF.get(k); P=pages(k); W=wins(r)
    if o is None or not W: out.append(dict(r,st='manual' if o is None else 'noquote')); continue
    lo=base(r['daf'],r['amud'])+o-2; hi=base(r['daf2'],r['amud2'])+o
    rng=range(max(0,lo),min(len(P),hi+1))
    c=best(W,P,rng)
    ctl=best(W,P,range(max(0,lo+40),min(len(P),hi+41))) if hi+41<len(P) else best(W,P,range(max(0,lo-40),max(0,hi-39)))
    st='confirmed' if c[0]>=88 and c[0]-ctl[0]>=8 else 'probable' if c[0]>=80 and c[0]>ctl[0] else 'check'
    out.append(dict(r,st=st,score=c[0],ctl=ctl[0],page=(c[1]+1 if c[1] is not None else None),q=c[2],nw=len(W)))
json.dump(out,open('kh_fuzz2.json','w'),ensure_ascii=False)
print(collections.Counter(x['st'] for x in out))
