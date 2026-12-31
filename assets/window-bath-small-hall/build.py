"""Small slider of the hall bath: two sashes with 2 x 2 grids, white pulls, stepped casing, stool, and a coved apron."""
from openkit import *

W, Z0, Z1 = 0.59, 1.5, 2.0


def build():
    P = Parts(-0.026); x = W / 2; slider(P, -x, Z0, x, Z1, (2, 2), 0.032, 0.040, 0.008)
    casing("casing-frame", legs(-x, Z0 + 0.010, x, Z1), width=0.080); stool(-x, x, Z0, 0.080, back=-0.038); P.done(); finish()
