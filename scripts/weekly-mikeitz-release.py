#!/usr/bin/env python3
"""Add the Mikeitz essay "The Rebbe Saw Something I Couldn't" to the complete current Reader publication."""
import importlib.util,json,os,re,shutil,sys,tarfile,time
from pathlib import Path,PurePosixPath
from html import escape

spec=importlib.util.spec_from_file_location('preserved',Path(__file__).with_name('sefer-studio-release.py'))
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
ROOT=Path('.weekly-mikeitz-site')
META=Path('weekly-mikeitz-publication.json')
STATE=Path('weekly-mikeitz-baseline.json')
REPORT=Path('weekly-mikeitz-verification.json')
MANIFEST=Path('incoming/weekly-mikeitz-5787/manifest.json')
SLUG='the-rebbe-saw-something-i-couldnt'
MARK='weekly-mikeitz-5787-20261209'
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
 teaser='''<section class="weekly-mikeitz-feature" aria-label="Parshas Mikeitz essay"><div class="eyebrow">New · Parshas Mikeitz 5787</div><h2>The Rebbe Saw Something I Couldn't</h2><p>A caterer stormed out on Motzei Shabbos. A Rav who never met me saw my future. Parshas Mikeitz and the secret of the imagination.</p><div class="weekly-mikeitz-links"><a class="btn primary" href="blog/the-rebbe-saw-something-i-couldnt/">Read the essay →</a></div></section>'''
 if 'class="weekly-mikeitz-feature"' not in s:
  for anchor in ['<section class="weekly-chanukah-feature"','<section class="weekly-vayeishev-feature"','<div class="download-callout">']:
   if s.count(anchor)==1:break
  assert s.count(anchor)==1,'Unknown Reader home layout'
  s=s.replace(anchor,teaser+'\n      '+anchor,1)
  sidebar='<h3 id="mikeitz-weekly">New · Mikeitz</h3><p><strong>The Rebbe Saw Something I Couldn&#39;t</strong><br>By Akiva Gutnicki · Parshas Mikeitz and the secret of the imagination</p><a class="link" href="blog/the-rebbe-saw-something-i-couldnt/">Read the essay →</a>'
  anchor='<section class="library-weekly">';assert s.count(anchor)==1,'Unknown weekly sidebar'
  s=s.replace(anchor,anchor+sidebar,1)
 if 'id="weekly-mikeitz-style"' not in s:
  assert s.count('</head>')==1
  s=s.replace('</head>','<style id="weekly-mikeitz-style">.weekly-mikeitz-feature{padding:24px;margin:24px 0;background:var(--panel);border:1px solid var(--line);border-radius:8px}.weekly-mikeitz-feature h2{font:500 1.7rem/1.2 var(--en);margin:9px 0}.weekly-mikeitz-feature p{color:var(--muted);line-height:1.6}.weekly-mikeitz-links{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}</style>\n</head>',1)
 reader.write_text(s)
 index=root/'library/blog/index.html';s=index.read_text()
 if 'id="mikeitz-feature-title"' not in s:
  anchor='<main class="index-layout"><div>';assert s.count(anchor)==1,'Unknown Weekly Torah archive layout'
  card='''<article class="card" aria-labelledby="mikeitz-feature-title"><div class="eyebrow">December 9, 2026 · Parshas Mikeitz 5787</div><h2 id="mikeitz-feature-title"><a style="text-decoration:none" href="the-rebbe-saw-something-i-couldnt/">The Rebbe Saw Something I Couldn't</a></h2><p class="subtitle" style="margin:0 0 15px;text-align:left">A caterer stormed out on Motzei Shabbos. A Rav who never met me saw my future. Parshas Mikeitz and the secret of the imagination</p><a href="the-rebbe-saw-something-i-couldnt/"><img src="the-rebbe-saw-something-i-couldnt/motzei-shabbos.jpg" width="3000" height="1688" alt="Motzei Shabbos, late at night: the line for a bracha and a word of advice" style="display:block;width:100%;height:auto;margin:0 0 18px"></a><p>The Kalever Rebbe in Bensalem, Pharaoh's dream and Yosef's וְעַתָּה, and why a sage is greater than a prophet, from Rav Tzadok HaKohen of Lublin. By Akiva Gutnicki.</p><div class="actions" style="justify-content:flex-start"><a class="btn" href="the-rebbe-saw-something-i-couldnt/">Read the essay →</a><a class="btn secondary" href="pdfs/the-rebbe-saw-something-i-couldnt.pdf" download>Essay PDF ↓</a><a class="btn secondary" href="docs/the-rebbe-saw-something-i-couldnt.docx" download>Essay Word ↓</a></div></article>'''
  s=s.replace(anchor,anchor+card,1)
 index.write_text(s)
 data=root/'library/blog-data.json'
 if data.exists():
  j=json.loads(data.read_text());newposts=manifest()['posts'];ids={p['id'] for p in newposts}
  j['posts']=newposts+[p for p in j['posts'] if p.get('id') not in ids];j['updatedAt']='2026-12-09T00:00:00-05:00'
  data.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
 else:raise AssertionError('Missing existing blog catalog')
 sw=root/'library/sw.js';s=sw.read_text()
 if MARK not in s:
  assert s.count('const SHELL = `')==1;s=s.replace('const SHELL = `','const SHELL = `'+MARK+'-',1)
  assert s.count('const SHELL_FILES = [')==1
  entries=[f'./blog/{SLUG}/',f'./blog/{SLUG}/motzei-shabbos.jpg',f'./blog/{SLUG}/quote-card.jpg']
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
 for tail,notes in [('',22)]:
  s=(ROOT/'library/blog'/SLUG/tail/'index.html').read_text()
  assert len(re.findall(r'<p id="source-\d+">',s))==notes,'Missing source notes'
  assert len(re.findall(r'id="citation-\d+"',s))==notes,'Missing citations'
  assert '<main id="article">' in s and 'Kalever Rebbe' in s and 'Rav Druck' in s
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
   base.write_json('weekly-mikeitz-live-verification.json',{'verified':True,'files':actual,'notes':{'essay':22}})
   print('Live essay, two downloads, artwork, archive, Reader and preserved catalog verified.',flush=True);return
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
