"""A pale cream Cape: a steep roof with two dormers, a door in the middle, and a low part behind."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("siding-lap-cream", "shingle-architectural-brown", 17); x0, x1, y0, y1, eave, roof = -5.0, 5.0, -6.5, 2.3, 2.85, (0.74, 0.30); F = b.sides(x0, x1, y0, y1); sh = "paint-3f4f45"; c = (y0 + y1) / 2
    front = [b.window(F["front"], x, 1.10, 0.90, 1.45, look=l, shutters=sh) for x, l in ((-3.78, "curtains"), (-1.80, "shade"), (1.80, "night"), (3.78, "curtains"))] + [b.door(F["front"], 0, 0.50, "paint-3f4f45", lites=4)]
    gable = lambda k, s, looks: [b.window(F[k], s * c + a, u, w, h, look=l) for (a, u, w, h), l in zip(((-2.3, 1.10, 0.90, 1.45), (2.0, 1.10, 0.90, 1.45), (-0.95, 3.75, 0.85, 1.30), (0.95, 3.75, 0.85, 1.30)), looks)]; left = gable("left", -1, ("curtains", "night", "curtains", "shade")); right = gable("right", 1, ("curtains", "", "shade", "curtains"))
    b.body(x0, x1, y0, y1, eave, dict(front=front, left=left, right=right), roof); r = b.gable(x0, x1, y0, y1, eave, *roof); [b.dormer(x, 1.62, y0 + 0.95, 5.05, 0.74, y0 + 3.6, 3.3, look=l) for x, l in ((-2.55, "curtains"), (2.55, "shade"))]
    # the low part behind
    e0, e1, k0, k1, ee, er = -3.6, 4.4, y1, 6.5, 2.60, (0.40, 0.30); E = b.sides(e0, e1, k0, k1); ew = [b.window(E["left"], -4.4, 1.10, 1.5, 1.25, (4, 3), "curtains", kind="one")]; b.body(e0, e1, k0, k1, ee, dict(left=ew), None, corners=((-1, 1), (1, 1)), skip=("front",)); z = ee + 0.17; q = lambda y: z + 0.20 * (k1 + 0.3 - y)
    b.slope((e1 + 0.2, k1 + 0.33, z - 0.006), (e0 - 0.2, k1 + 0.33, z - 0.006), (e0 - 0.2, k0, q(k0)), (e1 + 0.2, k0, q(k0))); B = Side((0, k1 + 0.3, 0), (-1, 0, 0)); b.block(B, -e1 - 0.2, -e0 + 0.2, ee - 0.02, z - 0.01, -0.02, 0, TRIM, "b")
    for x, s, k in ((e0, -1, "left"), (e1, 1, "right")):
        w = [(k0, ee - 0.01), (k1, ee - 0.01), (k1, q(k1) - 0.03), (k0, q(k0) - 0.03)]; b.wall(E[k], w if s > 0 else [(-a, u) for a, u in w[::-1]]); X = x + s * 0.2; p = [V((X, k1 + 0.3, z - 0.17)), V((X, k0, q(k0) - 0.17)), V((X, k0, q(k0))), V((X, k1 + 0.3, z))]; b.flat(TRIM, p if s < 0 else p[::-1]); p = [V((X, k0, q(k0) - 0.17)), V((X, k1 + 0.3, z - 0.17)), V((x, k1 + 0.3, z - 0.17)), V((x, k0, q(k0) - 0.17))]; b.flat(TRIM, p if s < 0 else p[::-1])
    b.steps(-0.95, 0.95, y0, 0, 0.46, BRICK, 0.30, 1.10); [b.spout(x, y0, s, -1, eave, 0.30, 0.0) for x, s in ((x0, 1), (x1, -1))]; b.spout(x0, y1, 1, 1, eave, 0.30, 0.0); b.chimney(-0.45, 0.45, c + 0.25, c + 0.95, 5.6, r + 0.75); b.make()
