"""Main result again, with none of our model or reader code: pulse2percept's own
pictures and a reader that adds noise to every point. Prints the share kept."""
import json, os, sys, warnings
import numpy as np
from pulse2percept.models.retina import AxonMapModel
from pulse2percept.implants.retina import ArgusII
warnings.filterwarnings('ignore')
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); sys.path.insert(0, os.path.join(ROOT, 'science'))
from alphabets import latin, pool
# typed again from Beyeler et al. 2019, Tables 2 and 3
T = {1: (410, 1190, -651, -707, -49.3, (14.0, 2.40)), 2: (315, 500, -1331, -850, -28.4, (16.2, 1.38)),
     3: (144, 1414, -2142, 102, -53.9, (17.7, 1.45)), 4: (437, 1420, -1807, 401, -22.1, (16.3, 2.37))}


def pictures(k, A):
    r, l, x, y, t, od = T[k]
    m = AxonMapModel(ArgusII(), rho=r, lam=l, xrange=(-30, 30), yrange=(-22, 22), step=.5, implant_position=(x, y),
                     implant_rotation=t, loc_od=od, meridian_blend=0, ignore_pickle=True, axon_pickle='/tmp/ax.pkl', verbose=False)
    m.build()
    X = np.stack([np.asarray(m.predict_percept(a.astype(float)).data).ravel() for a in A]).astype(np.float32)
    X /= X.max(1, keepdims=True)
    return X[:, X.max(0) > 1e-4]


def tolerance(X, seed, n=20000):
    q, G, rng = (X**2).sum(1), X @ X.T, np.random.default_rng(seed)
    N = np.concatenate([rng.standard_normal((2000, X.shape[1]), dtype=np.float32) @ X.T for _ in range(n // 2000)])
    lo, hi = .3, 10.
    for _ in range(16):
        s = (lo * hi)**.5
        a = np.mean([np.mean(np.argmin(q - 2 * (G[i] + s * N), 1) == i) for i in range(26)])
        lo, hi = (s, hi) if a > .723 else (lo, s)
    return (lo * hi)**.5


if __name__ == '__main__':
    r = json.load(open(os.path.join(ROOT, 'results', 'main.json'))); P, L = pool(), latin(); kept = {'shared': [], 'latin': []}
    for k in T:
        own = tolerance(pictures(k, P[r['sets'][f'personal{k}']]), 1)
        kept['shared'].append(tolerance(pictures(k, P[r['sets'][f'shared_without{k}']]), 2) / own)
        kept['latin'].append(tolerance(pictures(k, L), 3) / own)
    for a, v in kept.items():
        print(a, np.round(v, 3), 'mean', round(float(np.mean(v)), 3), 'published', round(r['mean_kept'][a], 3))
        assert abs(np.mean(v) - r['mean_kept'][a]) < .01
