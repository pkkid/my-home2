"""Media chest in dark cherry: two open cubbies under the top, three wide drawers with two knobs each, base molding, bun feet."""
from cherry import *

W, D, H = 1.07, .455, .945


def build():
    parts, z1 = top(W, D, H); X, y0, y1 = W / 2 - .036, -D / 2 + .038, D / 2; zb = .112; foot = .064; P = .046; x = X - P
    parts += carcass(X, y0, y1, zb - .004, z1 + .001, P) + [base(X, y0, y1, foot, zb)] + [bun(s * (X - .042), y, foot + .001, .042) for s in (-1, 1) for y in (y0 + .044, y1 - .050)]
    rows = [(.116, .334), (.350, .552), (.568, .742)]; shelf = .760; r = [(zb - .003, rows[0][0]), (rows[0][1], rows[1][0]), (rows[1][1], rows[2][0]), (rows[2][1], shelf)]; knobs = []
    parts += [rail(-x + .0001, x - .0001, a, b, y0 + .0006, 80 + i) for i, (a, b) in enumerate(r)]
    parts.append(part((-X + .025, y0 + .0225, shelf - .016), (X - .025, y1 - .013, shelf - .0004), "x", 86, bevel=0)); parts.append(rail(-x + .0001, x - .0001, .8985 - .002, z1 + .001, y0 + .0006, 87))      # floor of the cubbies, rail above them
    d = -.115; parts.append(part((d - .010, y0 + .0010, shelf - .0002), (d + .010, y1 - .013, .8962), "z", 88)); parts.append(part((-X + .025, y0 + .0230, z1 - .003), (X - .025, y1 - .013, z1 + .001), "x", 89, bevel=0))
    for s in (-1, 1): a, b = sorted((s * (x + .0002), s * (X - .0185))); parts.append(part((a, y0 + .0245, shelf - .0003), (b, y1 - .013, z1), "y", 90 + s, bevel=0))
    parts.append(part((-x, y0 + .034, zb), (x, y0 + .040, shelf - .016), "x", 99, bevel=0))
    for i, (a, b) in enumerate(rows): f, kn = drawer(-x, x, a, b, y0, 100 + i, 2); parts.append(f); knobs += kn
    finish(parts, knobs)
