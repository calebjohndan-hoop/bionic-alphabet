"""Scores every saved set from the broken-electrode tests again: finer pictures, fresh
noise and a reader written separately from science/reader.py."""
import json, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(__file__), '..'); sys.path.insert(0, os.path.join(ROOT, 'science'))
from axonmap import EYES, Eye
from alphabets import latin, pool

load = lambda n: json.load(open(os.path.join(ROOT, 'results', n)))
P, L = pool(), latin(); E = {k: Eye(**p, step=.5) for k, p in EYES.items()}


def limit(X, rng, n=400):
    """Noise at which picking the nearest picture is right 72.3% of the time."""
    q, r = np.linalg.qr(X.astype(float).T); T = r.T            # the 26 pictures in 26 numbers each
    who = np.repeat(np.arange(26), n); N = rng.standard_normal((len(who), T.shape[1]))
    good = lambda s: (((T[who] + s * N)[:, None] - T[None])**2).sum(2).argmin(1) == who
    if good(1e-3).mean() <= .723: return 0.
    lo, hi = 1e-3, 30.
    for _ in range(14):
        m = (lo * hi)**.5
        if good(m).mean() > .723: lo = m
        else: hi = m
    return (lo * hi)**.5


main = load('main.json')['sets']; rng = np.random.default_rng(424242); out = []
for a, b in zip(load('broken.json')['rows'], load('electrodes_known.json')):
    if not a['personal']: continue
    on = np.zeros(60); on[a['on']] = 1; see = lambda A: E[a['eye']].see(A * on)
    own = limit(see(P[a['set']]), rng)
    out.append([limit(see(X), rng) / own for X in (P[b['set']], P[main[f"shared_without{a['eye']}"]], L)])
got = np.mean(out, 0); want = load('broken_summary.json')['groups']['all']
print('electrodes known, shared, letters:', got.round(3), 'published', [round(want[k], 3) for k in ('electrodes_known', 'shared', 'latin')])
assert abs(got - [want[k] for k in ('electrodes_known', 'shared', 'latin')]).max() < .02
