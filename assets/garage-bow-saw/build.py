"""Bow saw and a pruning saw."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    y = -0.035; p = hook(-0.12) + hook(0.18); p += [pipe([(-0.22, y, -0.66), (-0.24, y, -0.30), (-0.20, y, -0.004), (-0.08, y, 0.0), (-0.05, y, -0.10), (-0.05, y, -0.66)], 0.010, "plastic-red-gloss", 0.06, 12), box("saw", (-0.215, y - 0.001, -0.665), (-0.05, y + 0.001, -0.635), S, 0), box("saw", (-0.062, y - 0.001, -0.66), (-0.036, y + 0.001, -0.06), S, 0)]
    p += [extrude("blade", [(0.150, -0.10), (0.185, -0.10), (0.200, -0.40), (0.190, -0.58), (0.170, -0.40)], 0.0015, S, at=y, bevel=0), extrude("handle", [(0.145, -0.12), (0.150, 0.01), (0.190, 0.02), (0.215, -0.04), (0.195, -0.12)], 0.022, W, at=y - 0.010, bevel=0.005)]; fuse("tools", p)
