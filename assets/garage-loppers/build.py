"""Two long loppers on hooks, red and orange grips."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = []; y = -0.045
    for x, c in ((-0.10, "plastic-red-gloss"), (0.12, "paint-d9702a")):
        p += hook(x, -0.10)
        for s in (-1, 1): p += [rod("arm", bend([(x + s * 0.006, y, -0.13), (x + s * 0.030, y, -0.24), (x + s * 0.034, y, -0.52)], 4), 0.0095, "metal-aluminum-satin" if s < 0 else K, segments=10), rod("grip", [(x + s * 0.034, y, -0.50), (x + s * 0.036, y, -0.66)], 0.0145, c if s > 0 else "rubber-black", segments=12)]
        p += [extrude("blade", [(x - 0.030, -0.13), (x + 0.012, -0.15), (x + 0.018, -0.08), (x + 0.004, -0.005), (x - 0.018, -0.03)], 0.004, S, at=y - 0.004, bevel=0.0008), extrude("hookb", [(x + 0.030, -0.13), (x + 0.018, -0.15), (x + 0.020, -0.08), (x + 0.030, -0.02), (x + 0.040, -0.05)], 0.006, K, at=y + 0.002, bevel=0.0008)]
    fuse("tools", p)
