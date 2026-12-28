"""Axon map model of what a person sees through an epiretinal implant.

Written from the published equations:
  Jansonius et al. 2009 (nerve fibre paths), Watson 2014 (degrees to retina),
  Beyeler et al. 2019 (electrode and fibre spread).
tests/test_model.py compares the output with the pulse2percept package.
"""
import ctypes, os, subprocess, tempfile
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
XR, YR, STEP = (-30, 30), (-22, 22), 0.5

# Beyeler et al. 2019, Tables 2 and 3
EYES = {
    1: dict(rho=410, lam=1190, x=-651, y=-707, rot=-49.3, od=(14.0, 2.40)),
    2: dict(rho=315, lam=500, x=-1331, y=-850, rot=-28.4, od=(16.2, 1.38)),
    3: dict(rho=144, lam=1414, x=-2142, y=102, rot=-53.9, od=(17.7, 1.45)),
    4: dict(rho=437, lam=1420, x=-1807, y=401, rot=-22.1, od=(16.3, 2.37)),
}


def dva_to_ret(x, y):
    """Visual angle (deg) to distance on the retina (um), Watson 2014 Eq. A5."""
    r = np.hypot(x, y)
    th = np.arctan2(y, x)
    um = 1e3 * (0.268 * r + 3.427e-4 * r**2 - 8.3309e-6 * r**3)
    return um * np.cos(th), -um * np.sin(th)  # the eye turns the image upside down


def fibre(phi0, od, n=500, rmax=50.0):
    """One nerve fibre bundle, leaving the optic disc at angle phi0 (deg)."""
    r = np.linspace(0, rmax, n)
    if phi0 > 0:
        b = np.exp(-1.9 + 3.9 * np.tanh(-(phi0 - 121) / 14))
        c = 1.9 + 1.4 * np.tanh((phi0 - 121) / 14)
    else:
        b = -np.exp(0.5 + 1.5 * np.tanh(-(-phi0 - 90) / 25))
        c = 1.0 + 0.5 * np.tanh((-phi0 - 90) / 25)
    phi = np.deg2rad(phi0 + b * r**c)
    x, y = r * np.cos(phi), r * np.sin(phi)
    cross = np.where(y < 0 if phi0 > 0 else y > 0)[0]
    if cross.size:
        x, y = x[:cross[0]], y[:cross[0]]
    xf, yf = x + od[0], y.copy()
    k = x > -od[0]
    yf[k] = y[k] + od[1] * (xf[k] / od[0]) ** 2
    return np.stack([xf, yf], 1)


def electrodes(eye):
    """Argus II: 6 rows (A to F) by 10 columns, 575 um apart. Rows run A1..A10, B1.."""
    xs = (np.arange(10) - 4.5) * 575.0
    ys = (np.arange(6) - 2.5) * 575.0
    gx, gy = np.meshgrid(xs, ys)
    t = np.deg2rad(eye['rot'])
    x = gx.ravel() * np.cos(t) - gy.ravel() * np.sin(t) + eye['x']
    y = gx.ravel() * np.sin(t) + gy.ravel() * np.cos(t) + eye['y']
    return np.stack([x, y], 1)


def grid(step=STEP):
    gx = np.arange(XR[0], XR[1] + step / 2, step)
    gy = np.arange(YR[0], YR[1] + step / 2, step)
    return gx, gy


C_SRC = r'''
#include <stdlib.h>
/* picture = strongest summed electrode drive along the fibre of each pixel */
void percepts(const float*S,long nseg,const long*start,long npix,long nel,
              const float*A,long nglyph,float*out){
  #pragma omp parallel
  { float*v=malloc(sizeof(float)*(nseg+1));
    #pragma omp for schedule(dynamic,4)
    for(long g=0;g<nglyph;g++){
      const float*a=A+g*nel;
      for(long p0=0;p0<npix;p0+=64){
        long p1=p0+64<npix?p0+64:npix, s0=start[p0], m=start[p1]-s0;
        for(long s=0;s<m;s++) v[s]=0;
        for(long e=0;e<nel;e++) if(a[e]!=0){
          const float*r=S+e*nseg+s0; const float w=a[e];
          for(long s=0;s<m;s++) v[s]+=w*r[s];
        }
        for(long p=p0;p<p1;p++){
          float best=0;
          for(long s=start[p]-s0;s<start[p+1]-s0;s++) best=v[s]>best?v[s]:best;
          out[g*npix+p]=best;
        }
      }
    }
    free(v);
  }
}
/* share of noisy trials where symbol i is still the best match (same label) */
void hits(const double*base,const double*noise,double sigma,const long*lab,long n,long rows,long trials,double*ok){
  #pragma omp parallel for
  for(long i=0;i<rows;i++){
    const double*b=base+i*n; long c=0;
    for(long t=0;t<trials;t++){
      const double*z=noise+t*n; long k=0; double m=-1e300;
      for(long j=0;j<n;j++){ double v=b[j]+sigma*z[j]; if(v>m){m=v;k=j;} }
      c+=lab[k]==lab[i];
    }
    ok[i]=(double)c/trials;
  }
}
'''


def _lib():
    d = os.path.join(tempfile.gettempdir(), 'bionic_alphabet_v4')
    os.makedirs(d, exist_ok=True)
    so, c = os.path.join(d, 'p.so'), os.path.join(d, 'p.c')
    if not os.path.exists(so):
        open(c, 'w').write(C_SRC)
        subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math',
                               '-fopenmp', '-shared', '-fPIC', c, '-o', so, '-lm'])
    L = ctypes.CDLL(so)
    f = np.ctypeslib.ndpointer(np.float32, flags='C')
    n = ctypes.c_long
    L.percepts.argtypes = [f, n, np.ctypeslib.ndpointer(np.int64, flags='C'), n, n, f, n, f]
    d = np.ctypeslib.ndpointer(np.float64, flags='C')
    L.hits.argtypes = [d, d, ctypes.c_double, np.ctypeslib.ndpointer(np.int64, flags='C'), n, n, n, d]
    return L


class Eye:
    """One retina with an implant. see(patterns) returns pictures."""

    def __init__(self, rho, lam, x, y, rot, od, step=STEP, min_sens=1e-3):
        p = dict(rho=rho, lam=lam, x=x, y=y, rot=rot, od=od)
        self.p = p
        self.gx, self.gy = grid(step)
        self.shape = (len(self.gy), len(self.gx))
        X, Y = np.meshgrid(self.gx, self.gy)
        px, py = dva_to_ret(X.ravel(), Y.ravel())
        B = [fibre(f, od) for f in np.linspace(-180, 180, 1000)]
        B = [b for b in B if len(b) > 10 and b[:, 0].max() >= XR[0] and b[:, 0].min() <= XR[1]
             and b[:, 1].max() >= YR[0] and b[:, 1].min() <= YR[1]]
        B = [np.stack(dva_to_ret(b[:, 0], b[:, 1]), 1) for b in B]
        off = np.concatenate([[0], np.cumsum([len(b) for b in B])])
        flat = np.concatenate(B)
        d0, seg = cKDTree(flat).query(np.stack([px, py], 1))
        which = np.searchsorted(off, seg, side='right') - 1
        arc = np.concatenate([np.concatenate([[0], np.cumsum(np.hypot(*np.diff(b, axis=0).T))]) for b in B])
        smax = np.sqrt(-2 * lam**2 * np.log(min_sens))
        E = electrodes(p)
        rows, start = [], [0]
        for i in range(len(px)):
            lo = off[which[i]]
            k = np.arange(seg[i], lo - 1, -1)
            s = d0[i] + arc[seg[i]] - arc[k]
            keep = s < smax
            k, s = k[keep], s[keep]
            rows.append(np.column_stack([flat[k], np.exp(-s**2 / (2 * lam**2))]))
            start.append(start[-1] + len(k))
        R = np.concatenate(rows)
        d2 = (R[:, 0:1] - E[:, 0])**2 + (R[:, 1:2] - E[:, 1])**2
        S = (np.exp(-d2 / (2 * rho**2)) * R[:, 2:3]).astype(np.float32)
        near = S.max(1) > 1e-4  # drop fibre pieces no electrode can reach
        self.start = np.concatenate([[0], np.cumsum(near)])[np.array(start)].astype(np.int64)
        self.S = np.ascontiguousarray(S[near].T)
        self.E = E

    def see(self, A, scale=True):
        """A: (n, 60) electrode levels 0 to 1. Returns (n, pixels) pictures, peak 1."""
        A = np.ascontiguousarray(np.atleast_2d(A), np.float32)
        out = np.zeros((len(A), len(self.start) - 1), np.float32)
        _lib().percepts(self.S, self.S.shape[1], self.start, out.shape[1], A.shape[1], A, len(A), out)
        if scale:
            out /= np.maximum(out.max(1, keepdims=True), 1e-9)
        return out
