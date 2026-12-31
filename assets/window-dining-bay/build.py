"""The wide front window of the dining room: a large picture window between two narrow double-hung windows with grids."""
from openkit import *

W, Z0, Z1 = 3.06, 0.82, 1.97
SIDE, POST = 0.585, 0.100                               # width of each narrow window, and of the posts between


def build():
    P = Parts(-0.036); x0, x1 = -W / 2, W / 2; a, b = x0 + SIDE, x1 - SIDE
    double_hung(P, x0, Z0, a, Z1, (2, 2)); double_hung(P, b, Z0, x1, Z1, (2, 2))
    s = rect(a + POST, Z0, b - POST, Z1); frame(P, s, 0.030); sash(P, rect(a + POST + 0.030, Z0 + 0.030, b - POST - 0.030, Z1 - 0.030), 0.036, 0.006)
    for k, x in enumerate((a, b - POST)):
        P.put("post-in", box("p", (x, -WALL - 0.002, Z0), (x + POST, -0.006, Z1), TRIM, bevel=0)); P.put("post-out", box("p", (x, -0.006, Z0), (x + POST, WALL + 0.014, Z1), VINYL, bevel=0.002))
        box(f"casing-post-{k + 1}", (x + 0.004, -WALL - 0.018, Z0 + 0.010), (x + POST - 0.004, -WALL, Z1), TRIM, bevel=0.0025)
    casing("casing-frame", legs(x0, Z0 + 0.010, x1, Z1), profile=FLAT, width=0.115); stool(x0, x1, Z0, 0.115, back=-0.047, out=0.055, horn=0.02, thick=0.028, apron=(0.014, 0.045))
    P.done(); finish()
