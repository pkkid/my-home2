"""Broom, hoe, and garden rake with long handles."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = []; y = -0.05
    for x, m, r in ((-0.22, W, 0.0125), (0.0, "paint-c9a02c", 0.0125), (0.22, W, 0.0135)): p += hook(x) + [rod("shaft", [(x, y, 0.03), (x, y, -1.50)], r, m, segments=14)]
    p += [box("head", (-0.31, y - 0.028, -1.52), (-0.13, y + 0.028, -1.485), W, 0.006), loft("bristle", [[(-0.22 + sx * w, y + sy * d, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((-1.52, 0.085, 0.022), (-1.63, 0.090, 0.030))], "paint-b98f4a", seed=2)]
    p += [box("hoe", (-0.075, y - 0.050, -1.62), (0.075, y - 0.047, -1.52), S, 0.001), pipe([(0, y, -1.48), (0, y, -1.55), (0, y - 0.045, -1.56)], 0.006, S, 0.02, 10), box("rake", (0.03 + 0.03, y - 0.010, -1.535), (0.38 - 0.0, y + 0.002, -1.520), K, 0.002)]
    p += [rod("tooth", [(0.07 + 0.03 * i, y - 0.004, -1.53), (0.07 + 0.03 * i, y - 0.030, -1.60)], [0.0035, 0.0018], K, segments=6) for i in range(11)]; fuse("tools", p)
