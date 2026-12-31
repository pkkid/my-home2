"""Kitchen with the dinette, and the pantry: slate tile behind the counters, up to the ceiling cabinets around the window, with one band of small mosaic between two pale rows."""
from bl.house import *
SLATE, DARK, LINER = "tile-slate-running", "tile-mosaic-dark", "ceramic-cream-tall"
TOP = 1.40; HIGH = 2.283; BAND = (1.060, 1.128)


def shell(C):
    for room in ("kitchen", "pantry"): f = finish(room); [mesh_of(f"{room}-{k}", faces(k, room), f[k], atlas="kitchen") for k in ("floor", "ceiling")]
    def look(c, n):
        x, y, z = c
        if n[1] < -0.9 and y > 7.6 and x < -1.162 and 0.9 < z < HIGH: return SLATE
        if n[0] > 0.9 and x < -4.1 and y > 5.44 and 0.9 < z < TOP: return SLATE
        if n[1] > 0.9 and y < 3.8 and 0.9 < z < TOP and (-3.262 < x < -1.79 or -0.70 < x < 0.31): return SLATE
    painted("kitchen", "kitchen", [(0, -1.162), (1, 5.44), (0, -3.262), (0, -1.79), (0, -0.70), (2, 0.9), (2, TOP), (2, HIGH)], look, shift={SLATE: (0, 1.014)}); painted("pantry", "kitchen", [], lambda c, n: None)
    gap = {"gaps": []}
    baseboards("kitchen", "kitchen", 0.13); baseboards("pantry", "kitchen", 0.13); return ["kitchen", "pantry"]


def extras(C):
    A = {"atlas": "kitchen"}; a, b = BAND; t, m = 0.0045, 0.0030
    runs = (((-4.21, 7.742), (-2.966, 7.742), (0, -1)), ((-1.566, 7.742), (-1.162, 7.742), (0, -1)), ((-4.21, 5.44), (-4.21, 7.742), (1, 0)), ((-3.262, 3.691), (-1.79, 3.691), (0, 1)), ((-0.70, 3.691), (0.304, 3.691), (0, 1)))
    lines, strip = [], []
    for (x0, y0), (x1, y1), (nx, ny) in runs:
        q = lambda d, lo, hi: ((min(x0, x1, x0 + nx * d), min(y0, y1, y0 + ny * d), lo), (max(x0, x1, x0 + nx * d), max(y0, y1, y0 + ny * d), hi)); lines += [q(t, a, a + 0.013), q(t, b - 0.013, b)]; strip.append(q(m, a + 0.012, b - 0.012))
    bars("splash-liners", lines, LINER, bevel=0.0015, **A); bars("splash-band", strip, DARK, bevel=0.0, **A)
