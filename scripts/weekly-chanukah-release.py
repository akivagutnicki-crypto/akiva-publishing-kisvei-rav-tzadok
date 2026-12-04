#!/usr/bin/env python3
"""Add the Chanukah essay (with its shiur) to the complete current Reader publication."""
import importlib.util,json,os,re,shutil,sys,tarfile,time
from pathlib import Path,PurePosixPath
from html import escape

spec=importlib.util.spec_from_file_location('preserved',Path(__file__).with_name('sefer-studio-release.py'))
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
ROOT=Path('.weekly-chanukah-site')
META=Path('weekly-chanukah-publication.json')
STATE=Path('weekly-chanukah-baseline.json')
REPORT=Path('weekly-chanukah-verification.json')
MANIFEST=Path('incoming/weekly-chanukah-5787/manifest.json')
SLUG='two-mountains-one-light'
MARK='weekly-chanukah-5787-20261204'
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
 teaser='''<section class="weekly-chanukah-feature" aria-label="Chanukah essay and shiur"><div class="eyebrow">New · Chanukah 5787</div><h2>Two Mountains, One Light</h2><p>Rav Tzadok on Har HaCarmel, Har Sinai, and the hidden light that shines in our darkest hour. With the shiur on Pri Tzaddik, Chanukah 15.</p><div class="weekly-chanukah-links"><a class="btn primary" href="blog/two-mountains-one-light/">Read the essay →</a><a class="btn" href="blog/two-mountains-one-light/#listen-title">Listen to the shiur →</a></div></section>'''
 if 'class="weekly-chanukah-feature"' not in s:
  anchor='<section class="weekly-vayeishev-feature"'
  if s.count(anchor)!=1:anchor='<div class="download-callout">'
  assert s.count(anchor)==1,'Unknown Reader home layout'
  s=s.replace(anchor,teaser+'\n      '+anchor,1)
  sidebar='<h3 id="chanukah-weekly">New · Chanukah</h3><p><strong>Two Mountains, One Light</strong><br>By Akiva Gutnicki · An illustrated essay with the shiur on Pri Tzaddik, Chanukah 15</p><a class="link" href="blog/two-mountains-one-light/">Read the essay →</a><a class="link" href="blog/two-mountains-one-light/#listen-title">Listen to the shiur →</a>'
  anchor='<section class="library-weekly">';assert s.count(anchor)==1,'Unknown weekly sidebar'
  s=s.replace(anchor,anchor+sidebar,1)
 if 'id="weekly-chanukah-style"' not in s:
  assert s.count('</head>')==1
  s=s.replace('</head>','<style id="weekly-chanukah-style">.weekly-chanukah-feature{padding:24px;margin:24px 0;background:var(--panel);border:1px solid var(--line);border-radius:8px}.weekly-chanukah-feature h2{font:500 1.7rem/1.2 var(--en);margin:9px 0}.weekly-chanukah-feature p{color:var(--muted);line-height:1.6}.weekly-chanukah-links{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}</style>\n</head>',1)
 reader.write_text(s)
 index=root/'library/blog/index.html';s=index.read_text()
 if 'id="chanukah-feature-title"' not in s:
  anchor='<main class="index-layout"><div>';assert s.count(anchor)==1,'Unknown Weekly Torah archive layout'
  card='''<article class="card" aria-labelledby="chanukah-feature-title"><div class="eyebrow">December 4, 2026 · Chanukah 5787</div><h2 id="chanukah-feature-title"><a style="text-decoration:none" href="two-mountains-one-light/">Two Mountains, One Light</a></h2><p class="subtitle" style="margin:0 0 15px;text-align:left">Rav Tzadok of Lublin on Har HaCarmel, Har Sinai, and the hidden light that shines in our darkest hour</p><a href="two-mountains-one-light/"><img src="two-mountains-one-light/two-mountains.png" width="3000" height="1688" alt="Moshe at Har Sinai and Eliyahu at Har HaCarmel, lit by one light" style="display:block;width:100%;height:auto;margin:0 0 18px"></a><p>Eliyahu on the Carmel, Moshe at Sinai, and the first light of creation in the Chanukah flames, with the Bluzhever Rebbe in Bergen-Belsen and a story from Rabbi Moshe Tuvia Lieff. With the shiur on Pri Tzaddik, Chanukah 15. By Akiva Gutnicki.</p><div class="actions" style="justify-content:flex-start"><a class="btn" href="two-mountains-one-light/">Read the essay →</a><a class="btn secondary" href="two-mountains-one-light/#listen-title">Listen to the shiur →</a><a class="btn secondary" href="pdfs/two-mountains-one-light.pdf" download>Essay PDF ↓</a><a class="btn secondary" href="docs/two-mountains-one-light.docx" download>Essay Word ↓</a></div></article>'''
  s=s.replace(anchor,anchor+card,1)
 index.write_text(s)
 data=root/'library/blog-data.json'
 if data.exists():
  j=json.loads(data.read_text());newposts=manifest()['posts'];ids={p['id'] for p in newposts}
  j['posts']=newposts+[p for p in j['posts'] if p.get('id') not in ids];j['updatedAt']='2026-12-04T00:00:00-05:00'
  data.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n')
 else:raise AssertionError('Missing existing blog catalog')
 sw=root/'library/sw.js';s=sw.read_text()
 if MARK not in s:
  assert s.count('const SHELL = `')==1;s=s.replace('const SHELL = `','const SHELL = `'+MARK+'-',1)
  assert s.count('const SHELL_FILES = [')==1
  entries=[f'./blog/{SLUG}/',f'./blog/{SLUG}/two-mountains.png',f'./blog/{SLUG}/quote-card.png']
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
 for tail,notes in [('',25)]:
  s=(ROOT/'library/blog'/SLUG/tail/'index.html').read_text()
  assert len(re.findall(r'<p id="source-\d+">',s))==notes,'Missing source notes'
  assert len(re.findall(r'id="citation-\d+"',s))==notes,'Missing citations'
  assert '<main id="article">' in s and 'lit by one light' in s and 'gutnicki-pri-tzaddik-chanukah-ois-tes-vav.mp3' in s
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
   base.write_json('weekly-chanukah-live-verification.json',{'verified':True,'files':actual,'notes':{'essay':25}})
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
