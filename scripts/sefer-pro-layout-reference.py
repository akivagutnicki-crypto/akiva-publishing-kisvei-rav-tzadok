import json,re,subprocess,collections,xml.etree.ElementTree as E
from pathlib import Path
from pypdf import PdfReader
from pypdf.generic import ContentStream
pdf=next(Path('libreoffice-reference/run-1').glob('*.pdf'));reader=PdfReader(pdf)
text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True);chapters={}
for index,page in enumerate(text.split('\f')):
 if index<6:continue
 for line in page.splitlines():
  m=re.fullmatch(r'\s*Siman\s+(\d+)\s*',line)
  if m:chapters.setdefault(int(m[1]),index+1)
print('REFERENCE_CHAPTERS '+json.dumps(chapters))
for index in (6,7,8,9):
 page=reader.pages[index];fragments=[]
 def visit(t,cm,tm,font,size):
  if not t.strip():return
  fragments.append({'text':t,'size':size,'x':tm[4]*cm[0]+tm[5]*cm[2]+cm[4],'y':tm[4]*cm[1]+tm[5]*cm[3]+cm[5]})
 page.extract_text(visitor_text=visit)
 ops=ContentStream(page['/Contents'],reader).operations
 spacing=collections.Counter((op.decode(),str(args)) for args,op in ops if op in [b'Tw',b'Tc',b'Tz'])
 fonts=[]
 for key,ref in page['/Resources']['/Font'].items():
  f=ref.get_object();first=f.get('/FirstChar',0);widths=f.get('/Widths',[])
  fonts.append({'key':key,'base':str(f.get('/BaseFont')),'first':first,'encoding':str(f.get('/Encoding'))[:180],'widths':{c:float(widths[ord(c)-first]) for c in ' Aaifmw' if 0<=ord(c)-first<len(widths)}})
 print('REFERENCE_METRICS '+json.dumps({'page':index+1,'fonts':fonts,'spacing':[(list(k),v) for k,v in spacing.items()]}))
 print('REFERENCE_LINE_DEBUG '+json.dumps({'page':index+1,'fragments':fragments}))
bbox=E.fromstring(subprocess.check_output(['pdftotext','-bbox-layout',str(pdf),'-']))
ns={'x':'http://www.w3.org/1999/xhtml'};heights=collections.Counter();lines=collections.Counter()
for page in bbox.findall('.//x:page',ns)[6:]:
 for line in page.findall('.//x:line',ns):
  values=[round(float(w.get('yMax'))-float(w.get('yMin')),2) for w in line if re.search('[A-Za-z]',w.text or '')]
  if values: heights.update(values);lines[collections.Counter(values).most_common(1)[0][0]]+=1
print('REFERENCE_LINE_COUNTS '+json.dumps({'word_heights':heights.most_common(12),'line_heights':lines.most_common(12)}))
