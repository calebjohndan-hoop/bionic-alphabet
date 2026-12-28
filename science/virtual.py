"""Which measurement of a person matters most? 40 made-up eyes. Writes results/virtual.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import latin, pool
from reader import gram, tolerance, d2, pick
from study import OUT, Z

KEYS = ['rho', 'lam', 'x', 'y', 'rot']
P, L = pool(), latin()
lo = {k: min(e[k] for e in EYES.values()) for k in KEYS}; hi = {k: max(e[k] for e in EYES.values()) for k in KEYS}
avg = {k: float(np.mean([e[k] for e in EYES.values()])) for k in KEYS}
od = tuple(np.mean([e['od'] for e in EYES.values()], 0)); avg['od'] = od


def design(p, s):
    X = Eye(**p, step=1.0).see(P)  # one-degree grid, four times faster than the main study
    X = X[:, X.max(0) > 1e-3]  # leave out points nothing ever lights
    G = X @ X.T; D = d2(G)
    for _ in range(2):
        S, _ = pick([D], [s], restarts=6); s = tolerance(G[np.ix_(S, S)].astype(float), Z)
    return S, s, G.astype(float)


def finish(rows):
    names = ['latin', 'shared_all', 'wrong_all', 'wrong_rho', 'wrong_lambda', 'wrong_position']
    kept = {n: [r[n] / r['personal'] for r in rows] for n in names}
    s = {n: {'mean': float(np.mean(k)), 'min': float(np.min(k)), 'max': float(np.max(k)),
             'se': float(np.std(k, ddof=1) / np.sqrt(len(k)))} for n, k in kept.items()}
    json.dump({'summary': s, 'rows': rows}, open(os.path.join(OUT, 'virtual.json'), 'w'), indent=1)
    print(json.dumps(s, indent=1))


if __name__ == '__main__':
    t = time.time(); rng = np.random.default_rng(11); rows = []
    main = json.load(open(os.path.join(OUT, 'main.json'))); allset = np.array(main['sets']['shared_all'])
    Savg, _, _ = design(avg, 1.9)
    part = [int(a) for a in sys.argv[1:3]]  # optional: job number, number of jobs
    for i in range(40):
        v = {k: float(rng.uniform(lo[k], hi[k])) for k in KEYS}; v['od'] = od
        if part and i % part[1] != part[0]: continue
        S, own, G = design(v, 1.9); T = lambda Q: tolerance(G[np.ix_(Q, Q)], Z)
        row = {'eye': v, 'personal': own, 'latin': tolerance(gram(Eye(**v, step=1.0).see(L)), Z), 'shared_all': T(allset), 'wrong_all': T(Savg)}
        for name, ks in {'wrong_rho': ['rho'], 'wrong_lambda': ['lam'], 'wrong_position': ['x', 'y', 'rot']}.items():
            w = dict(v); w.update({k: avg[k] for k in ks}); row[name] = T(design(w, own)[0])
        rows.append(row)
        print(i, round(time.time() - t), flush=True)
    if part:
        json.dump(rows, open(f'/tmp/virtual_{part[0]}.json', 'w')); sys.exit()
    finish(rows)
    print('seconds', time.time() - t)
