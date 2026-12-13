"""Running-head plan for a v8 KDP docx (built by tokdp.py): [heading text, label] in order.
Labels: "<Book>", "<Book> · <Part>", "<Book> · Os Gimmel", "<Book> · <Part> · Os Gimmel".
usage: runheads_v8.py <config.py> <docx> <out.json>"""
import sys, re, json, zipfile, importlib.util
sys.path.insert(0, '/tmp/claude-0/heads2')
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'; q = lambda t: '{%s}%s' % (W, t)
NIK = re.compile(r'[֑-ׇ]')
ONES = {'א':'Aleph','ב':'Beis','ג':'Gimmel','ד':'Daled','ה':'Hei','ו':'Vav','ז':'Zayin','ח':'Ches','ט':'Tes','י':'Yud','כ':'Kaf','ך':'Kaf','ל':'Lamed','מ':'Mem','ם':'Mem','נ':'Nun','ן':'Nun','ס':'Samech','ע':'Ayin','פ':'Pei','ף':'Pei','צ':'Tzadi','ץ':'Tzadi','ק':'Kuf','ר':'Reish','ש':'Shin','ת':'Tav'}
def name(letters): return '-'.join(ONES[c] for c in re.sub(r'[^א-ת]', '', NIK.sub('', letters)))
cfg, src, out = sys.argv[1:4]
sp = importlib.util.spec_from_file_location('c', cfg); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
root = etree.fromstring(zipfile.ZipFile(src).read('word/document.xml'))
ps = list(root.iter(q('p')))
st = [(p.find('.//' + q('pStyle')).get(q('val')) if p.find('.//' + q('pStyle')) is not None else '') for p in ps]
tx = [''.join(x.text or '' for x in p.iter(q('t'))).strip() for p in ps]
start = max(k for k in range(len(ps)) if st[k] == 'PubTOC') + 1
book = getattr(C, 'HEAD', C.ENG); part = ''; plan = []; noun = getattr(C, 'NOUN', 'Os')
for k in range(start, len(ps)):
    s, t = st[k], tx[k]
    if not t or s not in ('PubChapter', 'PubTopic'): continue
    plain = re.sub(r'[״׳"\']', '', NIK.sub('', t))
    m = re.search(r'מאמר\s+([א-ת]{1,4})', plain) or re.search(r'או?ת\s+([א-ת]{1,4})', plain) or re.search(r'סימן\s+([א-ת]{1,4})', plain) or re.search(r'\[([א-ת]{1,4})\]', plain)
    if s == 'PubChapter' and m:
        label = ' · '.join(x for x in (book, part, f'{noun} {name(m.group(1))}') if x)
    elif s == 'PubChapter' and k > start and st[k] == 'PubChapter' and t != C.ENG and not ps[k].find('.//' + q('pageBreakBefore')) is not None:
        part = t; label = f'{book} · {part}'
    elif s == 'PubChapter':
        if t != C.ENG and getattr(C, 'PARTS_ARE_BIG', False): part = t; label = f'{book} · {part}'
        else: label = book
    else:
        label = plan[-1][1] if plan else book
    plan.append([t, label])
json.dump(plan, open(out, 'w'), ensure_ascii=False, indent=0)
print(len(plan), 'marks', plan[:3], plan[-2:])
