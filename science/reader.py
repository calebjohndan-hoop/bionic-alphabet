"""The simulated reader and the symbol picker."""
import numpy as np
from axonmap import _lib

TARGET = 0.723  # da Cruz et al. 2013, letter group A


def gram(P):
    P = P.astype(np.float64)
    return P @ P.T


def spread(G, z):
    """Noise as the reader feels it: only the part lying along the symbols matters,
    so it is drawn directly from their inner products G. z: (trials, n) standard normal."""
    w, V = np.linalg.eigh(G)
    return np.ascontiguousarray((z * np.sqrt(np.maximum(w, 0))) @ V.T)


def hits(G, sigma, z=None, noise=None, lab=None, rows=None):
    """Share of trials read correctly for each symbol. The reader knows every
    symbol and picks the closest to a noisy picture."""
    n = len(G); noise = spread(G, z) if noise is None else noise
    lab = np.arange(n) if lab is None else lab
    rows = n if rows is None else rows  # only the first rows are shown to the reader
    ok = np.empty(rows)
    _lib().hits(np.ascontiguousarray(G - np.diag(G) / 2), noise, float(sigma),
                np.ascontiguousarray(lab, np.int64), n, rows, len(noise), ok)
    return ok


def draws(n, trials=20000, seed=7):
    return np.random.default_rng(seed).standard_normal((trials, n))


def tolerance(G, z=None, target=TARGET, lab=None, rows=None):
    """Noise level at which average accuracy falls to the target."""
    noise = spread(G, draws(len(G)) if z is None else z)
    lo, hi = 1e-3, 50.0
    for _ in range(26):
        mid = np.sqrt(lo * hi)
        if hits(G, mid, noise=noise, lab=lab, rows=rows).mean() > target:
            lo = mid
        else:
            hi = mid
    return float(np.sqrt(lo * hi))


def d2(G):
    g = np.diag(G)
    return np.maximum(g[:, None] + g - 2 * G, 0)


def pick(D, sigmas, n=26, restarts=12, seed=3):
    """Choose n symbols that are hard to mix up in every eye given.
    D: list of squared distance tables over the pool, one per eye.
    Lowers the summed chance of mixing up a pair, exp(-d^2 / 8 sigma^2)."""
    K = sum(np.exp(-(d / (8 * s * s))).astype(np.float32) for d, s in zip(D, sigmas))
    np.fill_diagonal(K, 0)
    rng = np.random.default_rng(seed)
    best, bestset = np.inf, None
    for _ in range(restarts):
        S = rng.choice(len(K), n, replace=False)
        R = K[:, S].sum(1)
        while True:
            # cost change of putting c in place of S[i]
            delta = (R[:, None] - K[:, S]) - R[S][None, :]
            delta[S] = np.inf
            c, i = np.unravel_index(np.argmin(delta), delta.shape)
            if delta[c, i] > -1e-6:
                break
            R += K[:, c] - K[:, S[i]]
            S[i] = c
        cost = R[S].sum() / 2
        if cost < best:
            best, bestset = cost, S.copy()
    return np.sort(bestset), best
