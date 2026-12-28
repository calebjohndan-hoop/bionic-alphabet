"""Checks that could break the main result. Writes results/checks.json."""
import json, os, sys, time
import numpy as np
from scipy.ndimage import gaussian_filter1d
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import latin, braille, pool
from reader import TARGET, gram, draws, tolerance
from study import run, OUT, Z


def onoff(X):
    return (X > np.exp(-1)).astype(np.float32)


def centred(X, shape=(89, 121)):
    """Move every picture so its centre of brightness is in the middle:
    a reader who gets no help from where on the implant a symbol sits."""
    n = len(X); I = X.reshape(n, *shape); out = np.zeros_like(I)
    yy, xx = np.arange(shape[0]), np.arange(shape[1]); m = I.sum((1, 2))
    cy = np.rint((I.sum(2) @ yy) / m).astype(int); cx = np.rint((I.sum(1) @ xx) / m).astype(int)
    for i in range(n):
        out[i] = np.roll(I[i], (shape[0] // 2 - cy[i], shape[1] // 2 - cx[i]), (0, 1))
    return out.reshape(n, -1)


def midline(X, shape=(89, 121), step=.5, width=1.0):
    """Smooth across the horizontal midline, the default in newer pulse2percept."""
    I = X.reshape(-1, *shape); b = gaussian_filter1d(I, width / step, axis=1, mode='nearest')
    w = np.exp(-np.arange(-22, 22.1, step)**2 / (2 * width**2))[None, :, None]
    O = (I + w * (b - I)).reshape(len(X), -1).astype(np.float32)
    return O / O.max(1, keepdims=True)


def shifted_tolerance(X, shape=(89, 121), px=2, trials=1000, seed=5):
    """The symbol may land up to one degree away in any direction."""
    n = len(X); I = X.reshape(n, *shape)
    T = np.concatenate([np.roll(I, (a, b), (1, 2)).reshape(n, -1) for a in (-px, 0, px) for b in (-px, 0, px)])
    return tolerance(gram(T), draws(len(T), trials, seed), lab=np.tile(np.arange(n), 9))


def summary(rows):
    k = {a: [r[a] / r['personal'] for r in rows] for a in rows[0] if a != 'personal'}
    return {'kept': k, 'mean_kept': {a: float(np.mean(v)) for a, v in k.items()}, 'tolerance': rows}


if __name__ == '__main__':
    t = time.time(); main = json.load(open(os.path.join(OUT, 'main.json'))); P = pool(); out = {}
    pick_ = lambda S: P[np.array(S)]
    base = {'latin': latin(), 'braille': braille()}

    rows, dead = [], []
    for k, p in EYES.items():
        e = Eye(**p)
        A = {**base, 'personal': pick_(main['sets'][f'personal{k}']), 'shared': pick_(main['sets'][f'shared_without{k}'])}
        rows.append({a: float(shifted_tolerance(e.see(v))) for a, v in A.items()})
        rng = np.random.default_rng(100 + k); acc = {a: [] for a in A}
        for _ in range(20):
            on = np.ones(60); on[rng.choice(60, 6, replace=False)] = 0
            for a, v in A.items():
                acc[a].append(tolerance(gram(e.see(v * on)), Z))
        dead.append({a: float(np.mean(v)) for a, v in acc.items()})
    out['unsure_where'] = summary(rows); out['dead_electrodes'] = summary(dead)

    # positions stored in pulse2percept 0.11 (datasets/beyeler2019.py)
    other = {1: (-1527, -556, -64.74, (13.6, 0.0)), 2: (-1896, -542, -44, (15.8, 1.4)),
             3: (-1203, 280, -35, (15.4, 1.57)), 4: (-1945, 469, -34, (15.8, 1.51))}
    alt = {k: dict(rho=EYES[k]['rho'], lam=EYES[k]['lam'], x=v[0], y=v[1], rot=v[2],
                   od=(v[3][0], max(v[3][1], 1e-6))) for k, v in other.items()}
    for name, args in {'on_or_off': (EYES, onoff), 'other_positions': (alt, lambda x: x),
                       'no_position_clue': (EYES, centred), 'smooth_midline': (EYES, midline)}.items():
        r, _, _ = run(*args); out[name] = {'kept': r['kept'], 'mean_kept': r['mean_kept'], 'tolerance': r['eyes'], 'sets': r['sets']}
    json.dump(out, open(os.path.join(OUT, 'checks.json'), 'w'), indent=1)
    for k, v in out.items(): print(k, {a: round(b, 3) for a, b in v['mean_kept'].items()}, 'shared by eye', np.round(v['kept']['shared'], 3))
    print('seconds', time.time() - t)
