#!/usr/bin/env python3
"""Add the authorized newsletter and essay to the complete current Reader publication."""
import importlib.util,json,os,re,shutil,sys,tarfile,time
from pathlib import Path,PurePosixPath
from html import escape

spec=importlib.util.spec_from_file_location('preserved',Path(__file__).with_name('sefer-studio-release.py'))
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
ROOT=Path('.weekly-vayeishev-site')
META=Path('weekly-vayeishev-publication.json')
STATE=Path('weekly-vayeishev-baseline.json')
REPORT=Path('weekly-vayeishev-verification.json')
MANIFEST=Path('incoming/weekly-vayeishev-5787/manifest.json')
SLUG='the-fly-the-frogs-and-the-flame'
MARK='weekly-vayeishev-5787-20261201'
GUARDS=['index.html','library/index.html','library/sw.js','library/data/catalog.json','library/blog/index.html']

def manifest():return json.loads(MANIFEST.read_text())
def allowed():
 return {'library/index.html','library/sw.js','library/blog/index.html','library/blog-data.json'}|{x['path'] for x in manifest()['files']}
def guard():
 state=json.loads(STATE.read_text())
 assert base.latest_publication()['artifactId']==state['publication']['artifactId'],'A newer live edition needs to be preserved; rerun against that publication'
 for name in GUARDS:assert base.live_digest(name)==state['files'][name],'Live edition changed: '+name
 print('The current complete Reader publication still matches the preserved baseline.',flush=True)
def metadata():
 state={'publication':base.latest_publication(),'sourceCommit':os.environ['GITHUB_SHA']}
 base.write_json(META,state)
 with open(os.environ['GITHUB_OUTPUT'],'a') as out:out.write(f"run={state['publication']['runId']}\nartifact={state['publication']['artifactId']}\n")
 print(json.dumps(state['publication']),flush=True)
def restore(archive):
 assert not ROOT.exists(),'Staging folder already exists'
 with tarfile.open(archive,'r:') as bundle:
  for member in bundle.getmembers():
   p=PurePosixPath(member.name)
   assert not p.is_absolute() and '..' not in p.parts and '\\' not in member.name
   assert member.isdir() or member.isfile(),'Archive links or special files forbidden'
  ROOT.mkdir();bundle.extractall(ROOT,filter='data')
 state=json.loads(META.read_text());state['files']=base.inventory(ROOT)
 assert all(name in state['files'] for name in GUARDS),'Incomplete Reader publication'
 base.write_json(STATE,state);guard()
def patch(root):
 reader=root/'library/index.html';s=reader.read_text()
 teaser='''<section class="weekly-vayeishev-feature" aria-label="Vayeishev newsletter and essay"><div class="eyebrow">New · Parshas Vayeishev 5787</div><h2>The Fly, the Frogs, and the Flame</h2><p>What is decreed, what is chosen, and the light that comes out of the dark.</p><div class="weekly-vayeishev-links"><a class="btn primary" href="blog/the-fly-the-frogs-and-the-flame/">Read the essay →</a><a class="btn" href="blog/the-fly-the-frogs-and-the-flame/newsletter/">Read the newsletter →</a></div></section>'''
 if 'class="weekly-vayeishev-feature"' not in s:
  anchor='<div class="download-callout">';assert s.count(anchor)==1,'Unknown Reader home layout'
  s=s.replace(anchor,teaser+'\n      '+anchor,1)
  sidebar='<h3 id="vayeishev-weekly">New · Parshas Vayeishev</h3><p><strong>The Fly, the Frogs, and the Flame</strong><br>By Akiva Gutnicki · An illustrated essay and the complete weekly newsletter</p><a class="link" href="blog/the-fly-the-frogs-and-the-flame/">Read the essay →</a><a class="link" href="blog/the-fly-the-frogs-and-the-flame/newsletter/">Read the newsletter →</a>'
  anchor='<section class="library-weekly">';assert s.count(anchor)==1,'Unknown weekly sidebar'
  s=s.replace(anchor,anchor+sidebar,1)
 if 'id="weekly-vayeishev-style"' not in s:
  assert s.count('</head>')==1
  s=s.replace('</head>','<style id="weekly-vayeishev-style">.weekly-vayeishev-feature{padding:24px;margin:24px 0;background:var(--panel);border:1px solid var(--line);border-radius:8px}.weekly-vayeishev-feature h2{font:500 1.7rem/1.2 var(--en);margin:9px 0}.weekly-vayeishev-feature p{color:var(--muted);line-height:1.6}.weekly-vayeishev-links{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}</style>\n</head>',1)
 reader.write_text(s)
 index=root/'library/blog/index.html';s=index.read_text()
 if 'id="vayeishev-feature-title"' not in s:
  anchor='<main class="index-layout"><div>';assert s.count(anchor)==1,'Unknown Weekly Torah archive layout'
  card='''<article class="card" aria-labelledby="vayeishev-feature-title"><div class="eyebrow">December 1, 2026 · Parshas Vayeishev 5787</div><h2 id="vayeishev-feature-title"><a style="text-decoration:none" href="the-fly-the-frogs-and-the-flame/">The Fly, the Frogs, and the Flame</a></h2><p class="subtitle" style="margin:0 0 15px;text-align:left">What is decreed, what is chosen, and the light that comes out of the dark</p><a href="the-fly-the-frogs-and-the-flame/"><img src="the-fly-the-frogs-and-the-flame/oil-flame.png" width="2172" height="724" alt="A single oil flame beside an open sefer" style="display:block;width:100%;height:auto;margin:0 0 18px"></a><p>Rav Tzadok on what is decreed and what is ours to choose, with teachings from Beis Yaakov and Imrei Emes, halacha, and stories. By Akiva Gutnicki.</p><div class="actions" style="justify-content:flex-start"><a class="btn" href="the-fly-the-frogs-and-the-flame/">Read the essay →</a><a class="btn secondary" href="the-fly-the-frogs-and-the-flame/newsletter/">Read the newsletter →</a><a class="btn secondary" href="pdfs/the-fly-the-frogs-and-the-flame-vayeishev.pdf" download>Essay PDF ↓</a><a class="btn secondary" href="pdfs/the-fly-the-frogs-and-the-flame-vayeishev-newsletter.pdf" download>Newsletter PDF ↓</a></div></article>'''
  s=s.replace(anchor,anchor+card,1)
 index.write_text(s)
 data=root/'library/blog-data.json'
 if data.exists():
  j=json.loads(data.read_text());newposts=manifest()['posts'];ids={p['id'] for p in newposts}
  j['posts']=newposts+[p for p in j['posts'] if p.get('id') not in ids];j['updatedAt']='2026-12-01T20:00:00-05:00'
  data.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
 else:raise AssertionError('Missing existing blog catalog')
 sw=root/'library/sw.js';s=sw.read_text()
 if MARK not in s:
  assert s.count('const SHELL = `')==1;s=s.replace('const SHELL = `','const SHELL = `'+MARK+'-',1)
  assert s.count('const SHELL_FILES = [')==1
  entries=[f'./blog/{SLUG}/',f'./blog/{SLUG}/newsletter/',f'./blog/{SLUG}/oil-flame.png']
  s=s.replace('const SHELL_FILES = [','const SHELL_FILES = [\n  '+', '.join(json.dumps(x) for x in entries)+',',1)
 sw.write_text(s)
def apply():
 for item in manifest()['files']:
  source=Path('dist')/item['path'];dest=ROOT/item['path']
  assert source.is_file() and base.digest(source)==item['sha256'] and source.stat().st_size==item['bytes'],'Source artifact changed: '+item['path']
  assert not dest.exists(),'The article already exists; review that edition before replacing it: '+item['path']
  dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
 patch(ROOT)
def verify():
 before=json.loads(STATE.read_text())['files'];after=base.inventory(ROOT)
 assert before.keys()<=after.keys(),'Existing publication files removed'
 changed={p for p,v in after.items() if before.get(p)!=v}
 assert changed<=allowed(),'Unrelated files changed: '+str(changed-allowed())
 for item in manifest()['files']:assert after[item['path']]==item['sha256']
 for tail,notes in [('',19),('newsletter/',32)]:
  s=(ROOT/'library/blog'/SLUG/tail/'index.html').read_text()
  assert len(re.findall(r'<p id="source-\d+">',s))==notes,'Missing source notes'
  assert len(re.findall(r'id="citation-\d+"',s))==notes,'Missing citations'
  assert '<main id="article">' in s and 'A single oil flame beside an open sefer' in s
  for url in re.findall(r'(?:href|src)="([^"#]+)"',s):
   if re.match(r'^(https?:|mailto:)',url):continue
   clean=url.split('#',1)[0];target=(ROOT/'library/blog'/SLUG/tail/clean).resolve()
   assert ROOT.resolve()==target or ROOT.resolve() in target.parents,'Link left publication root'
   assert target.exists(),'Broken article link: '+url
 base.write_json(REPORT,{'changed':sorted(changed),'preservedFiles':len(before)-len(changed&before.keys()),'removed':[],'expected':{p:after[p] for p in sorted(changed)}})
 print(f'Preserved {len(before)} existing files; added or updated only {len(changed)} authorized paths.',flush=True)
def published():
 report=json.loads(REPORT.read_text());state=json.loads(STATE.read_text())
 expected=report['expected']|{p:state['files'][p] for p in GUARDS if p not in report['expected']}
 for attempt in range(12):
  try:
   actual={p:base.live_digest(p) for p in expected}
   assert actual==expected,'Public CDN is still refreshing'
   base.write_json('weekly-vayeishev-live-verification.json',{'verified':True,'files':actual,'notes':{'essay':19,'newsletter':32}})
   print('Live newsletter, essay, four downloads, artwork, archive, Reader and preserved catalog verified.',flush=True);return
  except Exception as error:
   print(f'Live check {attempt+1}: {error}',flush=True)
   if attempt==11:raise
   time.sleep(10)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='metadata':metadata()
 elif mode=='restore':restore(sys.argv[2])
 elif mode=='apply':apply()
 elif mode=='verify':verify()
 elif mode=='guard':guard()
 elif mode=='published':published()
 elif mode=='patch':patch(Path(sys.argv[2]))
 else:raise SystemExit('Unknown operation')
