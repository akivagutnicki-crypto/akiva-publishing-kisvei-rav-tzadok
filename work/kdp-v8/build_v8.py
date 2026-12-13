"""Lay out a v8 KDP docx with Sefer Pro until stable (body on a right-hand page, exact contents), strip links.
usage: build_v8.py <config.py> <in.docx> <outdir>"""
import sys, os, re, shutil, subprocess, zipfile, importlib.util
sys.argv_ = sys.argv
cfg, src, od = sys.argv[1:4]; os.makedirs(od, exist_ok=True)
sp = importlib.util.spec_from_file_location('c', cfg); C = importlib.util.module_from_spec(sp); sp.loader.exec_module(C)
key = C.KEY
env = dict(os.environ, NODE_PATH=subprocess.run(['npm', 'root', '-g'], capture_output=True, text=True).stdout.strip())
def sh(*a, **k): return subprocess.run(list(a), capture_output=True, text=True, **k)
def pages(pdf): return int(re.search(r'Pages:\s+(\d+)', sh('pdfinfo', pdf).stdout).group(1))
def text(pdf, p): return sh('pdftotext', '-layout', '-f', str(p), '-l', str(p), pdf, '-').stdout
def body_start(pdf):
    for p in range(2, 20):
        L = [l.strip() for l in text(pdf, p).split('\n') if l.strip()]
        if L and L[-1] == '1': return p
sys.path.insert(0, '/tmp/claude-0/fix'); import build_book_helpers as H
cur = f'{od}/{key}_cur.docx'; shutil.copy(src, cur); pdf = f'{od}/{key}_cur.pdf'; bs = 5
for it in range(8):
    sh('python3', '/tmp/claude-0/v8/runheads_v8.py', cfg, cur, f'{od}/{key}_heads.json')
    r = sh('node', '/tmp/claude-0/fix/seferpro_pdf.js', cur, pdf, env=dict(env, RUNHEADS=f'{od}/{key}_heads.json', BODYSTART=str(bs)), timeout=1800)
    n = pages(pdf); b = body_start(pdf)
    print(f'pass {it}: {n} pages, body page 1 at {b}', (re.search(r'running heads: (\{.{0,80})', r.stdout) or [None, r.stderr[-200:]])[1], flush=True)
    if b and b % 2 == 0: H.edit(cur, H.toggle_front_blank); continue
    if b != bs: bs = b; continue
    r = sh('python3', '/tmp/claude-0/fix/toc_exact.py', cur, pdf, str(b), cur + '.toc')
    ch = int(re.search(r'(\d+) corrected', r.stdout).group(1)); print('  contents corrected', ch, r.stdout.strip().split('\n')[-1][:200], flush=True)
    if ch == 0: break
    shutil.move(cur + '.toc', cur)
import pikepdf
p = pikepdf.open(pdf)
for pg in p.pages:
    for k in ('/Annots', '/StructParents'):
        if k in pg: del pg[k]
for k in ('/Outlines', '/Names', '/OpenAction', '/StructTreeRoot', '/MarkInfo'):
    if k in p.Root: del p.Root[k]
p.save(f'{od}/{key}_final.pdf'); shutil.copy(cur, f'{od}/{key}_final.docx')
print('FINAL', key, len(p.pages), 'pages')
