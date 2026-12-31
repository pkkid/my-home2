"""Long dresser in dark cherry: molded top, three drawers over two rows of two, bronze knobs, base molding, bun feet."""
from cherry import *

W, D, H = 1.67, .57, .955


def build():
    parts, z1 = top(W, D, H); X, y0, y1 = W / 2 - .040, -D / 2 + .040, D / 2; zb = .128; foot = .072; P = .050; x = X - P
    parts += carcass(X, y0, y1, zb - .004, z1 + .001, P) + [base(X, y0, y1, foot, zb)] + [bun(s * (X - .045), y, foot + .001) for s in (-1, 1) for y in (y0 + .048, y1 - .055)]
    rows = [(.132, .404), (.421, .676), (.693, z1 - .008)]; r = [(zb - .003, rows[0][0]), (rows[0][1], rows[1][0]), (rows[1][1], rows[2][0]), (rows[2][1], z1 + .001)]
    parts += [rail(-x + .0001, x - .0001, a, b, y0 + .0006, 80 + i) for i, (a, b) in enumerate(r)]; m = .012; q = .345; knobs = []
    for i, (a, b) in enumerate(rows[:2]): parts.append(rail(-m, m, a + .0001, b - .0001, y0 + .0008, 90 + i, "z"))
    for s in (-1, 1): parts.append(rail(s * q - m, s * q + m, rows[2][0] + .0001, rows[2][1] - .0001, y0 + .0008, 95 + s, "z"))
    parts.append(part((-x, y0 + .034, zb), (x, y0 + .040, z1), "x", 99, bevel=0))                     # dark behind the shadow lines
    k = 100
    for a, b, spans in ((*rows[0], ((-x, -m, 2), (m, x, 2))), (*rows[1], ((-x, -m, 2), (m, x, 2))), (*rows[2], ((-x, -q - m, 1), (-q + m, q - m, 2), (q + m, x, 1)))):
        for x0, x1, n in spans: k += 1; f, kn = drawer(x0, x1, a, b, y0, k, n); parts.append(f); knobs += kn
    finish(parts, knobs)
