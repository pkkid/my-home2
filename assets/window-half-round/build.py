"""The half-round window of the breakfast nook: one pane in a white frame, with trim that follows the arch."""
from openkit import *

W, Z0, H = 1.6, 2.225, 0.78


def build():
    P = Parts(-0.030); a = W / 2; frame(P, arch(0, Z0, a, H), 0.027); sash(P, arch(0, Z0 + 0.027, a - 0.027, H - 0.054), 0.032, 0.002)
    casing("casing-arch", bow(0, Z0, a, H, 64), width=0.083, angle=35); P.done(); finish()
