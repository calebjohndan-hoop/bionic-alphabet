"""Why did real people find slanted and round letters so hard? Added after the main result.

In the 2013 trial a test letter was 41.27 degrees tall and electrodes sit 1.8 degrees
apart, so a letter was about 23 electrodes tall on an implant with 6 rows. Nobody saw
a whole letter. This reader gets a number of small glimpses at random places it does not
know, and adds up the evidence. Answers are picked from the letters of the same group,
because scores with the implant off (18, 12 and 15%) fit guessing among 8, 10 and 8.
The noise is set on group A only. Writes results/glimpses.json."""
import json, os, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(__file__))
from axonmap import EYES, Eye
from alphabets import LETTERS, GROUPS, HERE, latin
from reader import TARGET, gram, hits, draws
from study import OUT

TALL = round(41.27 / 1.8)
IDX = {g: [LETTERS.index(c) for c in s] for g, (s, _) in GROUPS.items()}


def big(ch, px=20):
    f = ImageFont.truetype(os.path.join(HERE, 'Jost-400.ttf'), 1000); b = f.getbbox('H')
    f = ImageFont.truetype(os.path.join(HERE, 'Jost-400.ttf'), round(1000 * TALL * px / (b[3] - b[1])))
    top = f.getbbox('H')[1]; x0, _, x1, _ = f.getbbox(ch); w = int(np.ceil((x1 - x0) / px))
    im = Image.new('L', (w * px, (TALL + 1) * px)); ImageDraw.Draw(im).text((-x0, -top), ch, 255, font=f)
    return np.asarray(im, float).reshape(TALL + 1, px, w, px).mean((1, 3)) / 255


def patches(ch, step=2):
    """Every place the implant could point where at least a little of the letter shows."""
    g = np.pad(big(ch), ((5, 5), (9, 9)))
    P = [g[r:r + 6, c:c + 10].ravel() for r in range(0, g.shape[0] - 5, step) for c in range(0, g.shape[1] - 9, step)]
    return np.array([p for p in P if p.sum() >= 2])


def views(eye, dims=80):
    """Glimpses as seen, in the few directions that hold over 99.9% of the light."""
    Ps = [patches(c) for c in LETTERS]; V = eye.see(np.concatenate(Ps), scale=False).astype(float); V /= V.max()
    w, U = np.linalg.eigh(V @ V.T); o = np.argsort(w)[::-1][:dims]
    assert w[o].sum() / w.sum() > .999
    return (U[:, o] * np.sqrt(np.maximum(w[o], 0))).astype(np.float32), np.repeat(np.arange(26), [len(p) for p in Ps])


def read(R, lab, s, looks, n, seed=5):
    rng = np.random.default_rng(seed); out = {}
    for g, ii in IDX.items():
        T = R[np.concatenate([np.where(lab == b)[0] for b in ii])]; cnt = [int((lab == b).sum()) for b in ii]
        st = np.r_[0, np.cumsum(cnt)[:-1]]; q = (T**2).sum(1) / 2; truth = np.repeat(np.arange(len(ii)), n)
        LL = np.zeros((len(truth), len(ii)))
        for _ in range(looks):
            at = np.concatenate([rng.integers(st[a], st[a] + cnt[a], n) for a in range(len(ii))])
            e = ((T[at] + s * rng.standard_normal((len(truth), T.shape[1])).astype(np.float32)) @ T.T - q) / s**2
            m = e.max(1, keepdims=True)
            LL += np.log(np.add.reduceat(np.exp(np.maximum(e - m, -60)), st, axis=1) + 1e-30) - np.log(cnt)
        out[g] = 100 * float((LL.argmax(1) == truth).mean())
    return out


def fit(f, turns=9):
    lo, hi = .05, 30.
    for _ in range(turns):
        m = np.sqrt(lo * hi)
        if f(m)['A'] > 100 * TARGET: lo = m
        else: hi = m
    s = float(np.sqrt(lo * hi)); return {'noise': s, 'scores': f(s)}


if __name__ == '__main__':
    t = time.time(); E = {k: Eye(**p, step=1.0) for k, p in EYES.items()}
    mean = lambda rows: {g: float(np.mean([r[g] for r in rows])) for g in IDX}
    GL = {k: gram(e.see(latin())) for k, e in E.items()}
    whole = lambda s: mean([{g: 100 * hits(G[np.ix_(i, i)], s, draws(len(i))).mean() for g, i in IDX.items()} for G in GL.values()])
    r = {'people': {g: v for g, (_, v) in GROUPS.items()}, 'letter_height_in_electrodes': TALL, 'whole_letter': fit(whole, 26), 'glimpses': {}}
    V = {k: views(e) for k, e in E.items()}
    for looks, n in ((1, 200), (10, 200), (30, 200), (100, 100)):
        r['glimpses'][looks] = fit(lambda s: mean([read(*v, s, looks, n) for v in V.values()]))
        print(looks, r['glimpses'][looks], round(time.time() - t), flush=True)
        json.dump(r, open(os.path.join(OUT, 'glimpses.json'), 'w'), indent=1)
    print(json.dumps(r))
