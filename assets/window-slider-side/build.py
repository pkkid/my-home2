"""The side window of the back left bedroom: two sashes side by side with grids, plain wide casing."""
from openkit import *

W, Z0, Z1 = 1.13, 1.235, 2.05


def build():
    P = Parts(-0.006); x = W / 2; slider(P, -x, Z0, x, Z1, (3, 2), 0.032, 0.042, 0.012)
    casing("casing-frame", legs(-x, Z0 + 0.010, x, Z1), width=0.080, profile=FLAT); stool(-x, x, Z0, 0.080, back=-0.018); P.done(); finish()
