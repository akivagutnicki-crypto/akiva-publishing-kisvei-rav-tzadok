"""Restore one verified original, then decode and meter the complete playback copy."""
from pathlib import Path
import hashlib
import json
import subprocess as sp
import re
import sys
import tempfile
import os
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
import audio
import part10

FF = get_ffmpeg_exe()
FS = 44100
R2 = 'https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
ORIGINAL = Path('incoming/oelbaum-ta-r2/manifest.json')
OLDER = {2:'9f7050772c3ac9d42e8f1e0e59d3d18f6e0d95147a27889c142001ef0a976b5f',
         5:'3cd40e75b89717d4381c4c057f8f92d728e4981739f194a5c4265211d3301fcf'}

def check(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

def fetch(key,expected,target):
    sp.run(['curl','-fsS','--max-time','300','--retry','4',R2+key,'-o',str(target)],check=True)
    check(digest(target)==expected, 'Unexpected source for '+key)

def decode(source,dst):
    sp.run([FF,'-v','error','-xerror','-i',str(source),'-map','0:a:0','-ar','44100','-ac','2',
            '-f','f32le','-y',str(dst)],check=True)
    return np.memmap(dst,mode='r+',dtype='f').reshape(-1,2)

def encode(src,path,part):
    sp.run([FF,'-v','error','-nostdin','-f','f32le','-ar','44100','-ac','2','-i',str(src),
            '-metadata','title=Reb Tzadok HaKohen – Part '+str(part),
            '-metadata','artist=Rabbi Oelbaum','-metadata','album=Reb Tzadok HaKohen',
            '-metadata','genre=Speech','-id3v2_version','3','-c:a','libmp3lame',
            '-b:a','192k','-compression_level','0' if part==10 else '2','-write_xing','1',
            '-y',str(path)],check=True)

def validate(path,n):
    result=sp.run([FF,'-hide_banner','-nostats','-xerror','-i',str(path),'-af',
                   'ebur128=peak=true:framelog=verbose','-f','f32le','-y','check.f32'],
                  check=True,stderr=sp.PIPE,text=True)
    meter=result.stderr.split('Summary:')[-1]
    print(meter,flush=True)
    peak=float(re.search(r'Peak:\s+(-?[0-9.]+) dB',meter)[1])
    loudness=float(re.search(r'I:\s+(-?[0-9.]+) LUFS',meter)[1])
    check(peak<-.5 and -18.4<loudness<-15.1,'Loudness or true peak outside acceptance range')
    check(Path('check.f32').stat().st_size==8*n,'Decoded duration changed')
    v=np.memmap('check.f32',mode='r',dtype='f').reshape(-1,2)
    for k in range(0,len(v),30*FS):
        b=v[k:k+FS*30]
        check(np.isfinite(b).all() and np.max(abs(b))<1,'Nonfinite or clipped output')
    print('VERIFIED',path.name,path.stat().st_size,digest(path),n,peak,loudness,flush=True)

def main(i):
    rows=json.loads(ORIGINAL.read_text())['files']
    row,=[r for r in rows if r['part']==i]
    root=f'oelbaum-reb-tzadok-hakohen-part-{i:02d}'
    check(1<=i<=30 and row['key']==root+'-ta.mp3','Unexpected recording')
    out=Path(root+'-enhanced-v1.mp3').absolute()
    cwd=Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        os.chdir(tmp)
        try:
            fetch(row['key'],row['sha256'],Path('original.mp3'))
            src=decode('original.mp3','orig.f32')
            n=len(src)
            m,s=map(int,row['duration'].split(':'))
            check(abs(n/FS-m*60-s)<2,'Unexpected original duration')
            if i in OLDER:
                from endings import recover
                fetch(root+'.mp3',OLDER[i],Path('older.mp3'))
                alt=decode('older.mp3','alt.f32')
                src=recover(src,alt,i)
                n=len(src)
            if i==7:
                p=n-round(5.125*FS)
                w=round(.022*FS)
                src[p:p+w]*=np.cos(np.linspace(0,np.pi/2,w))[:,None]**2
                src[p+w:n-round(5.045*FS)]=0
            dst=np.memmap('master.f32',mode='w+',dtype='f',shape=(n,2))
            if i==10:
                part10.render(src,dst)
            else:
                audio.render(src,dst,i)
            dst.flush()
            print('Encoding',i,n,flush=True)
            encode('master.f32',out,i)
            validate(out,n)
        finally:
            os.chdir(cwd)

if __name__=='__main__':
    main(int(sys.argv[1]))
