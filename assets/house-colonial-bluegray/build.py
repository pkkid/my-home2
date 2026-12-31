"""A two-story colonial in blue gray: five windows wide, a small gabled porch in the middle, a one-car garage at the side."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("siding-lap-bluegray", "shingle-architectural-charcoal", 3); x0, x1, y0, y1, eave, roof = -6.75, 2.75, -3.8, 3.8, 5.75, (0.50, 0.36); m = (x0 + x1) / 2; F = b.sides(x0, x1, y0, y1); X = [m + d for d in (-3.75, -1.9, 0, 1.9, 3.75)]; sh = "paint-black-wood"
    up = [b.window(F["front"], x, 3.80, 0.86, 1.36, look=l, shutters=sh if i != 2 else None) for i, (x, l) in enumerate(zip(X, ("curtains", "shade", "night", "curtains", "shade")))]
    low = [b.window(F["front"], x, 1.18, 0.86, 1.52, look=l, shutters=sh) for x, l in zip((X[0], X[1], X[3], X[4]), ("night", "curtains", "curtains", "night"))]; door = b.door(F["front"], m, 0.55, "paint-26333f", side=(-1, 1))
    side = lambda k, w: [b.window(F[k], a, u, 0.80, h, look=l) for a, u, h, l in w]
    left = side("left", ((-1.7, 3.80, 1.36, "curtains"), (1.7, 3.80, 1.36, "shade"), (-1.7, 1.18, 1.52, "curtains"), (1.7, 1.18, 1.52, ""))); right = side("right", ((-1.7, 3.80, 1.36, "curtains"), (1.7, 3.80, 1.36, "")))
    b.body(x0, x1, y0, y1, eave, dict(front=up + low + [door], left=left, right=right), roof); r = b.gable(x0, x1, y0, y1, eave, *roof)
    b.block(F["front"], x0, x1, 3.03, 3.16, 0, 0.022, TRIM, "blr")                       # a plain board between the floors
    # the porch: two square columns, a beam, and a pediment
    p0, p1, q = m - 1.18, m + 1.18, y0 - 1.35; b.gable(p0, p1, q, y0, 3.02, 0.55, 0.16, 0.14, "y", ends=(0,), gutter=False, thick=0.12); P = Side((0, q, 0), (1, 0, 0)); b.wall(P, b.peak(p0, p1, 3.02, 3.02, 0.55, 0.16, 0.12), mat=TRIM)
    b.box((p0, q, 2.80), (p1, q + 0.20, 3.02), TRIM, "t"); [b.box((x - 0.10, q + 0.2, 2.80), (x + 0.10, y0, 3.02), TRIM, "tf") for x in (p0 + 0.10, p1 - 0.10)]; b.flat(TRIM, [(p0, q, 2.95), (p0, y0, 2.95), (p1, y0, 2.95), (p1, q, 2.95)])
    [b.post(x, q + 0.12, 0.50, 2.80, 0.17) for x in (p0 + 0.12, p1 - 0.12)]; b.steps(p0 - 0.05, p1 + 0.05, y0, 0, 0.50, BRICK, 0.32, 1.45); b.box((p0 - 0.09, y0 - 1.49, 0.50), (p1 + 0.09, y0, 0.54), CONCRETE)
    # the garage, set back
    g0, g1, h0, h1, ge, gr = x1, 6.75, -2.9, 3.1, 2.80, (0.50, 0.28); G = b.sides(g0, g1, h0, h1); gd = b.garage(G["front"], 3.45, 6.05, 0.06, 2.18); gw = b.window(G["right"], 0.2, 1.25, 0.8, 1.1, look="shade")
    b.body(g0, g1, h0, h1, ge, dict(front=[gd], right=[gw]), gr, corners=((1, -1), (1, 1)), skip=("left",)); b.gable(g0, g1, h0, h1, ge, *gr, ends=(1,)); [b.lantern(G["front"], x, 1.95) for x in (3.10, 6.42)]
    b.spout(x0, y0, 1, -1, eave, 0.36, 0.0); b.spout(x1, y0, -1, -1, eave, 0.36, 0.0); b.spout(g1, h0, -1, -1, ge, 0.28, 0.0)
    b.chimney(x0 + 1.4, x0 + 2.25, 0.25, 0.85, 6.6, r + 0.85); b.make()
