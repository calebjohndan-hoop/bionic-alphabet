"""The strictest check, and the source of the 26 symbols on the page.
A symbol may land anywhere, so two symbols only count as different if they still
differ after sliding one over the other to their best match. Writes results/shapes.json."""
import json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import latin, braille, pool
from reader import gram, draws, tolerance, pick
from study import OUT

NPOOL, SH = 1000, (45, 61)       # one-degree grid
FFT = (90, 128)


def slide(X):
    """Squared distance between every pair at their best overlap, any shift."""
    I = X.reshape(-1, *SH); n = len(I); F = np.fft.rfft2(I, FFT).astype(np.complex64)
    q = (X.astype(float)**2).sum(1); C = np.zeros((n, n), np.float32)

    def one(i):
        for a in range(i, n, 128):
            C[i, a:a + 128] = np.fft.irfft2(F[a:a + 128] * np.conj(F[i]), FFT).max((1, 2))
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(one, range(n)))
    C = np.maximum(C, C.T)
    return np.maximum(q[:, None] + q - 2 * C, 0)


def anywhere(X, reach=4, trials=3000, seed=9):
    """Noise tolerance of a reader who only knows the symbol is within 4 degrees."""
    I = X.reshape(-1, *SH); n = len(I); T = [I]
    for a in range(-reach, reach + 1):
        for b in range(-reach, reach + 1):
            if a or b:
                T.append(np.roll(I, (a, b), (1, 2)))
    T = np.concatenate(T).reshape(-1, X.shape[1])
    return tolerance(gram(T), draws(len(T), trials, seed), lab=np.tile(np.arange(n), len(T) // n), rows=n)


if __name__ == '__main__':
    t = time.time(); P = pool()[:NPOOL]; see, D = {}, {}
    for k, p in EYES.items():
        e = Eye(**p, step=1.0); see[k] = {'pool': e.see(P), 'latin': e.see(latin()), 'braille': e.see(braille())}
        D[k] = slide(see[k]['pool']); print('eye', k, round(time.time() - t), flush=True)
    rows, sets, lim = {k: {} for k in EYES}, {}, {}
    for k in EYES:
        for a in ('latin', 'braille'):
            rows[k][a] = anywhere(see[k][a])
        s = rows[k]['latin']
        for _ in range(3):
            S, _ = pick([D[k]], [s]); s = anywhere(see[k]['pool'][S])
        rows[k]['personal'] = lim[k] = s; sets[f'personal{k}'] = S.tolist()
    for k in list(EYES) + ['all']:
        rest = [j for j in EYES if j != k]
        S, _ = pick([D[j] for j in rest], [lim[j] for j in rest]); sets[f'shared_without{k}'] = S.tolist()
        for j in ([k] if k != 'all' else EYES):
            rows[j]['shared' if k != 'all' else 'shared_all'] = anywhere(see[j]['pool'][S])
    kept = {a: [rows[k][a] / rows[k]['personal'] for k in EYES] for a in ('latin', 'braille', 'shared', 'shared_all')}
    r = {'tolerance': rows, 'kept': kept, 'mean_kept': {a: float(np.mean(v)) for a, v in kept.items()}, 'sets': sets,
         'gain_over_letters': [rows[k]['shared_all'] / rows[k]['latin'] for k in EYES]}
    json.dump(r, open(os.path.join(OUT, 'shapes.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != 'sets'}, indent=1), round(time.time() - t))
    G = P[np.array(sets['shared_withoutall'])].reshape(-1, 6, 10).astype(int)
    for a in range(0, 26, 9):
        for i in range(6): print('   '.join(''.join('.#'[v] for v in g[i]) for g in G[a:a + 9]))
        print()
