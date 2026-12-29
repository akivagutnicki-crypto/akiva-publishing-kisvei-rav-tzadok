"""Repair impulsive, periodically recurring digital joins in mono speech."""
import numpy as np
from scipy import signal as sg, ndimage as ndi
from scipy.linalg import solve_toeplitz


def _candidates(x, fs):
    # Search for impulsive curvature relative to its local background. Keep only
    # well isolated events. The final pass also checks much fainter events.
    w = max(4, int(fs / 1000))
    step = w * 20000
    hits = []
    for start in range(0, len(x), step):
        v = np.abs(np.diff(x[start:start + step + 2], n=2))
        a = v[:len(v)//w*w].reshape(-1, w)
        if len(a) < 32:
            continue
        peak = a.max(axis=1)
        floor = ndi.uniform_filter1d(peak, 13)
        idx = sg.find_peaks(peak / np.maximum(floor, 1e-7),
                            height=3.8, distance=70)[0]
        idx = idx[peak[idx] > 0.00012]
        hits.append(start + idx*w + a[idx].argmax(axis=1) + 1)
    return np.concatenate(hits) if hits else np.empty(0, dtype=np.int64)


def detect(x, fs):
    """Return sorted sample centers. Require strong evidence for both the
    repetition period and the local phase before considering any repair."""
    empty = np.empty(0, dtype=np.int64)
    if fs < 8000 or len(x) < fs*32:
        return empty
    hit = _candidates(x, fs)
    if len(hit) < 10:
        return empty
    # Search for peaks in the lag histogram near the two-second frame interval.
    lo, hi = int(1.8*fs), int(2.2*fs)
    gaps = np.concatenate([hit[k:] - hit[:-k] for k in range(1, 34)])
    hist = np.bincount(gaps[(gaps >= lo) & (gaps < hi)]-lo, minlength=hi-lo)
    counts = np.convolve(hist, np.ones(11), mode="same")
    mode = counts.argmax()
    if counts[mode] < max(9, 14*counts.mean(), len(hit)*.014):
        return empty
    z = np.arange(max(0, mode-5), min(len(hist), mode+6))
    period = round(lo + np.average(z, weights=hist[z]))
    # Find grid phase again at each splice. A predicted site needs at least
    # three strongly supported neighbors within about 16 s of the local grid.
    base = hit[:, None] + period * np.arange(-8, 9)
    j = np.searchsorted(hit, base)
    err = np.minimum(abs(hit[j.clip(max=len(hit)-1)] - base),
                     abs(hit[(j-1).clip(min=0)] - base))
    grid = np.sort(base[(err <= 6).sum(axis=1) >= 4].ravel())
    margin = round(fs*.018)
    grid = grid[(grid > margin) & (grid < len(x)-margin)]
    if not len(grid):
        return empty
    groups = np.split(grid, np.flatnonzero(np.diff(grid)>12)+1)
    centers = np.array([int(np.rint(np.median(g))) for g in groups if len(g)>=3], dtype=np.int64)
    hp = sg.butter(4, min(4200., fs*.24), fs=fs, btype='high', output='sos')
    keep = []
    for i in range(0, len(centers), 256):
        c = centers[i:i+256]
        raw = x[c[:, None] + np.arange(-margin, margin)]
        h = sg.sosfiltfilt(hp, raw)
        r, t = round(fs*.0013), round(fs*.0051)
        center = np.max(abs(h[:, margin-7:margin+8]), axis=1)
        bg = .5 * (h[:, margin-t:margin-r]**2 + h[:, margin+r:margin+t]**2)
        keep.append(c[center > np.maximum(2e-5, 2.8 * np.sqrt(bg.mean(axis=1)))])
    return np.concatenate(keep) if keep else empty


def _predict(v, n, order):
    # Hann-tapered autocorrelation, with diagonal loading for stability.
    v = v.astype(np.float64)
    w = v * np.hanning(len(v))
    r = np.correlate(w, w, 'full')[len(w)-1:len(w)+order]
    if r[0] < 1e-12:
        return np.zeros(n)
    r[0] *= 1.000003
    den = np.r_[1., -solve_toeplitz(r[:-1], r[1:])]
    zi = sg.lfiltic([1.], den, v[::-1][:order])
    return sg.lfilter([1.], den, np.zeros(n), zi=zi)[0]


def restore(y, start, centers, fs):
    """Patch a writable mono chunk in place. Include 20 ms of side padding."""
    d, w, order = round(fs*.00127), round(fs*.01723), round(fs*.0014)
    fade = np.sin(np.linspace(0, np.pi/2, 2*d))**2
    i, j = np.searchsorted(centers, [start+w, start+len(y)-w+1])
    for k in centers[i:j]:
        p = int(k)-start
        left, right = y[p-w:p-d], y[p+d:p+w][::-1]
        blend = _predict(left, 2*d, order)*(1-fade) + _predict(right, 2*d, order)[::-1]*fade
        if np.isfinite(blend).all() and abs(blend).max() <= min(1., 1.2*abs(y[p-w:p+w]).max()):
            y[p-d:p+d] = blend
