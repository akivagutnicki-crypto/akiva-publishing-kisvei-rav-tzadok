import re, difflib, html
HEB = re.compile(r'[א-ת]')
FIN = str.maketrans('ךםןףץ', 'כמנפצ')
def norm(w):
    w = re.sub(r'[^א-ת]', '', w).translate(FIN)
    return w.replace('ו', '').replace('י', '') or w
def plain(s):
    return html.unescape(re.sub(r'<[^>]*>', '', str(s)))
def words_with_ends(text):
    out = []
    for m in re.finditer(r'\S+', text):
        if HEB.search(m.group(0)):
            n = norm(m.group(0))
            if n: out.append((n, m.end()))
    return out
def align(dseq, lseq):
    """dseq, lseq: lists of normalized words. Returns dict docx_index -> lib_index for matched words."""
    sm = difflib.SequenceMatcher(None, dseq, lseq, autojunk=False)
    mp = {}
    for a, b, n in sm.get_matching_blocks():
        for k in range(n): mp[a + k] = b + k
    return mp, sm.ratio()
