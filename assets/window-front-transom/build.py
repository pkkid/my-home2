"""The low window over the front door: a white frame and four upright bars."""
from winkit import *


def build():
    h = Hole("front-transom"); P = Parts(-0.030); frame(P, rect(h.x0, h.z0, h.x1, h.z1), 0.028, back=h.half + PROUD); sash(P, rect(h.x0 + 0.028, h.z0 + 0.028, h.x1 - 0.028, h.z1 - 0.028), 0.018, 0.004, bars=(5, 1)); P.done(); finish()
