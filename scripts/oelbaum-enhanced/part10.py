"""Recreate the approved Part 10 master from its original 44.1 kHz stereo PCM.
Only for source MP3 SHA-256
73e3006a823145b896eba9faa2f0876ff377dca010c35688cacf6043d2ed4850.
The correction lists below refer to that specific recording.
"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from scipy import fft as ft, ndimage as nd, signal as sg
from scipy.interpolate import PchipInterpolator
from scipy.linalg import solve_toeplitz
from scipy.special import expit

fs = 44100
N = 166696751

# Recurring discontinuities in this transfer. Keep the exact original
# selection, excluding sites where there was no measurable click.
_grid = np.array([(193 + i*76 + 9670*j)*1152 + 216
                  for j in range(15) for i in range(128)])
ids = np.delete(_grid, [0, 4, 8, 13, 15, 16, 28, 40, 64, 77, 79, 83, 86, 87, 93, 98, 104, 106, 109, 110, 112, 119, 121, 124,
139, 142, 147, 168, 169, 181, 193, 198, 203, 217, 220, 222, 223, 225, 232, 236, 240, 256, 257, 260, 261,
263, 274, 285, 286, 295, 298, 304, 308, 312, 314, 322, 326, 339, 349, 351, 356, 360, 370, 375, 384, 388,
389, 394, 398, 403, 404, 407, 413, 415, 422, 436, 440, 441, 459, 462, 464, 465, 481, 489, 491, 495, 496,
497, 498, 506, 512, 520, 524, 540, 559, 561, 562, 563, 565, 571, 578, 580, 582, 584, 589, 591, 595, 597,
605, 609, 617, 625, 630, 639, 640, 642, 643, 653, 654, 659, 671, 675, 683, 708, 711, 744, 756, 765, 768,
777, 786, 790, 794, 798, 801, 802, 803, 807, 810, 816, 819, 824, 833, 834, 838, 846, 853, 862, 864, 865,
869, 876, 885, 891, 893, 896, 899, 900, 911, 914, 915, 917, 922, 928, 940, 944, 954, 955, 956, 973, 981,
982, 987, 992, 997, 999, 1005, 1006, 1009, 1010, 1021, 1022, 1024, 1027, 1032, 1037, 1039, 1040, 1041,
1048, 1063, 1065, 1067, 1068, 1073, 1078, 1091, 1099, 1106, 1115, 1118, 1124, 1135, 1139, 1141, 1149,
1152, 1154, 1159, 1165, 1187, 1189, 1190, 1193, 1210, 1211, 1217, 1223, 1225, 1232, 1235, 1241, 1242,
1248, 1265, 1277, 1279, 1280, 1286, 1288, 1289, 1292, 1294, 1297, 1306, 1311, 1314, 1317, 1320, 1328,
1338, 1345, 1350, 1352, 1358, 1374, 1380, 1389, 1392, 1393, 1395, 1406, 1408, 1410, 1432, 1444, 1461,
1465, 1472, 1479, 1480, 1481, 1497, 1504, 1509, 1514, 1529, 1533, 1536, 1537, 1541, 1546, 1548, 1549,
1577, 1578, 1581, 1590, 1613, 1617, 1619, 1621, 1641, 1645, 1664, 1665, 1670, 1671, 1672, 1679, 1716,
1760, 1774, 1781, 1792, 1793, 1795, 1800, 1814, 1836, 1838, 1849, 1851, 1853, 1854, 1861, 1868, 1875,
1891, 1902, 1909, 1910, 1911, 1912, 1913, 1914, 1915, 1916, 1917, 1918, 1919])
# Dropout bounds and adjustments into nearby speech breaks, in samples.
gaps = np.array([
    [3271142, 3275062],
    [8085000, 8090929],
    [12898809, 12904297],
    [17713990, 17720360],
    [22499477, 22503936],
    [22529759, 22536913],
    [23843253, 23847467],
    [28658630, 28661815],
    [33471851, 33480377],
    [33639235, 33643743],
    [38289482, 38294186],
    [43104761, 43110347],
    [44779091, 44783844],
    [47919207, 47926998],
    [52737475, 52743747],
    [54050038, 54052341],
    [55920123, 55923357],
    [57553342, 57560153],
    [58864827, 58870119],
    [63681576, 63685202],
    [67059881, 67063164],
    [68495777, 68499991],
    [73311301, 73316397],
    [74623668, 74627637],
    [78126629, 78133048],
    [78198610, 78203461],
    [82943133, 82949209],
    [87758412, 87765370],
    [89071024, 89073670],
    [89338466, 89342876],
    [93887528, 93891497],
    [98703444, 98707217],
    [100478273, 100482683],
    [103518919, 103523084],
    [108334345, 108340225],
    [111619256, 111623274],
    [113149869, 113158444],
    [114462677, 114467038],
    [117965050, 117972596],
    [119277613, 119282415],
    [122759161, 122763081],
    [123521552, 123524198],
    [128335606, 128339428],
    [133150983, 133155785],
    [133897792, 133902251],
    [137967781, 137973367],
    [142782962, 142788646],
    [144095329, 144097779],
    [145037599, 145042401],
    [147598486, 147605983],
    [148911735, 148913940],
    [152413765, 152420968],
    [153727504, 153730934],
    [156177455, 156181865],
    [158544302, 158547683],
    [163359532, 163363697]
])
plan = np.array([
    [3, -1, 17660629, 4983],
    [4, -1, 22481837, 3886],
    [5, 1, 22584541, 4983],
    [6, 1, 23880542, 2891],
    [10, 1, 38336522, 4131],
    [11, 1, 43120490, 4983],
    [15, 1, 54077478, 980],
    [17, -1, 57521149, 4983],
    [19, 1, 63735917, 3053],
    [20, 1, 67096680, 2710],
    [21, 1, 68522482, 3641],
    [22, -1, 73283077, 3773],
    [24, -1, 78087380, 4983],
    [25, 1, 78242710, 4278],
    [26, 1, 82963762, 4753],
    [27, -1, 87728424, 4983],
    [29, 1, 89359193, 3837],
    [30, 1, 93915311, 2646],
    [31, 1, 98742938, 3200],
    [33, -1, 103482757, 3592],
    [35, -1, 111596765, 2695],
    [38, -1, 117945205, 4983],
    [41, 1, 123559037, 1323],
    [44, 1, 133964432, 3886],
    [45, -1, 137942203, 4983],
    [46, 1, 142803199, 4983],
    [50, 1, 148952307, 1632],
    [51, 1, 152438608, 4983],
    [52, 1, 153753425, 2857],
    [54, 1, 158562236, 2808]
])

def db(z):
    return 10*np.log10(1e-18+z)
def predict(y,n,ord=62):
    y=y.astype(np.float64)
    w=y*np.hanning(len(y))
    r=np.correlate(w,w,'full')[len(w)-1:len(w)+ord]
    if r[0]<1.e-12:return np.zeros(n)
    r[0]*=1.000003
    b=solve_toeplitz(r[:-1],r[1:],check_finite=False)
    pred=sg.lfilter([1],np.r_[1,-b],np.zeros(n),zi=sg.lfiltic([1],np.r_[1,-b],y[::-1][:ord]))[0]
    return pred

def interp(y,d=50):
    # Two extrapolations from independent context. Fade between the predictions.
    u=y[:len(y)//2-d]
    v=y[len(y)//2+d:][::-1]
    a=predict(u,d*2);b=predict(v,d*2)[::-1]
    w=np.linspace(0,1,2*d)
    c=np.sin(.5*np.pi*w)**2
    mix=a*(1-c)+b*c
    return mix

def fade(n):return np.sin(np.linspace(0,np.pi*.5,n))**2

def fix(y,start):
    y=y.copy()
    for j,(u,v) in enumerate(gaps):
        a=u-start;b=v-start
        if a<1000 or b>len(y)-1000 or j==40:continue
        # taper splice boundaries in the original, preserving phonemes 
        w=round(.0065*fs)
        y[a-w:a+38]*=fade(w+38)[::-1]
        y[b-38:b+w]*=fade(w+38)
        y[a+38:b-38]=0.
    for j,direction,pt,mv in plan:
        a,b=gaps[j]-start;p=pt-start;w=round(.014*fs)
        if min(a,b,p)<=w or max(a,b,p)>=len(y)-w:continue
        if direction>0:
            y[b-mv:p-mv]=y[b:p].copy()
            y[p-mv-w:p-mv]*=fade(w)[::-1]
            y[p-mv:p]=0
            y[p:p+w]*=fade(w)
        else:
            y[p+mv:a+mv]=y[p:a].copy()
            y[p-w:p]*=fade(w)[::-1]
            y[p:p+mv]=0
            y[p+mv:p+mv+w]*=fade(w)
    return y

def gain(v):return np.exp(v*(np.log(10.)/20.))

def smooth(x,k):return nd.gaussian_filter1d(x,k,mode='nearest')

def ease(v):return np.sin(.5*np.pi*np.clip(v,0,1))**2

def duck(t,a,b,c,d,g):
    return g*ease((t-a)/(b-a))*ease((d-t)/(d-c))

def edit(x, a, b, pred):
    y=(x[a:b,0] + x[a:b,1]) * np.float32(.5)
    d=pred.shape[1]//2
    keep=(ids>a+d)&(ids<b-d)
    y[ids[keep,None]-a+np.arange(-d,d)]=pred[keep]
    # Local level envelopes only around specific sounds
    for t0,t1,t2,t3,dbs in [
    (5.46,5.62,5.998,6.15,-100),(8.51,8.67,8.89,9.025,-13),(9.003,9.025,9.104,9.38,-3.2),
    (958.575,958.61,958.69,958.735,-16),(977.894,977.929,978.002,978.047,-27),
    (1344.835,1344.874,1344.927,1344.99,-17),(2390.488,2390.52,2390.578,2390.626,-14),
    (2392.63,2392.666,2392.706,2392.75,-10),(2512.57,2512.612,2512.688,2512.754,-33),
    (2512.914,2512.949,2513.003,2513.080,-33),(2783.378,2783.439,2783.727,2783.796,-99),
    (3608.764,3608.799,3608.837,3608.872,-15),(3769.838,3770.07,3772.7,3773.65,-5.8),
    (3771.17,3771.235,3771.55,3771.72,-12),(3772.712,3773.088,3773.679,3773.745,-17),
    (3773.643,3773.69,3774.35,3774.45,-100)]:
        j=max(a,round(t0*fs));k=min(b,round(t3*fs))
        if j<k:y[j-a:k-a]*=gain(duck(np.arange(j,k)/fs,t0,t1,t2,t3,dbs))
    return fix(y,a)
hop=441
nw=hop*6
wind=sg.windows.hann(nw,sym=False).astype('f')
f=ft.rfftfreq(nw,1/fs).astype('f')

def grid(freq,vals):
    return PchipInterpolator(np.log(freq),vals)(np.log(np.clip(f,freq[0],freq[-1]))).astype('f')

def stft(y):
    xp=np.pad(y,(nw//2,nw//2+(-len(y))%hop),mode='reflect')
    data=np.lib.stride_tricks.sliding_window_view(xp,nw)[::hop]
    return ft.rfft(data*wind),len(y)

def istft(z,n):
    out=np.zeros(nw+(len(z)-1)*hop,dtype='f')
    fr=ft.irfft(z)*wind
    for i in range(6):
        q=fr[i::6].ravel()
        out[i*hop:i*hop+len(q)]+=q
    return out[nw//2:nw//2+n]/2.25

def softplus(x,k):return np.logaddexp(0,x/k)*k

def proc(y,a):
    z,n=stft(y)
    t=a/fs+np.arange(len(z))*.01
    def band(l,u):return np.s_[:,np.searchsorted(f,l):np.searchsorted(f,u)]
    def level(z,l=0,u=22051):
        return db(np.sum(abs(z[band(l,u)])**2,axis=1)*(2/(nw*(wind@wind))))
    master=level(z,265,1730)
    rumble=level(z,12,100)
    low=level(z,100,205)
    # highpass and dynamic rumble reduction
    hp=-10*np.log10(1+(104/np.maximum(f,1))**12)
    lfextra=smooth(np.clip(.77*(rumble-master+10.),0.,19)+np.clip(.64*(low-master+1.5),0.,14),1.65)
    lfextra+=np.interp(t,[2783.35,2783.47,2808,2812,3773],[0,1,1,0,0])*smooth(np.clip((rumble+46)*.85,0,15),2)
    lfextra=lfextra.astype('f')
    z*=gain(hp[None,:]-lfextra[:,None]*grid([10,100,130,170,230,300],[1,1,.84,.45,.12,0])[None,:]).astype('f')
    # dark source, tone varies by time
    color=grid([10,100,145,210,300,400,565,700,900,1250,1650,2250,2900,3700,4600,6200,8100,9300,11000],[1,2,4,4.1,.9,-2.7,-5.6,-4.3,-1.2,2.1,5.3,9.4,12.9,13,12.25,14,12.5,8,0])
    early=np.interp(t,[5,150,270,355,500,595,655,705,720,1080,1260,2400,2783,2784,2870,3190,3310,3680,3750,3774],[3.4,3.6,4,4,2.8,3,2,1,0.6,0,0,0,0,.2,.5,.25,.8,.1,-.8,-.8]).astype('f')
    eq=color[None,:]+early[:,None]*grid([10,540,850,1350,2300,3200,4400,6500,9200],[0,0,.45,.8,1,1,.75,.2,.2])
    z*=gain(eq).astype('f')
    # gentle de-essing, restrain only louder fricatives
    s=level(z,3600,9000)
    pres=level(z,1900,3600)
    deess=smooth(np.minimum(10,.76*softplus(s+31.5,2)),.9)
    glare=smooth(np.minimum(7,.55*softplus(pres+27.3,2)),1.65)
    z*=gain(-deess[:,None]*grid([10,2200,3100,4400,7800],[0,0,.32,1,1])-glare[:,None]*grid([10,950,1800,2800,3500,5100],[0,0,.57,1,.67,.05])).astype('f')
    # soft downwards expansion with fricative protection
    lev=level(z,240,9450)
    light=smooth(np.minimum(1,softplus(-48-nd.maximum_filter1d(lev,5),2.5)/17.),2.5)
    z*=gain(-light[:,None]*np.interp(f,[0,200,300,1800,3000,10000],[13,12,9,8,5,5]).astype('f')).astype('f')
    lev=level(z,155,9500)
    # overall envelope - no AGC in pauses
    slow=np.interp(t,[0,8.95,9,2778,2783.60,2783.78,3773,3774],[0,0,0,0,0,-1.45,-1.45,-1.45]).astype('f')
    z*=gain(slow)[:,None].astype('f')
    env=nd.maximum_filter1d(smooth(lev+slow,2.2),11)
    comp= -0.39*softplus(env+21.8,2.8)+1.8*expit((-env-26)/3)*expit((env+46)/2.5)
    comp=smooth(comp,4.1)
    z*=gain(comp)[:,None].astype('f')
    return istft(z,n)

def final_gain(x):return 10**(x/20)

def postprocess(y,start):
    def tone(a,b,c,d,g):
        j=max(start,round(a*fs));k=min(start+len(y),round(d*fs))
        if j>=k:return
        t=np.arange(j,k)/fs
        ramp=lambda v:np.sin(np.pi*.5*np.clip(v,0.,1.))**2
        y[j-start:k-start]*=final_gain(g*ramp((t-a)/(b-a))*ramp((d-t)/(d-c)))
    # local reductions on verified close microphone ticks
    for t in [194.058,2159.56,1034.582,1344.378,1535.533,3199.191,1451.56,2323.409,2774.547,3496.667,999.262,3384.907,3383.28,2889.533,363.378,3222.707,1295.307]:
        tone(t-.028,t-.009,t+.020,t+.043,-17 if t not in [3222.707,1295.307,1344.378] else -22)
    for window in [
    (6.02,6.42,8.49,8.85,-2.8),
    (257.661,257.672,257.683,257.693,-20),(770.925,770.965,771.035,771.085,-22),
    (1344.844,1344.877,1344.908,1344.945,-10),
    (2200.697,2200.749,2200.826,2200.889,-21),
    (2392.218,2392.261,2392.331,2392.386,-20),
    (2390.478,2390.524,2390.568,2390.606,-7.5),
    (2785.119,2785.18,2785.30,2785.35,-9),
    (3015.727,3015.753,3015.78,3015.807,-11.5),
    (3556.562,3556.612,3556.682,3556.744,-21.5),
    (3769.842,3769.857,3769.909,3769.946,-12)]:
        tone(*window)
    return y

def limiter(u):
    # one half-millisecond peak blocks. Predict gain reduction, smooth over a safety plateau.
    k=21
    z=np.pad(u,(0,-len(u)%k))
    peaks=abs(z.reshape(-1,k)).max(axis=1)
    p=20*np.log10(peaks+1e-15)
    gr=np.logaddexp((p+1.9)/.35,0)*.35
    h=nd.maximum_filter1d(gr,23,origin=0)
    lim=nd.gaussian_filter1d(h,2.7,mode='nearest')
    # fast catch, smooth recovery
    tail=nd.gaussian_filter1d(nd.maximum_filter1d(gr,81,origin=27),15.5,mode='nearest')
    gr=np.maximum(lim,tail*.84)
    interp=np.interp(np.arange(len(z)),np.arange(len(gr))*k+10,gr)
    return (z*np.exp(interp*(-np.log(10.)/20)))[:len(u)],(gr>.1).sum(),gr.max()

def render(x, dst):
    """Read stereo float32 PCM and write the enhanced stereo PCM in place to dst."""
    if x.shape != (N, 2) or dst.shape != x.shape or x.dtype != np.float32 or dst.dtype != np.float32:
        raise ValueError("Part 10 requires the original stereo PCM and matching float32 destination")
    if np.shares_memory(x, dst):
        raise ValueError("Provide a separate output array for the enhanced recording")
    # A different recording with the same length would not share these exact silence spans.
    if sum(np.max(abs(x[(a+b)//2-32:(a+b)//2+32])) < .0003 for a,b in gaps) < 40:
        raise ValueError("Part 10 audio does not align with the source edit points")
    selection = ids[:, None] + np.arange(-760, 760)
    patches = (x[selection,0] + x[selection,1]) * np.float32(.5)
    pred = np.array([interp(y,56) for y in patches], dtype='f')
    del patches, selection
    cleaned = np.empty(N, dtype='f')

    def voice(a):
        b = min(N,a+30*fs)
        s,t = max(a-3*fs,0), min(b+3*fs,N)
        y = edit(x,s,t,pred)
        cleaned[a:b] = proc(y,s)[a-s:b-s]

    def finish(a):
        b = min(a+20*fs,N)
        s,e = max(0,a-fs), min(b+fs,N)
        y = postprocess(cleaned[s:e].copy(),s)
        y *= final_gain(4.8)
        w,_,_ = limiter(y)
        dst[a:b,:] = w[a-s:b-s,None]

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(voice,range(0,N,30*fs)))
        list(pool.map(finish,range(0,N,20*fs)))
    # Preserve the original stereo bookends with only gentle gain matching.
    dst[:242550] = x[:242550] * final_gain(1.18)
    dst[3774*fs:] = x[3774*fs:] * final_gain(.85)
    if hasattr(dst, 'flush'):
        dst.flush()
