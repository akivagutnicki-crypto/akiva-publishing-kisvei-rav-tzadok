"""Speech restoration for the 44.1 kHz Oelbaum TA sources. No time resampling."""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import signal, fft, ndimage as nd
from scipy.interpolate import PchipInterpolator
from scipy.special import expit

import repair

FS = 44100
H = 441
N = H * 6
WINDOW = signal.windows.hann(N, sym=False).astype('f')
F = fft.rfftfreq(N, 1/FS).astype('f')
BANDS = [0,100,160,300,400,800,1100,1600,2100,3000,3900,5000,7000,9000,11000]
# Relative speech spectrum measured on the hand-remastered Part 10.
SHAPE = np.array([-38,-14,-4,-4.5,0,-6.7,-6.9,-10.5,-13.5,-19,-21.6,-22,-29,-48])
def db(x):
    return 10*np.log10(x + 1e-20)

def gain(d):
    return np.exp(np.asarray(d, dtype='f') * np.float32(np.log(10)/20))

def profile(y):
    """Speech intervals only. Stop background sounds from influencing treble correction."""
    w = 2205
    u = y[:len(y)//w*w].reshape(-1,w)
    p = abs(fft.rfft(u*np.hanning(w).astype('f')))**2 * (2/w**2/.375)
    bands = np.stack([p[:,round(a/20):round(b/20)].sum(1)
                      for a,b in zip(BANDS,BANDS[1:])],axis=-1)
    energy = db(bands[:,2:12].sum(1))
    strong = np.percentile(energy,85)
    active = energy > max(strong - 28, -63)
    if active.sum() < 15:
        return np.r_[-28,SHAPE]
    spec = db(bands[active].mean(0))
    return np.r_[strong,spec-spec[4]]

def control(x, part):
    # Overlapping recording sections, with gentle bounds on correction and gain.
    duration = len(x)/FS
    times = np.arange(18,duration-10,25.)
    def at(t):
        return profile(x[int((t-12)*FS):min(len(x)-int(6*FS),int((t+12)*FS))])
    with ThreadPoolExecutor(3) as pool:
        p = np.array(list(pool.map(at,times)))
    p[:,0] = nd.gaussian_filter1d(nd.median_filter(p[:,0],3),.8)
    sig = nd.gaussian_filter1d(p[:,1:],1.7,axis=0)
    sig = sig*.76 + np.median(sig,axis=0)*.24
    # Bound compensation near the codec cut-off. Very narrow-band sources
    # cannot regain frequencies they never recorded.
    eq = (SHAPE-sig)*.76
    eq = np.clip(eq,[-1,-1,-3,-2,-1,-2,-2,-2,-3,-3,-3,-3,-3,-3],
                 [1,3,6.8,4.3,0,4,6.2,9,12,14,14,14,12,2])
    eq[:,0] = eq[:,1] = eq[:,2]*.65
    eq[:,12] = np.minimum(eq[:,12],eq[:,11]+1.0)
    if part in (7,8,11,12,14,15,20):
        eq[:,9:] = np.minimum(eq[:,9:], [8,7,5,3,1])
    if part in (12,14):
        eq[:,7:9] = np.minimum(eq[:,7:9],[3,5])
    eq[:,9:12] = nd.gaussian_filter1d(eq[:,8:13],.72,axis=1)[:,1:4]
    # Use a stable target for ordinary speech, with modest local compensation.
    lv = p[:,0]
    offset = np.clip(-17.5-(np.median(lv)*.20+lv*.80),-12,11)
    print('85th percentile level and median EQ correction by band', np.percentile(lv,[5,50,95]).round(1),
          np.median(eq,axis=0).round(1),flush=True)
    return times,offset,eq

def curve(hz,v):
    return np.interp(F,hz,v).astype('f')

def smooth(x,w):
    return nd.gaussian_filter1d(x,w,mode='nearest')

def process(y,start,cfg,part):
    times,offset,eq = cfg
    time = (start + H*np.arange(len(y)//H+2))/FS
    buf = np.pad(y,(N//2,N//2+(-len(y))%H),mode='reflect')
    st = np.lib.stride_tricks.sliding_window_view(buf,N)[::H]
    z = fft.rfft(st*WINDOW)
    time=time[:len(z)]
    z*=gain(np.interp(time,times,offset))[:,None]
    def level(a,b):
        band=z[:,F.searchsorted(a):F.searchsorted(b)]
        return db(np.sum(abs(band)**2,axis=1)*(2/(N*(WINDOW@WINDOW))))
    voice = level(265,1730)
    lf = level(80,200)
    low = smooth(np.clip(.80*(lf-voice+3),0,18),1.6)
    z*=gain(-low[:,None]*curve([10,110,145,195,280],[1,1,.68,.25,0]))
    # Broad corrections interpolated every 3 seconds. No narrow speech-formant notches.
    hz=[55,130,218,346,565,930,1320,1820,2490,3420,4410,5900,7950,10000]
    frameidx=np.unique(np.r_[np.arange(0,len(z),300),len(z)-1])
    knots=np.stack([np.interp(time[frameidx],times,c) for c in eq.T],1)
    mag=PchipInterpolator(np.log(hz),knots,axis=1)(np.log(F.clip(hz[0],hz[-1]))).astype('f')
    for j,(a,b) in enumerate(zip(frameidx,frameidx[1:])):
        z[a:b]*=gain(np.linspace(mag[j],mag[j+1],b-a,endpoint=False,dtype='f'))
    z[-1]*=gain(mag[-1])
    # Treat hiss on the noisier transfers only. Estimate the floor in quiet
    # intervals at each frequency and cap gain reduction at 5 dB.
    if part in (1,2,3,4,5,6,7,8,9,11,13):
        top=F.searchsorted(9500)
        panel=z[:,:top]
        quiet=voice<np.percentile(voice,18)
        if quiet.sum()>=18:
            floor=nd.gaussian_filter1d(np.median(abs(panel[quiet])**2,axis=0),1.8)
            power=nd.uniform_filter(abs(panel)**2,size=(5,5)).clip(min=0)
            noise=floor[None,:]/(power+floor[None,:]+1.e-16)
            reduction=np.minimum(5,8*noise)*curve([50,260,1200,5000,8500,9500],[0,.3,.77,1,1,0])[None,:top]
            panel*=gain(-nd.gaussian_filter(reduction,(1.3,1.8)))
    # Attenuate bursts and unusually sharp sibilants. Leave softer consonants intact.
    hf = level(3600,9300)
    hi = level(1900,3600)
    ess = smooth(np.minimum(10,1.52*np.logaddexp(0,(hf+28)/2)),.9)
    edge = smooth(np.minimum(6,1.1*np.logaddexp(0,(hi+23)/2)),1.6)
    z*=gain(-ess[:,None]*curve([10,2200,3100,4400],[0,0,.32,1])
            -edge[:,None]*curve([10,950,1800,2800,3500,5100],[0,0,.57,1,.67,.05]))
    # Quiet continuous background in gaps without a hard gate or abrupt cutoff.
    lev = level(210,9600)
    hold = nd.maximum_filter1d(lev,6)
    expand = smooth(np.minimum(1,2.5*np.logaddexp(0,(-44-hold)/2.5)/17),3)
    z*=gain(-expand[:,None]*curve([0,200,300,1800,3000,10000],[14,12,10,8,5,5]))
    speech = level(150,9600)
    env = nd.maximum_filter1d(smooth(speech,2.2),11)
    comp = -1.1*np.logaddexp(0,(env+18.3)/2.8)+2.2*expit((-env-23)/3)*expit((env+45)/2.5)
    z*=gain(smooth(comp,4))[:,None]
    out = np.zeros(N+(len(z)-1)*H,dtype='f')
    frames=fft.irfft(z)*WINDOW
    for i in range(6):
        w=frames[i::6].ravel()
        out[i*H:i*H+len(w)]+=w
    return out[N//2:N//2+len(y)]/2.25

def rms_reference(x):
    # Gated, K-weighted mono estimate for an equal level across all 30 recordings.
    biquads=np.array([[1.5308412300503476,-2.650979995154729,1.169079079921587,1,-1.663655113256020,0.7125954280732254],
                      [1,-2,1,1,-1.9891696736297957,.9891990357870394]])
    def blocks(a):
        u=signal.sosfilt(biquads,x[a:a+FS*30])
        n=4410
        return (u[:len(u)//n*n].reshape(-1,n)**2).mean(1)
    with ThreadPoolExecutor(3) as pool:
        q=np.concatenate(list(pool.map(blocks,range(0,len(x),FS*30))))
    q=np.convolve(q,np.ones(4)/4,'valid')
    q=q[q>1.2e-7]
    return -.691+db(q[q>q.mean()/10].mean())

def limit(y):
    n=21
    z=np.pad(y,(0,-len(y)%n))
    peaks=abs(z.reshape(-1,n)).max(1)
    reduction=.35*np.logaddexp(0,(20*np.log10(peaks+1e-15)+2.2)/.35)
    catch=smooth(nd.maximum_filter1d(reduction,23),2.7)
    tail=smooth(nd.maximum_filter1d(reduction,81,origin=27),15.5)
    reduction=np.maximum(catch,tail*.84)
    return y*gain(-np.interp(np.arange(len(y)),np.arange(len(reduction))*n+10,reduction))

def render(src,dst,part):
    length=len(src)
    mono=np.memmap('mono.f32',mode='w+',dtype='f',shape=(length,))
    audio=np.memmap('speech.f32',mode='w+',dtype='f',shape=(length,))
    # Remove DC before measuring volume or detecting clicks.
    hp=signal.butter(2,91 if part in (2,5,7,13,17,21) else 82,fs=FS,btype='highpass',output='sos')
    def prepare(a):
        b=min(length,a+FS*30)
        l=max(0,a-FS//5)
        r=min(length,b+FS//5)
        y=src[l:r].mean(1)
        mono[a:b]=signal.sosfiltfilt(hp,y)[a-l:b-l]
    starts=range(0,length,FS*30)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(prepare,starts))
    centers=repair.detect(mono,FS)
    print('Detected periodic glitches',len(centers),flush=True)
    cfg=control(mono,part)
    def work(a):
        b=min(a+FS*30,length)
        l=max(a-FS,0)
        r=min(b+FS,length)
        y=mono[l:r].copy()
        repair.restore(y,l,centers,FS)
        audio[a:b]=process(y,l,cfg,part)[a-l:b-l]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(work,starts))
    loud=rms_reference(audio)
    makeup=-19.45-loud
    print('Measured mono loudness and final gain', round(loud,2),round(makeup,2),flush=True)
    if not -10<makeup<13:
        raise ValueError('Unexpected final gain')
    def master(a):
        b=min(a+FS*30,length)
        l=max(a-FS,0)
        r=min(b+FS,length)
        dst[a:b,:]=limit(audio[l:r]*gain(makeup))[a-l:b-l,None]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(master,starts))
    # The opening and closing announcements use their own stereo master.
    s,e=int(5.05*FS),round(5.045*FS)
    dst[:s]=src[:s]*gain(1.18)
    dst[-e:]=src[-e:]*gain(.85)
    w=round(.018*FS)
    fade=np.sin(np.linspace(0,np.pi/2,w))[:,None]**2
    dst[s:s+w]*=fade
    dst[-e-w:-e]*=fade[::-1]
