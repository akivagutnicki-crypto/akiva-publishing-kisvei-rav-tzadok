"""Render just one approved source and check the entire MP3 before staging."""
from pathlib import Path
import os, hashlib, sys, subprocess as sp, re, json, tempfile
import numpy as np
from imageio_ffmpeg import get_ffmpeg_exe
import restore

FF=get_ffmpeg_exe()
R2='https://akiva-publishing-kisvei-rav-tzadok.akivagutnicki.workers.dev/audio-files/'
INPUT=Path('incoming/gutnicki-enhanced/render.json')
def digest(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def check(test,message):
    if not test:raise ValueError(message)
def measure(args,dst=None):
    cmd=[FF,'-nostdin','-hide_banner','-nostats','-xerror',*args,'-af',
         'ebur128=peak=true:framelog=verbose' if dst else 'ebur128=framelog=verbose']
    cmd+=['-f','f32le','-y',str(dst)] if dst else ['-f','null','-']
    meter=sp.run(cmd,check=True,stderr=sp.PIPE,text=True).stderr.split('Summary:')[-1]
    loud=float(re.search(r'I:\s+(-?[0-9.]+) LUFS',meter)[1])
    peak=float(re.search(r'Peak:\s+(-?[0-9.]+) dB',meter)[1]) if dst else None
    return loud,peak

def job(row,local=None):
    i,fs=row['number'],row['rate']
    name=row['id']
    check(re.fullmatch(r'gutnicki-[a-z0-9-]+',name) and row['sourceKey']==name+'.mp3','Source mismatch')
    suffix='-enhanced-v2.mp3' if i in restore.MUFFLED else '-enhanced-v1.mp3'
    check(row['key']==name+suffix,'Unexpected destination')
    out=Path(row['key']).resolve()
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        p=Path(local) if local else tmp/'source.mp3'
        if not local:
            sp.run(['curl','-fsS','--retry','4','--max-time','300',R2+row['sourceKey'],'-o',str(p)],check=True)
        check(digest(p)==row['sourceSha256'],'Source has changed')
        raw=tmp/'source.f32'
        sp.run([FF,'-nostdin','-v','error','-xerror','-i',str(p),'-map','0:a:0','-f','f32le','-y',str(raw)],check=True)
        x=np.memmap(raw,mode='r',dtype='f').reshape(-1,row['channels'])
        n=len(x)
        check(abs(n/fs-row['seconds'])<.15,'Duration mismatch')
        if x.shape[1]==2:
            for k in range(0,n,fs*40):
                b=x[k:k+fs*40]
                check(np.max(abs(b[:,0]-b[:,1]))<.0001,'Stereo differences require review')
        print('Restoring',name,n,fs,flush=True)
        clean=tmp/'restored.f32'
        y=np.memmap(clean,mode='w+',dtype='f',shape=(n,))
        restore.render(x[:,0],y,fs,i)
        args=['-f','f32le','-ar',str(fs),'-ac','1','-i']
        loud,_=measure([*args,str(clean)])
        makeup=-20.6-loud
        print('Integrated mono loudness',loud,'makeup',makeup,flush=True)
        check(-10<makeup<12,'Unexpected speech level')
        master=tmp/'master.f32'
        z=np.memmap(master,mode='w+',dtype='f',shape=(n,))
        restore.master(y,z,fs,makeup)
        sp.run([FF,'-nostdin','-v','error',*args,str(master),'-af','pan=stereo|c0=c0|c1=c0',
            '-metadata','title='+row['title'],'-metadata','artist=Rabbi Akiva Gutnicki',
            '-metadata','album=Rav Tzadok Shiurim','-metadata','genre=Speech','-id3v2_version','3',
            '-c:a','libmp3lame','-b:a','192k','-compression_level','2','-write_xing','1','-y',str(out)],check=True)
        test=tmp/'decoded.f32'
        level,peak=measure(['-i',str(out)],test)
        print('Decoded',level,'LUFS,',peak,'dBTP,',test.stat().st_size//8,'samples',flush=True)
        check(test.stat().st_size==8*n,'Change in duration')
        check(-18.7<level<-16.7 and peak<-.8,'Master check failed')
        audio=np.memmap(test,mode='r',dtype='f').reshape(-1,2)
        for a in range(0,n,fs*20):
            b=audio[a:a+fs*20]
            check(np.isfinite(b).all() and np.max(abs(b))<1,'Invalid MP3 output')
            # A decoded minute, second or word must keep its original sample position.
            ref=z[a:a+len(b)]
            check(np.mean((b[:,0]-ref)**2)<.015*np.mean(ref**2)+1e-9,'Decoded waveform mismatch')
        print('AUDIO_OK',i,out.name,out.stat().st_size,digest(out),n,level,peak,flush=True)
        if not local:Path('key.txt').write_text(out.name+'\n')

if __name__=='__main__':
    row,=[r for r in json.loads(INPUT.read_bytes())['files'] if r['number']==int(sys.argv[1])]
    job(row)
