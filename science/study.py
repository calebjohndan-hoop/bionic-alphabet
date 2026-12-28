"""Main analysis, following ANALYSIS.md. Writes results/main.json."""
import json, os, sys, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import LETTERS, GROUPS, latin, braille, pool
from reader import TARGET, gram, hits, draws, tolerance, d2, pick

OUT = os.path.join(os.path.dirname(__file__), '..', 'results')
Z = draws(26)


def look(params, sets, view=lambda x: x, eye=None):
    """Pictures of each set through one eye, plus distances over the pool."""
    e = eye or Eye(**params)
    return {k: view(e.see(v)) for k, v in sets.items()}


def personal(D, G, s0):
    """Pick for one eye, tuning the noise level to where the set starts to fail."""
    s = s0
    for _ in range(3):
        S, _ = pick([D], [s])
        s = tolerance(G[np.ix_(S, S)], Z)
    return S, s


def run(eyes, view=lambda x: x, log=print):
    P = pool(); base = {'latin': latin(), 'braille': braille(), 'pool': P}
    see = {}
    for k, p in eyes.items():
        see[k] = look(p, base, view)
        see[k]['G'] = gram(see[k]['pool']); see[k]['D'] = d2(see[k]['G'])
    r = {'eyes': {}}
    own, lim = {}, {}
    for k in eyes:
        GL, GB = gram(see[k]['latin']), gram(see[k]['braille'])
        r['eyes'][k] = {'latin': tolerance(GL, Z), 'braille': tolerance(GB, Z)}
        own[k], lim[k] = personal(see[k]['D'], see[k]['G'], r['eyes'][k]['latin'])
        r['eyes'][k]['personal'] = lim[k]
    sets = {f'personal{k}': own[k].tolist() for k in eyes}
    for k in eyes:
        rest = [j for j in eyes if j != k]
        S, _ = pick([see[j]['D'] for j in rest], [lim[j] for j in rest])
        sets[f'shared_without{k}'] = S.tolist()
        r['eyes'][k]['shared'] = tolerance(see[k]['G'][np.ix_(S, S)], Z)
        r['eyes'][k]['borrowed'] = {j: tolerance(see[k]['G'][np.ix_(own[j], own[j])], Z) for j in rest}
    S, _ = pick([see[j]['D'] for j in eyes], [lim[j] for j in eyes])
    sets['shared_all'] = S.tolist()
    for k in eyes:
        r['eyes'][k]['shared_all'] = tolerance(see[k]['G'][np.ix_(S, S)], Z)
    r['sets'] = sets
    keep = [r['eyes'][k]['shared'] / r['eyes'][k]['personal'] for k in eyes]
    bor = [np.mean(list(r['eyes'][k]['borrowed'].values())) / r['eyes'][k]['personal'] for k in eyes]
    lat = [r['eyes'][k]['latin'] / r['eyes'][k]['personal'] for k in eyes]
    bra = [r['eyes'][k]['braille'] / r['eyes'][k]['personal'] for k in eyes]
    r['kept'] = {'shared': keep, 'borrowed': bor, 'latin': lat, 'braille': bra}
    r['mean_kept'] = {a: float(np.mean(b)) for a, b in r['kept'].items()}
    return r, see, P


def calibrate(see):
    """One noise level for everyone, set on letter group A, then predict B and C."""
    idx = {g: [LETTERS.index(c) for c in s] for g, (s, _) in GROUPS.items()}
    GL = {k: gram(v['latin']) for k, v in see.items()}
    f = lambda s: {k: hits(GL[k], s, Z) for k in see}
    lo, hi = .01, 50.
    for _ in range(26):
        m = np.sqrt(lo * hi); h = f(m)
        if np.mean([h[k][idx['A']].mean() for k in see]) > TARGET: lo = m
        else: hi = m
    h = f(lo)
    pred = {g: float(100 * np.mean([h[k][idx[g]].mean() for k in see])) for g in idx}
    per = {k: {g: float(100 * h[k][idx[g]].mean()) for g in idx} for k in see}
    return lo, pred, per, h


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    t = time.time()
    r, see, P = run(EYES)
    s, pred, per, h = calibrate(see)
    r['noise'] = s; r['groups_model'] = pred; r['groups_people'] = {g: v for g, (_, v) in GROUPS.items()}
    r['groups_model_per_eye'] = per
    r['letters_model'] = {c: float(100 * np.mean([h[k][i] for k in see])) for i, c in enumerate(LETTERS)}
    acc = {}
    for k in EYES:
        rest = [j for j in EYES if j != k]
        G = see[k]['G']; sub = lambda S: float(100 * hits(G[np.ix_(S, S)], s, Z).mean())
        acc[k] = {'latin': float(100 * h[k].mean()), 'braille': float(100 * hits(gram(see[k]['braille']), s, Z).mean()),
                  'personal': sub(r['sets'][f'personal{k}']), 'shared': sub(r['sets'][f'shared_without{k}']),
                  'borrowed': {j: sub(r['sets'][f'personal{j}']) for j in rest}}
    r['accuracy_at_noise'] = acc
    json.dump(r, open(os.path.join(OUT, 'main.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k != 'sets'}, indent=1)); print('seconds', time.time() - t)
