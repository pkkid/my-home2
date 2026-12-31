"""A two-story house in butter yellow: a front gable over a double garage, and a long porch with four posts beside it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from housekit import *


def build():
    b = Builder("siding-lap-butter", "shingle-architectural-brown", 5); x0, x1, y0, y1, eave, roof = -6.5, 6.5, -3.0, 4.2, 5.70, (0.46, 0.38); w0, w1, wy = 0.95, 6.5, -4.4; F = b.sides(x0, x1, y0, y1); W = b.sides(w0, w1, wy, y0); sh = "paint-door-slate"
    up = [b.window(F["front"], x, 3.85, 0.90, 1.30, (2, 2), l, sh) for x, l in ((-5.05, "curtains"), (-2.75, "night"), (-0.45, "shade"))]; mid = -4.42
    low = [b.window(F["front"], mid, 1.10, 1.45, 1.55, (4, 3), "curtains", kind="one"), b.window(F["front"], mid - 1.21, 1.10, 0.60, 1.55, (2, 2), "curtains"), b.window(F["front"], mid + 1.21, 1.10, 0.60, 1.55, (2, 2), "night")]; door = b.door(F["front"], -0.75, 0.50, "paint-door-slate", lites=3, side=(-1,))
    left = [b.window(F["left"], a, u, 0.85, h, (2, 2), l) for a, u, h, l in ((-2.6, 3.85, 1.30, "curtains"), (1.2, 3.85, 1.30, ""), (-2.6, 1.10, 1.55, "shade"), (1.2, 1.10, 1.55, "curtains"))]; right = [b.window(F["right"], a, u, 0.85, h, (2, 2), l) for a, u, h, l in ((2.4, 3.85, 1.30, "curtains"), (-1.2, 3.85, 1.30, "shade"), (2.4, 1.10, 1.55, "curtains"))]
    b.body(x0, x1, y0, y1, eave, dict(front=up + low + [door], left=left, right=right), roof, corners=((-1, -1), (1, 1), (-1, 1))); r = b.gable(x0, x1, y0, y1, eave, *roof, front=(x0 - 0.22, w0 - 0.30))
    gd = b.garage(W["front"], 1.35, 6.10, 0.06, 2.20, cols=8); pair = [b.window(W["front"], (w0 + w1) / 2 + d, 3.80, 0.92, 1.36, (2, 2), l) for d, l in ((-0.585, "curtains"), (0.585, "curtains"))]; wr = (0.46, 0.30)
    b.body(w0, w1, wy, y0, eave, dict(front=[gd] + pair), wr, along="y", corners=((-1, -1), (1, -1)), skip=("back",)); b.gable(w0, w1, wy, 0.6, eave, *wr, along="y", ends=(0,)); b.block(W["front"], w0, w1, 2.78, 2.98, 0, 0.022, TRIM, "blr")
    v = (w0 + w1) / 2; G = W["front"]; b.casing(G, v - 0.22, v + 0.22, 5.95, 6.55, 0.07, sill=False, head=False, foot=True); b.flat(DARK, [G(*p) for p in ((v - 0.22, 5.95, 0.002), (v + 0.22, 5.95, 0.002), (v + 0.22, 6.55, 0.002), (v - 0.22, 6.55, 0.002))]); [b.flat(TRIM, [G(*p) for p in ((v - 0.22, z, 0.018), (v + 0.22, z, 0.018), (v + 0.22, z + 0.05, 0.005), (v - 0.22, z + 0.05, 0.005))]) for z in (5.96 + 0.075 * i for i in range(8))]      # the vent under the peak
    [b.lantern(W["front"], x, 1.95) for x in (1.10, 6.34)]
    # the porch
    py, pe, pt = y0 - 1.75, 2.70, 3.42; e0, e1 = x0 - 0.18, w0; b.slope((e0, py - 0.22, pe + 0.16), (e1, py - 0.22, pe + 0.16), (e1, y0, pt), (e0, y0, pt)); P = Side((0, py, 0), (1, 0, 0)); b.block(P, x0, w0, pe - 0.18, pe + 0.02, -0.16, 0, TRIM, "t"); b.block(Side((x0, 0, 0), (0, -1, 0)), -y0, -py - 0.165, pe - 0.18, pe + 0.02, -0.16, 0, TRIM, "t")
    b.block(P, e0, e1, pe, pe + 0.15, 0.10, 0.20, TRIM, "tb"); b.block(P, e0, e1, pe + 0.02, pe + 0.13, 0.20, 0.31, TRIM, "tb"); b.flat(DARK, [(e0, py - 0.31, pe + 0.125), (e1, py - 0.31, pe + 0.125), (e1, py - 0.20, pe + 0.125), (e0, py - 0.20, pe + 0.125)]); b.flat(TRIM, [(e0, py - 0.2, pe), (e0, y0, pe), (e1, y0, pe), (e1, py - 0.2, pe)])
    b.wall(Side((x0, 0, 0), (0, -1, 0)), [(-y0, pe), (-py + 0.2, pe), (-py + 0.2, pe + 0.14), (-y0, pt - 0.03)]); b.flat(TRIM, [(e0, py - 0.22, pe), (e0, py - 0.22, pe + 0.155), (e0, y0, pt - 0.005), (e0, y0, pe)][::-1])
    b.flat(TRIM, [(e1 + 0.006, py - 0.20, pe - 0.16), (e1 + 0.006, wy, pe - 0.16), (e1 + 0.006, wy, pe + 0.16 + (wy - py + 0.22) * (pt - pe - 0.16) / (y0 - py + 0.22) - 0.004), (e1 + 0.006, py - 0.20, pe + 0.156)])
    b.box((x0, py, 0.36), (w0, y0, 0.46), "paint-8b8f92"); b.box((x0 + 0.06, py + 0.06, -0.3), (w0, y0, 0.36), TRIM, "dt"); xs = (x0 + 0.10, -3.95, -1.55, w0 - 0.10); [b.post(x, py + 0.10, 0.46, pe - 0.18, 0.13) for x in xs]
    b.rail((xs[0] + 0.07, py + 0.10), (xs[1] - 0.07, py + 0.10), 0.46); b.rail((xs[1] + 0.07, py + 0.10), (xs[2] - 0.07, py + 0.10), 0.46); b.rail((x0 + 0.10, y0), (x0 + 0.10, py + 0.17), 0.46, step=0.14)
    [b.box((-1.35, py - 0.30 * i, -0.3), (0.55, py - 0.30 * (i - 1), 0.46 - 0.155 * i), CONCRETE) for i in (1, 2)]
    b.spout(x0, y0, 1, -1, eave, 0.38, 3.35); b.box((x0 + 0.135, y0 - 0.10, pt - 0.02), (x0 + 0.205, y0 - 0.025, 3.5), TRIM); b.spout(w1, y1, -1, 1, eave, 0.38, 0.0)
    b.chimney(-3.3, -2.45, 1.5, 2.1, 6.2, r + 0.75); b.box((2.35, 1.9, 6.4), (2.45, 2.0, r + 0.10), TRIM); b.make()
