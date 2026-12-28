"""The alphabets being compared, and the pool new symbols are picked from."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
# da Cruz et al. 2013 letter groups and the scores of real Argus II users
GROUPS = {'A': ('LTEJFHIU', 72.3), 'B': ('AZQVNWOCDM', 55.0), 'C': ('KRGXBYSP', 51.7)}


def latin(font='Jost-400.ttf', px=40):
    """Capitals six electrodes tall, averaged over each electrode's square."""
    out = []
    f = ImageFont.truetype(os.path.join(HERE, font), 1000)
    box = f.getbbox('H')
    f = ImageFont.truetype(os.path.join(HERE, font), round(1000 * 6 * px / (box[3] - box[1])))
    top = f.getbbox('H')[1]
    for ch in LETTERS:
        im = Image.new('L', (10 * px, 6 * px))
        x0, _, x1, _ = f.getbbox(ch)
        ImageDraw.Draw(im).text(((10 * px - (x1 + x0)) / 2, -top), ch, 255, font=f)
        a = np.asarray(im, float).reshape(6, px, 10, px).mean((1, 3))
        out.append((a / a.max()).ravel())
    return np.array(out)


def braille():
    """Dots 1 to 6, two electrodes apart, as in a real test with one person
    (Lauritzen et al. 2012 used a 3 by 2 set of electrodes picked with him)."""
    dots = ('1 12 14 145 15 124 1245 125 24 245 13 123 134 1345 135 1234 12345 1235 234 '
            '2345 136 1236 2456 1346 13456 1356').split()
    pos = {'1': (0, 4), '2': (2, 4), '3': (4, 4), '4': (0, 6), '5': (2, 6), '6': (4, 6)}
    out = np.zeros((26, 6, 10))
    for i, d in enumerate(dots):
        for c in d:
            out[(i,) + pos[c]] = 1
    return out.reshape(26, 60)


def pool(n=4000, lo=4, hi=14, seed=1):
    """Connected shapes of one to four straight strokes on the 6 by 10 grid."""
    rng = np.random.default_rng(seed)
    step = [(0, 1), (1, 0), (1, 1), (1, -1), (0, -1), (-1, 0), (-1, -1), (-1, 1)]
    seen, out = set(), []
    while len(out) < n:
        g = np.zeros((6, 10), bool)
        r, c = rng.integers(6), rng.integers(10)
        g[r, c] = True
        for _ in range(rng.integers(1, 5)):
            if rng.random() < .35:  # start this stroke from any lit point, so shapes can branch
                rr, cc = np.nonzero(g); k = rng.integers(len(rr)); r, c = rr[k], cc[k]
            dr, dc = step[rng.integers(8)]
            for _ in range(rng.integers(1, 7)):
                if not (0 <= r + dr < 6 and 0 <= c + dc < 10):
                    break
                r, c = r + dr, c + dc
                g[r, c] = True
        if lo <= g.sum() <= hi and g.tobytes() not in seen:
            seen.add(g.tobytes()); out.append(g.ravel().astype(float))
    return np.array(out)
