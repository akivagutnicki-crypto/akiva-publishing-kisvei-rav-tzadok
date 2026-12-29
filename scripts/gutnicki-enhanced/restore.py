"""Conservative restoration of selected Rav Tzadok shiurim, with no cuts or inserted audio."""
import numpy as np
from scipy import signal, fft, ndimage as nd
from scipy.special import expit
from concurrent.futures import ThreadPoolExecutor

# Times in the original recording. The correction follows the measured loss in
# each interval, so a clear sentence inside the interval can pass unchanged.
MUFFLED = {3:[(192,858),(1620,1723)],4:[(0,25),(291,340),(1241,1347),(1860,1879),(2289,2306)],
           17:[(1251,1297),(1302,1368)],69:[(1671,1779),(2012,2049),(2081,2095)]}
FAN = {7,35,36,38,56,64}
HUM = {62}
OVERLOAD = {42}
def db(x):
    return 10*np.log10(np.maximum(x,1e-20))
def amp(x):
    return np.exp(np.float32(np.log(10)/20)*np.asarray(x,dtype='f'))
def smooth(x,w):
    return nd.gaussian_filter1d(x,w,mode='nearest')
def declip(x, threshold=1.0, scale=.74, cap=1.45):
    """Single channel, native 32 kHz, nominal digital ceiling threshold, float PCM. Modifies x in place."""
    repaired = 0
    for off in range(0,len(x),2**21):
        v=x[off:off+2**21]
        edges=np.flatnonzero(np.diff((np.abs(v)>.94*threshold).astype('i1'),prepend=0,append=0))
        left=edges[::2]-1
        right=edges[1::2]
        spans=right-left
        ok=(left>=3)&(right+3<len(v))&(spans>=4)&(spans<=56)
        left=left[ok]
        right=right[ok]
        spans=spans[ok]
        if len(left)==0: continue
        # Use local trends just outside the MP3-smeared plateau.
        sign=np.sign(v[left+1])
        a=sign*v[left]
        b=sign*v[right]
        sa=np.maximum(0.,sign*(.64*(v[left]-v[left-1])+.18*(v[left]-v[left-2])))
        sb=np.maximum(0.,sign*(.64*(v[right]-v[right+1])+.18*(v[right]-v[right+2])))
        extension=(sa+sb)*spans*(scale/8)
        damp=np.sqrt(1+(extension/(cap*threshold))**2)
        for n in np.unique(spans):
            m=spans==n
            idx=left[m,None]+np.arange(1,n)
            s=sign[m,None]
            inp=v[idx]*s
            peak=inp.max(axis=1,keepdims=True)/threshold
            mix=np.clip((peak-.969)/.025,0,1)*np.clip((n-3)/3,0,1)
            mix[inp.min(axis=1)<.93*threshold]=0
            u=np.arange(1,n,dtype=np.float32)/n
            h=u*u*(3-2*u)
            y=a[m,None]*(1-h)+b[m,None]*h
            y+=u*(1-u)*n*scale*((1-u)*sa[m,None]+u*sb[m,None])/damp[m,None]
            mix*=np.clip((y.max(axis=1,keepdims=True)/threshold-.969)/.045,0.,1.)
            v[idx]=s*((1-mix)*inp+mix*y)
            repaired+=np.count_nonzero(mix)
    return repaired

def front_end(y,fs,i):
    if i==42: declip(y)
    hp=signal.butter(3,93 if i in MUFFLED else (77 if i==42 else 88),'highpass',output='sos',fs=fs)
    y=signal.sosfiltfilt(hp,y).astype('f')
    # Very narrow reductions, retaining surrounding voice harmonics.
    tones=[(240,75,.78),(360,100,.55)] if i in FAN else ([(120,52,.78),(319,95,.38)] if i in HUM else [])
    for hz,Q,depth in tones:
        b,a=signal.iirnotch(hz,Q,fs)
        y+=depth*(signal.filtfilt(b,a,y).astype('f')-y)
    return y

def floor_profile(z):
    # Estimate stationary components using low-energy frames, excluding zero samples.
    p=abs(z)**2
    level=db(p[:,:220].sum(1))
    good=level>np.max(level)-72
    if good.sum()<50:return np.zeros(p.shape[1],dtype='f')
    beds=p[good & (level<=np.percentile(level[good],23))]
    return nd.gaussian_filter1d(np.median(beds,axis=0)*1.40,.92)

def noise_reduce(z,baseline,amount):
    # A soft time/frequency mask. Preserve onsets and keep reduction gradual
    # in the region where breath and unvoiced consonants approach the floor.
    power=abs(z)**2
    local=nd.uniform_filter(power,size=(4,3)).clip(min=0)
    ref=baseline[None,:]
    sn=(.78*local+.22*power)/(ref+1e-15)
    sn=.68*sn+.32*nd.uniform_filter(sn.clip(max=50),(8,5))
    weight=1/(1+(sn/2.8)**1.55)
    weight=nd.gaussian_filter(weight,(1.25,1.05))
    z*=amp(-amount*weight)

def correction(z,f,time,i,level,curve):
    # Estimate the change in spectral balance over several syllables, not
    # individual vowels. Suppress handling noise while exposing the midrange.
    region=np.zeros(len(time))
    for l,r in MUFFLED[i]:
        region=np.maximum(region,np.clip(np.minimum(time-l,r-time)/1.35,0,1))
    if not np.any(region):return
    def summary(lo,hi):
        v=level(lo,hi)
        return smooth(nd.percentile_filter(v,87,size=185,mode='nearest'),22)
    lo=summary(120,335)
    body=summary(300,720)
    hi=summary(840,2250)
    air=summary(2200,4750)
    # A rolled-off microphone may lose 20-40 dB above 1 kHz. Compensation
    # rolls off well before the numerical noise floor at higher frequencies.
    loss=np.clip(.62*(lo-hi-3)+.38*(body-air-9),0,28)*region
    gain=np.clip(((-23 if i in (3,4) else -28)-body)*.84,0,29)*np.clip(loss/7,0,1)
    if i==17:
        # Some spans have no usable treble and almost no signal.
        gain=np.minimum(gain,9)*expit((body+62)/4)
        loss*=.70*expit((body+60)/4)
    if i==69:
        gain=np.minimum(30,gain+3*np.clip(loss/12,0,1))
    freq=[0,95,150,230,330,460,650,950,1400,1900,2400,3200,4400,5800,8000,12500,24000]
    tilt=curve(freq,[-1,-.95,-.62,-.34,-.10,.08,.29,.57,.79,.90,.92,.78,.53,.24,.06,-.1,-.2])
    # Discard excess gain near the measured broadband noise floor. Soft knee
    # based on energy in adjacent frames protects the start of consonants.
    delta=loss[:,None]*tilt+gain[:,None]
    norm=2/((len(f)-1)*2)**2/.375
    watts=abs(z)**2*norm
    energy=db(nd.uniform_filter(watts,(5,4)).clip(min=0))
    clean=nd.gaussian_filter(expit((energy+94)/3.3),(1.1,1.1))
    delta-=np.maximum(delta-(14 if i==69 else 23),0)*(1-clean)
    impact=np.clip(loss/15,0,1)
    delta-=impact[:,None]*curve([0,90,125,170,220,3900,5800,9000],[24,17,8,2,0,0,3,5])
    delta-=(1-clean)*np.clip((gain[:,None]-8)/15,0,1)*curve([0,380,920,1900,3300,9000],[0,1,4,7,10,11])
    z*=amp(delta)
    if i==17:
        # During the original dropout, only the lowest harmonics survived.
        # Raise these without amplifying high-frequency codec noise or rustle.
        weak=level(130,610)
        ceiling=nd.maximum_filter1d(weak,28)
        lift=smooth(np.clip((-36-ceiling)*.91,0,43),5)*region
        z*=amp(lift[:,None]*curve([0,80,155,480,660,940,1800,5000],[.3,.55,.95,1,.83,.68,.52,.33]))
    # Handle isolated energy spikes inside the muffled passages, retaining
    # short consonants. No gap removal, repetition or synthesized speech.
    ref=-24 if i==69 else -15
    peak=level(180,8500)
    strong=nd.maximum_filter1d(peak,7)
    tame=smooth(np.minimum(28,np.maximum(0,strong-ref)*.82)*region,1.2)
    z*=amp(-tame[:,None])
    # Tame thumps even where the broadband voice is very faint.
    low=level(90,260)
    mid=level(320,1950)
    excess=smooth(np.clip(low-mid-1,0,26),1.35)*region
    z*=amp(-excess[:,None]*curve([0,150,225,345,500],[1,1,.77,.14,0]))
    if i==17:
        rub=smooth(np.clip(level(110,440)-level(580,2200)-9,0,18),1.9)*region
        z*=amp(-rub[:,None]*curve([0,350,550,780],[1,1,.34,0]))

def process(y,fs,i,start,full_floor=None):
    # Low pressure outside the voice band identifies bumps in these takes.
    # Retain the raw signal only where handling noise was established.
    damaged=i in MUFFLED and any(start<r+1 and start+len(y)/fs>l-1 for l,r in MUFFLED[i])
    if damaged:
        sub=signal.sosfiltfilt(signal.butter(6,84,fs=fs,output='sos'),y)
    y=front_end(y,fs,i)
    hop=fs//100
    n=hop*4
    f=fft.rfftfreq(n,1/fs).astype('f')
    win=signal.windows.hann(n,sym=False).astype('f')
    buf=np.pad(y,(n//2,n//2+(-len(y))%hop),mode='reflect')
    frames=np.lib.stride_tricks.sliding_window_view(buf,n)[::hop]
    z=fft.rfft(frames*win)
    t=start+np.arange(len(z))*hop/fs
    def level(a,b):
        return db(np.sum(abs(z[:,f.searchsorted(a):f.searchsorted(b)])**2,axis=1)*(2/(n*(win@win))))
    def curve(hz,d):
        return np.interp(f,hz,d).astype('f')
    if i in FAN|HUM:
        floor=floor_profile(z)
        if full_floor is not None:
            floor=np.minimum(floor,full_floor*3)
            floor=.75*floor+.25*full_floor
        amount=curve([0,120,300,900,2500,4000,7000,11500,19000],[17,17,15,14,13,12,11,10,8])
        noise_reduce(z,floor,amount*(.72 if i in HUM else 1.16))
        z*=amp(curve([0,200,420,950,1700,3200,5400,8000,11500,16000],
                    [0,0,-.8,0,1.3,1.35,.3,-.5,-.85,-1.0]))
    if damaged:
        pressure=db(nd.uniform_filter1d(np.pad(sub**2,(0,n)),hop*4)[::hop][:len(t)])
        buf=level(125,475)
        high=level(2400,6700)
        body=level(600,2200)
        # Abrupt broadband impacts, or wind blasts with most of their energy
        # below 85 Hz, even when leakage reaches the middle of the voice band.
        if i!=17:
            ceiling=-31 if i==69 else -28
            hit=np.clip((pressure-ceiling)*.99,0,16)
            hit=np.maximum(hit,np.clip((pressure-body-12)*.54,0,9)*expit((pressure+32)/2))
            if i==69:
                hit=np.maximum(hit,np.clip((high+29)*.68,0,16))
        else:
            # A separate damaged section has strong rubbing sounds centered
            # on 200-450 Hz. Distinguish voiced notes from broadband impacts.
            p=abs(z[:,4:25])**2
            tones=np.max(p,1)/(np.sum(p,1)+1.e-10)
            friction=expit((.34-tones)*26)
            hit=np.maximum(np.clip((pressure+45)*.72,0,12),
                           np.clip((buf+36)*.75,0,15)*friction)
            hit=np.maximum(hit,np.clip((high+49)*.68,0,13)*friction)
            hit=np.maximum(hit,np.clip((buf-body-12)*.56,0,14)*expit((buf+40)/3))
        area=np.zeros(len(t))
        for l,r in MUFFLED[i]:
            area=np.maximum(area,np.clip(np.minimum(t-l,r-t)/.6,0,1))
        hit=smooth(nd.maximum_filter1d(hit,5),1.7)*area
        correction(z,f,t,i,level,curve)
    if i==42:
        z*=amp(curve([0,160,285,395,520,850,1300,1910,2900,4050,6400,9000,14000],
                     [0,0,-1.5,-3.5,-2.1,.3,1.4,2.2,1.2,2.3,3.8,2.9,0]))
    # Set an approximate pre-compressor reference; integrated adjustment is last.
    z*=amp({3:0,4:0,17:4,69:11,42:-7,62:12}.get(i,13))
    voice=level(165,4300)
    bass=level(80,160)
    low=smooth(np.clip(bass-voice+1,0,16),1.7)
    z*=amp(-low[:,None]*curve([0,115,160,210,280],[1,1,.75,.25,0]))
    if i in FAN|HUM:
        ref=nd.maximum_filter1d(level(150,8800),13)
        reduction=smooth(np.clip((-38-ref)*.67,0,7),4)
        z*=amp(-reduction[:,None])
    hi=level(4600,11500)
    sib=smooth(np.minimum(8,1.4*np.logaddexp(0,(hi+28)/2.1)),1.2)
    z*=amp(-sib[:,None]*curve([0,2500,3300,4900],[0,0,.32,1]))
    # Smooth level changes with lookahead. Do not raise pauses or quiet room noise.
    lev=level(150,10800)
    held=nd.maximum_filter1d(smooth(lev,1.25),15)
    soft=2.8*expit((-held-25)/3)*expit((held+43)/3)
    comp=soft-1.24*np.logaddexp(0,(held+16.6)/2.6)
    z*=amp(smooth(comp,4.4)[:,None])
    if damaged:
        if i==17:
            # A gentle secondary ride brings up quiet syllables under the
            # rustle without boosting the original codec dropout.
            low=nd.maximum_filter1d(level(150,2250)-hit,24)
            ride=smooth(np.clip((-22-low)*.58,0,7)*expit((low+51)/3),6)
            hit-=ride*area
        z*=amp(-hit[:,None])
    out=np.zeros(n+(len(z)-1)*hop,dtype='f')
    frames=fft.irfft(z)*win
    for j in range(4):
        d=frames[j::4].ravel()
        out[j*hop:j*hop+len(d)]+=d
    return out[n//2:n//2+len(y)]/1.5

def ceiling(x,fs):
    size=round(fs/2000)
    z=np.pad(x,(0,-len(x)%size))
    pk=abs(z.reshape(-1,size)).max(axis=1)
    trim=.38*np.logaddexp(0,(db(pk**2)+2.25)/.38)
    fast=smooth(nd.maximum_filter1d(trim,23),2.7)
    tail=smooth(nd.maximum_filter1d(trim,84,origin=25),14.5)
    ramp=np.maximum(fast,.82*tail)
    return x*amp(-np.interp(np.arange(len(x)),np.arange(len(ramp))*size+size//2,ramp))

def render(src,dst,fs,i):
    assert i in FAN|HUM|OVERLOAD|MUFFLED.keys()
    length=len(src)
    step=fs*25
    floor=None
    if i in FAN|HUM:
        def section(a):
            x=front_end(src[a:a+fs*12].copy(),fs,i)
            n=fs//100*4
            win=signal.windows.hann(n,sym=False).astype('f')
            frames=np.lib.stride_tricks.sliding_window_view(x,n)[::fs//100]
            return floor_profile(fft.rfft(frames*win))
        floor=np.median([section(int(s*fs)) for s in np.linspace(4,length/fs-15,11)],axis=0)
    # Overlap includes all time-domain filtering and envelope lookahead.
    def run(a):
        b=min(length,a+step)
        l=max(a-3*fs,0)
        r=min(length,b+3*fs)
        dst[a:b]=process(src[l:r].copy(),fs,i,l/fs,floor)[a-l:b-l]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,range(0,length,step)))
    dst.flush()

def master(src,dst,fs,makeup):
    step=fs*25
    def run(a):
        b=min(len(src),a+step)
        l=max(a-fs,0)
        r=min(len(src),b+fs)
        dst[a:b]=ceiling(src[l:r]*amp(makeup),fs)[a-l:b-l]
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(run,range(0,len(src),step)))
    dst.flush()
