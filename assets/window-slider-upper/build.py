"""The front windows upstairs: two double-hung windows side by side, six panes in every sash."""
from openkit import *

W, Z0, Z1, POST = 1.50, 0.82, 1.96, 0.112


def build():
    P = Parts(-0.022); x = W / 2; p = POST / 2; double_hung(P, -x, Z0, -p, Z1, (3, 2)); double_hung(P, p, Z0, x, Z1, (3, 2))
    P.put("post-in", box("p", (-p, -WALL - 0.002, Z0), (p, 0.008, Z1), TRIM, bevel=0)); P.put("post-out", box("p", (-p, 0.008, Z0), (p, WALL + 0.014, Z1), VINYL, bevel=0.002))
    box("casing-post", (-p - 0.004, -WALL - 0.015, Z0 + 0.010), (p + 0.004, -WALL, Z1), TRIM, bevel=0.0025)
    casing("casing-frame", legs(-x, Z0 + 0.010, x, Z1), width=0.080); stool(-x, x, Z0, 0.080, back=-0.034); P.done(); finish()
