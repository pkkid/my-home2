"""Small slider of the half bath: two sashes with 2 x 2 grids, white pulls, stepped casing, stool, and a coved apron."""
from openkit import *

W, Z0, Z1 = 0.51, 1.49, 2.0


def build():
    P = Parts(-0.040); x = W / 2; slider(P, -x, Z0, x, Z1, (2, 2), 0.034, 0.040, 0.008)
    casing("casing-frame", legs(-x, Z0 + 0.010, x, Z1), width=0.080); stool(-x, x, Z0, 0.080, back=-0.052); P.done(); finish()
