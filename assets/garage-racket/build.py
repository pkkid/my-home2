"""Tennis racket and a badminton racket on hooks."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = hook(-0.15) + hook(0.15); y = -0.035
    for x, w, h, c in ((-0.15, 0.13, 0.17, "paint-d2b22e"), (0.15, 0.105, 0.135, "paint-3a5fa0")):
        cz = -h - 0.0 + 0.01; E = [(x + w * math.cos(2 * math.pi * i / 36), y, cz + h * math.sin(2 * math.pi * i / 36)) for i in range(36)]; p.append(rod("rim", E, 0.0075, c, segments=8, closed=True))
        n = 13
        for i in range(1, n):
            u = -1 + 2 * i / n; q = math.sqrt(1 - u * u); p += [rod("s", [(x + u * w, y, cz - q * h), (x + u * w, y, cz + q * h)], 0.0009, "plastic-white", segments=3), rod("s", [(x - q * w, y + 0.001, cz + u * h), (x + q * w, y + 0.001, cz + u * h)], 0.0009, "plastic-white", segments=3)]
        p += [rod("n", [(x, y, cz - h), (x, y, cz - h - 0.12)], 0.0075, c), rod("grip", [(x, y, cz - h - 0.11), (x, y, cz - h - 0.33)], 0.0150, "plastic-black-matte", segments=10)]
    fuse("rackets", p)
