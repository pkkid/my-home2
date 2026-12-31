"""Green lawn spreader hung by its handle."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    E = "paint-1f5a3a"; p = hook(-0.12) + hook(0.12); y = -0.05; p += [pipe([(-0.17, y - 0.02, -0.62), (-0.17, y, -0.02), (-0.15, y, 0.006), (0.15, y, 0.006), (0.17, y, -0.02), (0.17, y - 0.02, -0.62)], 0.0115, K, 0.04, 12)]
    h = [[(sx * w, -0.20 + sy * d, z) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z, w, d in ((-0.90, 0.07, 0.06), (-0.62, 0.235, 0.145), (-0.60, 0.250, 0.158), (-0.585, 0.250, 0.158), (-0.60, 0.225, 0.137), (-0.87, 0.05, 0.045))]; p.append(loft("hopper", h, E, seed=1, caps=False))
    p += [B.turned("wheel", [(0, -0.022), (0.05, -0.022), (0.055, -0.012), (0.085, -0.014), (0.104, -0.020), (0.110, 0), (0.104, 0.020), (0.085, 0.014), (0.055, 0.012), (0.05, 0.022), (0, 0.022)], "plastic-black-matte", 32, at=(s * 0.225, -0.17, -1.00), toward=(1, 0, 0)) for s in (-1, 1)] + [rod("axle", [(-0.225, -0.17, -1.0), (0.225, -0.17, -1.0)], 0.008, S), rod("brace", [(-0.17, y - 0.02, -0.62), (-0.10, -0.17, -1.0)], 0.009, K), rod("brace", [(0.17, y - 0.02, -0.62), (0.10, -0.17, -1.0)], 0.009, K), box("gear", (-0.05, -0.23, -0.99), (0.05, -0.13, -0.89), K, 0.01, role="dynamic")]; fuse("spreader", p)
