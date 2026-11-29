import json,re,subprocess,xml.etree.ElementTree as E
from pathlib import Path
pdf=next(Path('libreoffice-reference/run-1').glob('*.pdf'))
text=subprocess.check_output(['pdftotext','-layout',str(pdf),'-'],text=True);chapters={}
for index,page in enumerate(text.split('\f')):
 if index<6:continue
 for line in page.splitlines():
  m=re.fullmatch(r'\s*Siman\s+(\d+)\s*',line)
  if m:chapters.setdefault(int(m[1]),index+1)
Path('layout-probe-output/libreoffice-layout.json').write_text(json.dumps({'chapter_pages':chapters}))
print('REFERENCE_CHAPTERS '+json.dumps(chapters))
ns={'x':'http://www.w3.org/1999/xhtml'}
for number in (14,16,17,18):
 xml=E.fromstring(subprocess.check_output(['pdftotext','-f',str(number),'-l',str(number),'-bbox-layout',str(pdf),'-']))
 lines=[]
 for line in xml.findall('.//x:line',ns):
  words=list(line);large=[w for w in words if float(w.get('yMax'))-float(w.get('yMin'))>10.3]
  if large:lines.append({'top':float(line.get('yMin')),'text':' '.join(w.text or '' for w in words)})
 print('REFERENCE_BODY_LINES '+json.dumps({'page':number,'lines':lines}))
