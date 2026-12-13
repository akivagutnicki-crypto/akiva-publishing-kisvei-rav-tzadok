# Recolour the red series art to the Tzidkas HaTzaddik Vol II blue: lightness matched by quantiles, colour taken from the reference
# at the same lightness; the bright cores of the lights and the gold filigree keep their warm colour.
import numpy as np, sys
from PIL import Image
from skimage import color
ref=color.rgb2lab(np.asarray(Image.open('/tmp/claude-0/cv/tzidkas-hatzaddik-volume-ii-front.png').convert('RGB'))/255.)
# reference: art region only (skip the title block and volume line), i.e. rows 40%-72%, outside nothing bright text
r=ref[int(.42*ref.shape[0]):int(.72*ref.shape[0])].reshape(-1,3)
bins=np.linspace(0,100,51); idx=np.digitize(r[:,0],bins)
lut_a=np.array([np.median(r[idx==i,1]) if (idx==i).sum()>30 else np.nan for i in range(1,52)])
lut_b=np.array([np.median(r[idx==i,2]) if (idx==i).sum()>30 else np.nan for i in range(1,52)])
ok=~np.isnan(lut_a); xs=np.arange(51)[ok]
lut_a=np.interp(np.arange(51),xs,lut_a[ok]); lut_b=np.interp(np.arange(51),xs,lut_b[ok])
rq=np.percentile(r[:,0],np.linspace(0,100,101))
def go(src,dst):
    L=color.rgb2lab(np.asarray(Image.open(src).convert('RGB'))/255.)
    sq=np.percentile(L[...,0][::4,::4],np.linspace(0,100,101))
    Ln=np.interp(L[...,0],sq,rq)
    k=np.clip((Ln/2).astype(int),0,50)
    out=np.stack([Ln,lut_a[k],lut_b[k]],-1)
    # warm cores: where the source is bright and warm, keep its colour (gold lines, centres of the lights)
    chroma=np.hypot(L[...,1],L[...,2])
    w=(np.clip((L[...,0]-38)/20,0,1)*np.clip((chroma-12)/15,0,1))[...,None]
    warm=np.stack([np.maximum(Ln,L[...,0]),L[...,1],L[...,2]],-1)
    rgb=np.clip(color.lab2rgb(out*(1-w)+warm*w),0,1)
    Image.fromarray((rgb*255).astype('uint8')).save(dst)
for n in sys.argv[1:]: go(f'/tmp/claude-0/fix/cov/art_{n}.png',f'/tmp/claude-0/cvb/art_{n}.png'); print(n)
