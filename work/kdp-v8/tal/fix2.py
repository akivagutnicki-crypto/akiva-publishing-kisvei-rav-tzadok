# hand-written replacements after checking the plain Bavli text, Otzaria and the Kisvei library
import re,glob
R={
 304:  "[('Mei HaShiloach I, Bereishis 6.', 'Recorded as a teaching of the Izhbitzer: the verse alludes to four trees.')],   # was Berachos 5a",
 819:  "[('Niddah 45b; Pesachim 49b.', '“He built”: woman was given extra understanding; one who studied and left is worse than all.')],   # was Eruvin 45b",
 959:  "[('Bava Basra 15b.', 'A generation that judged its judges.')],",
 1152: "[('Sotah 14a.', 'Why did Moshe long to enter the Land? To fulfill the mitzvos that depend on it.')],",
 1159: "[('Gittin 83a.', 'Then one should not marry his brother’s daughter, lest he die childless.')],   # was Yevamos 22b",
 1202: "[('Bereishis Rabbah 1:1.', 'A king builds through an architect, and the architect looks at his plans.')],   # was Yoma 39a",
 1262: "None,   # no source: Rav Tzadok writes “as is known”",
 1972: "[('Sotah 5a.', '“I am with the crushed” or “the crushed is with Me”: Rav Tzadok explains it elsewhere.')],   # was Sotah 33a",
 1980: "[('Avodah Zarah 35b–36a.', 'A decree whose prohibition has spread through Israel.')],",
 734:  "[('Abarbanel, Introduction to Yehoshua.', '“Until this day” shows the words were written long after the events.')],",
}
done=set()
for f in sorted(glob.glob('/tmp/claude-0/v8/specs/kh/k*.py')):
    L=open(f).read().split('\n')
    for i,l in enumerate(L):
        m=re.match(r'\s*(\d+):\s',l)
        if m and int(m.group(1)) in R: k=int(m.group(1)); L[i]=' %d: %s'%(k,R[k]); done.add(k)
    open(f,'w').write('\n'.join(L))
print('missing',set(R)-done)
