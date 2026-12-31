"""A Dutch colonial in soft barn red: a roof with a bend, a long dormer across the front, a chimney at one end, and a small garage of its own beside it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("siding-lap-barn-red", "shingle-architectural-charcoal", 8); x0, x1, y0, y1, eave = -5.0, 5.0, -3.8, 3.8, 2.90; F = b.sides(x0, x1, y0, y1); sh = "paint-black-wood"
    low = [b.window(F["front"], x, 1.10, 0.90, 1.50, look=l, shutters=sh) for x, l in ((-3.78, "curtains"), (-1.80, "night"), (1.80, "curtains"), (3.78, "shade"))]; door = b.door(F["front"], 0, 0.50, "paint-1f3a33", transom=True); d2 = [b.window(F["left"], a, u, 0.80, h, look=l) for a, u, h, l in ((2.55, 1.10, 1.50, "curtains"), (1.55, 3.80, 1.30, ""), (-1.55, 3.80, 1.30, "curtains"), (-2.4, 1.10, 1.50, ""))]; d3 = [b.window(F["right"], a, u, 0.80, h, look=l) for a, u, h, l in ((-1.55, 3.80, 1.30, "shade"), (1.55, 3.80, 1.30, "curtains"), (-2.2, 1.10, 1.50, "curtains"), (2.2, 1.10, 1.50, "curtains"))]
    b.body(x0, x1, y0, y1, eave, dict(front=low + [door], left=[q for q in d2 if q[2] < 2.7], right=[q for q in d3 if q[2] < 2.7]))
    # the roof with a bend. d: distance from the middle, z: top of the shingles
    P = [(4.22, 3.02), (3.72, 3.42), (2.62, 5.62), (0, 6.98)]; rake = 0.20; wide = [(x0 - rake, x1 + rake)]; dz = 0.10
    for k, a in (("left", d2), ("right", d3)): h = [q for q in a if q[2] > 2.7]; b.wall(F[k], [(-3.8, eave), (3.8, eave), (3.8, 3.28), (2.60, 5.60 - dz), (0, 6.95 - dz), (-2.60, 5.60 - dz), (-3.8, 3.28)], h)
    e0, e1 = wide[0]; W0, W1 = -4.2, 4.2                                           # how far the dormer reaches
    for s in (-1, 1):
        for i, ((d0, z0), (d1, z1)) in enumerate(zip(P, P[1:])):
            for l0, l1 in ([(e0, e1)] if s > 0 or i == 0 else [(e0, W0), (W1, e1)]):
                q = [V((l0, s * d0, z0)), V((l1, s * d0, z0)), V((l1, s * d1, z1)), V((l0, s * d1, z1))]; q = q if s < 0 else [q[1], q[0], q[3], q[2]]; b.slope(*q)
            for x, w, wl in ((e0, -1, x0), (e1, 1, x1)):                           # boards along the ends
                q = [V((x, s * d0, z0 - 0.17)), V((x, s * d1, z1 - 0.17)), V((x, s * d1, z1)), V((x, s * d0, z0))]; b.flat(TRIM, q if s * w < 0 else q[::-1]); q = [V((x, s * d0, z0 - 0.17)), V((wl, s * d0, z0 - 0.17)), V((wl, s * d1, z1 - 0.17)), V((x, s * d1, z1 - 0.17))]; b.flat(TRIM, q if s * w > 0 else q[::-1])
        o = (lambda q: q) if s < 0 else (lambda q: q[::-1]); f = lambda q, m=TRIM: b.flat(m, o([V((x, s * d, z)) for x, d, z in q])); f([(e0, 4.20, eave - 0.03), (e1, 4.20, eave - 0.03), (e1, 4.20, 3.03), (e0, 4.20, 3.03)]); f([(e0, 3.79, eave), (e1, 3.79, eave), (e1, 4.20, eave - 0.03), (e0, 4.20, eave - 0.03)]); f([(e0, 4.27, 2.90), (e1, 4.27, 2.90), (e1, 4.32, 3.01), (e0, 4.32, 3.01)]); f([(e0, 4.20, 2.90), (e1, 4.20, 2.90), (e1, 4.27, 2.90), (e0, 4.27, 2.90)])
        f([(e0, 4.21, 2.99), (e0, 4.32, 3.01), (e1, 4.32, 3.01), (e1, 4.21, 2.99)], DARK)
        for x, w in ((e0 + 0.004, -1), (e1 - 0.004, 1)): q = [V((x, s * 4.20, 2.87)), V((x, s * 4.27, 2.90)), V((x, s * 4.32, 3.01)), V((x, s * 4.20, 3.03))]; b.flat(TRIM, q if s * w > 0 else q[::-1]); q = [V((x, s * 3.78, 2.90)), V((x, s * 4.20, 2.87)), V((x, s * 4.20, 3.03)), V((x, s * 3.72, 3.42))]; b.flat(TRIM, q if s * w > 0 else q[::-1])
        q = [V((e0, s * 0.15, 6.935)), V((e1, s * 0.15, 6.935)), V((e1, 0, 7.015)), V((e0, 0, 7.015))]; b.flat(b.roof, o(q), (0.2, 0.4))
    # the long dormer
    dy, de = -3.42, 5.42; D = b.sides(W0, W1, dy, 0); up = [b.window(D["front"], x, 3.86, 0.86, 1.30, look=l) for x, l in ((-3.2, "shade"), (-1.15, "curtains"), (1.15, "night"), (3.2, "curtains"))]; b.wall(D["front"], [(W0, 3.45), (W1, 3.45), (W1, de), (W0, de)], up); b.block(D["front"], W0, W1, de - 0.16, de, 0, 0.022, TRIM, "bt")
    for x, s in ((W0, -1), (W1, 1)): F2 = D["left"] if s < 0 else D["right"]; q = [(dy, 3.45), (0, 3.45), (0, 6.90), (dy, de + 0.10)]; b.wall(F2, q if s > 0 else [(-a, u) for a, u in q[::-1]]); b.corner(x, dy, s, -1, 3.45, de)
    oy = dy - 0.30; z0 = de + 0.14; b.slope((W0 - 0.15, oy - 0.03, z0), (W1 + 0.15, oy - 0.03, z0), (W1 + 0.15, 0, 6.985), (W0 - 0.15, 0, 6.985)); O = Side((0, oy, 0), (1, 0, 0)); b.block(O, W0 - 0.15, W1 + 0.15, de - 0.02, de + 0.125, -0.02, 0, TRIM, "b"); b.flat(TRIM, [(W0 - 0.15, oy, de), (W0 - 0.15, dy, de), (W1 + 0.15, dy, de), (W1 + 0.15, oy, de)]); b.block(O, W0 - 0.15, W1 + 0.15, de + 0.0, de + 0.10, 0, 0.10, TRIM, "bt"); b.flat(DARK, [(W0 - 0.15, oy - 0.10, de + 0.095), (W1 + 0.15, oy - 0.10, de + 0.095), (W1 + 0.15, oy, de + 0.095), (W0 - 0.15, oy, de + 0.095)])
    for x, s in ((W0 - 0.15, -1), (W1 + 0.15, 1)): q = [V((x, oy, z0 - 0.15)), V((x, 0, 6.82)), V((x, 0, 6.98)), V((x, oy, z0))]; b.flat(TRIM, q if s > 0 else q[::-1]); q = [V((x, oy, z0 - 0.15)), V((x - s * 0.15, oy, z0 - 0.15)), V((x - s * 0.15, 0, 6.82)), V((x, 0, 6.82))]; b.flat(TRIM, q if s < 0 else q[::-1])
    b.slope((W0, -3.72, 3.42), (W1, -3.72, 3.42), (W1, dy + 0.02, 3.50), (W0, dy + 0.02, 3.50))         # the strip in front of the dormer, and the cut edges of the steep roof beside it
    for x, s in ((W0, 1), (W1, -1)): q = [(x, -3.72, 3.41), (x, dy, 3.41), (x, dy, 4.02)]; b.flat(b.roof, q if s > 0 else q[::-1])
    # door hood on two brackets, stoop, lantern, spouts
    h0, h1, hy = -0.98, 0.98, y0 - 0.80; b.gable(h0, h1, hy, y0, 3.02 - 0.02, 0.62, 0.06, 0.06, "y", ends=(0,), gutter=False, thick=0.08); b.wall(Side((0, hy, 0), (1, 0, 0)), b.peak(h0, h1, 3.0, 3.0, 0.62, 0.06, 0.08), mat=TRIM); b.box((h0, hy, 2.93), (h1, y0, 3.01), TRIM, "t")
    [(b.box((x - 0.04, hy + 0.12, 2.85), (x + 0.04, y0, 2.93), TRIM), b.box((x - 0.04, y0 - 0.12, 2.35), (x + 0.04, y0, 2.85), TRIM)) for x in (-0.80, 0.80)]; b.steps(-0.95, 0.95, y0, 0, 0.46, BRICK, 0.30, 1.05); b.spout(x1, y0, -1, -1, eave, 0.40, 0.0)
    b.box((x0 - 0.55, -0.60, -0.4), (x0, 0.60, 4.6), BRICK); b.box((x0 - 0.40, -0.40, 4.6), (x0, 0.40, 7.75), BRICK, "dt"); q = [(-0.55, -0.60), (-0.55, 0.60), (-0.40, 0.40), (-0.40, -0.40)]; b.chimney(x0 - 0.45, x0 + 0.05, -0.42, 0.42, 7.5, 8.15)
    # the little garage, further back
    g0, g1, k0, k1, ge, gr = 6.4, 10.0, 1.4, 6.6, 2.55, (0.62, 0.22); G = b.sides(g0, g1, k0, k1); gd = b.garage(G["front"], 6.95, 9.45, 0.05, 2.10); gw = b.window(G["left"], -4.0, 1.15, 0.7, 0.95, (2, 2), look=""); b.body(g0, g1, k0, k1, ge, dict(front=[gd], left=[gw]), gr, along="y", foot=0.2); b.gable(g0, g1, k0, k1, ge, *gr, along="y", gutter=False); b.make()
