"""Nightstand in dark cherry: thick molded top, one drawer, an open space with a floor and one shelf below it, bracket feet."""
from cherry import *

W, D, H = .75, .47, .71


def build():
    parts, z1 = top(W, D, H, .032); X, y0, y1 = W / 2 - .036, -D / 2 + .038, D / 2; zb = .100; P = .044; x = X - P; z0 = .064
    parts += carcass(X, y0, y1, zb - .004, z1 + .001, P) + [base(X, y0, y1, z0, zb)] + bracket(X, y0, y1, z0 + .0004, .0118); a, b = .515, z1 - .010
    parts += [rail(-x + .0001, x - .0001, p, q, y0 + .0006, 80 + i) for i, (p, q) in enumerate(((zb - .003, .116), (a - .016, a), (b, z1 + .001)))]
    parts.append(part((-X + .025, y0 + .0225, .100), (X - .025, y1 - .013, .1158), "x", 84, bevel=0)); parts.append(part((-X + .025, y0 + .0225, a - .0155), (X - .025, y1 - .013, a - .006), "x", 85, bevel=0))
    parts.append(part((-X + .0188, y0 + .045, .298), (X - .0188, y1 - .013, .316), "x", 86, bevel=.0015))                                          # the inner shelf, set back from the front
    for s in (-1, 1): p, q = sorted((s * (x + .0002), s * (X - .0185))); parts.append(part((p, y0 + .0245, .1150), (q, y1 - .013, a - .012), "z", 90 + s, bevel=0))
    f, knobs = drawer(-x, x, a, b, y0, 120, 1); parts += [f, part((-x, y0 + .034, a - .01), (x, y0 + .040, z1), "x", 99, bevel=0)]; finish(parts, knobs)
