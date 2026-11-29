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
bbox=E.fromstring(subprocess.check_output(['pdftotext','-f','9','-l','9','-bbox-layout',str(pdf),'-']))
ns={'x':'http://www.w3.org/1999/xhtml'}
for line in bbox.findall('.//x:line',ns):
 words=list(line)
 if words and 610<float(line.get('yMin'))<680:
  print('REFERENCE_BOUNDS '+json.dumps({'text':' '.join(w.text or '' for w in words),'left':line.get('xMin'),'right':line.get('xMax'),'top':line.get('yMin')}))
