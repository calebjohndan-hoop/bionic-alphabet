"""Does one alphabet survive real numbers of broken electrodes?
Follows "A second plan" in ANALYSIS.md. Writes results/broken.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import latin, pool
from reader import TARGET, gram, draws, tolerance, hits, d2, pick
from study import OUT, Z

# electrodes in use, da Cruz et al. 2013, Table 1, everyone with a number listed
COUNTS = [37, 53, 40, 14, 54, 5, 20, 18, 21, 30, 26, 28, 60, 56, 60, 60, 29, 37, 11, 51, 6, 40, 29, 36]


def best(G, D, s):
    for _ in range(3):
        S, _ = pick([D], [s], restarts=6)
        s = tolerance(G[np.ix_(S, S)], Z)
        if s < .01: break
    return S, s


def works(G):
    return hits(G, 1e-3, Z).mean() > TARGET


if __name__ == '__main__':
    t = time.time(); P, L = pool(), latin(); rng = np.random.default_rng(2026)
    sets = json.load(open(os.path.join(OUT, 'main.json')))['sets']; rows = []
    for k, p in EYES.items():
        e = Eye(**p, step=1.0); S0 = np.array(sets[f'shared_without{k}'])
        for c in COUNTS:
            on = np.zeros(60); on[rng.choice(60, c, replace=False)] = 1
            G = gram(e.see(P * on)); GL = gram(e.see(L * on)); GS = G[np.ix_(S0, S0)]
            tol = lambda g: tolerance(g, Z) if works(g) else 0.0
            S, s = best(G, d2(G), max(tol(GS), .2))
            own = s if works(G[np.ix_(S, S)]) else 0.0
            rows.append({'eye': k, 'working': c, 'on': np.nonzero(on)[0].tolist(), 'latin': tol(GL),
                         'shared': tol(GS), 'personal': own, 'set': S.tolist()})
            r = rows[-1]; print(k, c, *(round(r[a], 3) for a in ('latin', 'shared', 'personal')), round(time.time() - t), flush=True)
            json.dump({'counts': COUNTS, 'rows': rows}, open(os.path.join(OUT, 'broken.json'), 'w'))
