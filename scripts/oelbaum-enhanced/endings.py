"""Restore lost endings from the Reader's earlier 22.05 kHz transfers."""
import numpy as np
from scipy import signal

FS=44100
# Start and end of overlap on primary, delay in resampled alternate,
# start and end of the fade on the alternate (before final mic impacts).
CUTS = {2: (3611.900,3612.150,934306,3860.36,3860.44),
        5: (3515.540,3515.700,904948,3718.89,3719.08)}

def recover(src,alt,i):
    a,b,delay,fade,end = CUTS[i]
    lo,hi=round(a*FS),round(b*FS)
    fade,end=round(fade*FS)-delay,round(end*FS)-delay
    # Verify waveforms and match levels around this specific splice.
    band=signal.butter(2,[180,3400],btype='bandpass',fs=FS,output='sos')
    def extract(s,shift):
        x=s[lo+shift-round((.42 if i==2 else .25)*FS):hi+shift+round(.23*FS)].mean(axis=1)
        return signal.sosfiltfilt(band,x)
    x,y=extract(src,0),extract(alt,delay)
    corr=np.corrcoef(x,y)[0,1]
    match=x.std()/y.std()
    print('Matched alternate transfer',i,round(corr,5),round(match,4))
    if not (corr>.86 and .65<match<2.9):
        raise ValueError('Earlier copy does not align')
    e=round(5.045*FS)
    size=end+round(.34*FS)+e
    if abs(size-len(src))>2*FS or end+delay>len(alt):
        raise ValueError('Unexpected alternate ending')
    dst=np.memmap('joined.f32',mode='w+',dtype='f',shape=(size,2))
    dst[:lo]=src[:lo]
    mix=np.sin(np.linspace(0,np.pi/2,hi-lo))[:,None]**2
    dst[lo:hi]=(1-mix)*src[lo:hi]+mix*alt[lo+delay:hi+delay]*match
    dst[hi:end]=alt[hi+delay:end+delay]*match
    dst[fade:end]*=np.cos(np.linspace(0,np.pi/2,end-fade))[:,None]**2
    dst[end:-e]=0
    dst[-e:]=src[-e:]
    return dst
