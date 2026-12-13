# usage: g.py <masechta-hebrew> word [word...] -> amuds of the plain Bavli containing all the words (spelling-loose)
import sys,re,glob
G=dict(zip('אבגדהוזחטיכלמנסעפצקרשת',[1,2,3,4,5,6,7,8,9,10,20,30,40,50,60,70,80,90,100,200,300,400])); G.update({'ך':20,'ם':40,'ן':50,'ף':80,'ץ':90})
N=lambda s: re.sub(r'[^א-ת]','',re.sub('[ךםןףץ]',lambda m:'כמנפצ'['ךםןףץ'.index(m.group())],s)).replace('ו','').replace('י','')
f=glob.glob('/home/claude/sefaria/otz/OnYourWayToOtzaria/ספרים/גמרא/בבלי/*- '+sys.argv[1]+'.txt')[0]
A={};cur=None
for l in open(f):
    m=re.match(r'<h2>דף ([א-ת"\']+) - ([אב])</h2>',l.strip())
    if m: cur='%d%s'%(sum(G.get(c,0) for c in re.sub('[^א-ת]','',m.group(1))),'a' if m.group(2)=='א' else 'b'); A[cur]=''
    elif cur: A[cur]+=l
ws=[N(w) for w in sys.argv[2:]]  # each argument is a phrase
hits=[a for a,t in A.items() if all(w in N(t) for w in ws)]
print(' '.join(sys.argv[2:]),'->',hits[:12])
