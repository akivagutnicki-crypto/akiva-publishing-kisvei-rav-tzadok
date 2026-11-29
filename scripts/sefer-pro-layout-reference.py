import base64,collections,hashlib,json,math,re,subprocess,unicodedata
from pathlib import Path
from pypdf import PdfReader

pdf=next(Path('libreoffice-reference/run-1').glob('*.pdf'))
reader=PdfReader(pdf)
text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True)
chapter_pages={}
for index,page in enumerate(text.split('\f')):
 if index<6:continue
 for line in page.splitlines():
  m=re.fullmatch(r'\s*Siman\s+(\d+)\s*',line)
  if m:chapter_pages.setdefault(int(m.group(1)),index+1)
profiles=[];body_gaps=collections.Counter();note_gaps=collections.Counter();sizes=collections.Counter()
for index,page in enumerate(reader.pages):
 value=unicodedata.normalize('NFKC',page.extract_text()).lower();counts=[0]*53
 for ch in value:
  code=ord(ch)
  if 97<=code<=122:counts[code-97]+=1
  if 0x5d0<=code<=0x5ea:counts[code-0x5d0+26]+=1
 profiles.append(hashlib.sha256(','.join(str(n) for n in counts).encode()).hexdigest())
 if index<6:continue
 body_y=set();note_y=set()
 def visit(t,cm,tm,font,size):
  if not re.search('[A-Za-z]',t):return
  point_size=size*math.hypot(cm[0],cm[1])*math.hypot(tm[0],tm[1])
  y=tm[4]*cm[1]+tm[5]*cm[3]+cm[5]
  sizes[round(point_size,2)]+=1
  if not 36<y<666:return
  if abs(point_size-9.5)<.05:body_y.add(round(y,3))
  if abs(point_size-8.5)<.05:note_y.add(round(y,3))
 page.extract_text(visitor_text=visit)
 for ys,counter in ((body_y,body_gaps),(note_y,note_gaps)):
  ordered=sorted(ys)
  counter.update(round(b-a,2) for a,b in zip(ordered,ordered[1:]) if 7<b-a<30)
report={'pages':len(reader.pages),'chapter_pages':chapter_pages,'page_profiles':profiles,
 'body_line_gap_points':body_gaps.most_common(12),'note_line_gap_points':note_gaps.most_common(12),'observed_point_sizes':sizes.most_common(10),
 'named_destinations_count':len(reader.named_destinations),'named_destination_examples':list(reader.named_destinations)[:8]}
Path('layout-probe-output/libreoffice-layout.json').write_text(json.dumps(report,indent=2))
print('LIBREOFFICE_LAYOUT '+json.dumps(report))
for number in (7,8,9):
 target=Path('layout-probe-output')/('libreoffice-page-'+str(number))
 subprocess.check_call(['pdftoppm','-f',str(number),'-l',str(number),'-singlefile','-r','90','-png',str(pdf),str(target)])
 print('LAYOUT_QA_IMAGE '+json.dumps({'page':number,'base64':base64.b64encode(target.with_suffix('.png').read_bytes()).decode()}))
