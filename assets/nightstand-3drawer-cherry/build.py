"""Nightstand in dark cherry: thick molded top, three drawers with one knob each, bracket feet."""
from cherry import *

W, D, H = .70, .45, .71


def build():
    parts, z1 = top(W, D, H, .032); X, y0, y1 = W / 2 - .036, -D / 2 + .038, D / 2; zb = .100; P = .044; x = X - P; z0 = .064
    parts += carcass(X, y0, y1, zb - .004, z1 + .001, P) + [base(X, y0, y1, z0, zb)] + bracket(X, y0, y1, z0 + .0004, .0118)
    rows = [(.104, .282), (.297, .460), (.475, z1 - .010)]; r = [(zb - .003, rows[0][0]), (rows[0][1], rows[1][0]), (rows[1][1], rows[2][0]), (rows[2][1], z1 + .001)]; knobs = []
    parts += [rail(-x + .0001, x - .0001, a, b, y0 + .0006, 80 + i) for i, (a, b) in enumerate(r)] + [part((-x, y0 + .034, zb), (x, y0 + .040, z1), "x", 99, bevel=0)]
    for i, (a, b) in enumerate(rows): f, kn = drawer(-x, x, a, b, y0, 110 + i, 1); parts.append(f); knobs += kn
    finish(parts, knobs)
