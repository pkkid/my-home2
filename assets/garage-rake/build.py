"""Leaf rake, green fan, wood handle."""
from lowerkit import *
from garagekit import pipe
import bathkit as B


W, S, K = 'wood-maple', 'steel-galvanized', 'metal-black-powder'


def hook(x=0.0, z=0.0): return [rod('hook', bend([(x, 0, z + 0.03), (x, -0.012, z), (x, -0.062, z), (x, -0.070, z + 0.022)], 4), 0.0045, K, segments=8), box('hp', (x - 0.012, -0.004, z - 0.01), (x + 0.012, 0, z + 0.045), K, 0.001, role='dynamic')]


def build():
    p = hook(0, 0.0); y = -0.05; p += [rod("shaft", [(0, y, 0.02), (0, y, -1.18)], 0.0125, W, segments=14), box("neck", (-0.03, y - 0.014, -1.24), (0.03, y + 0.014, -1.15), "plastic-green-dark" if (ROOT / "materials/plastic-green-dark").exists() else "paint-2f5d3a", 0.005)]
    for i in range(-9, 10): a = i * 0.052; p.append(ribbon("tine", [(math.sin(a) * r, y - 0.004 - (0.03 if r > 0.35 else 0), -1.20 - math.cos(a) * r) for r in (0.0, 0.2, 0.36, 0.385)], 0.009, 0.0022, "paint-2f5d3a", up=(0, 1, 0)))
    p.append(rod("bar", [(math.sin(i * 0.052) * 0.22, y - 0.008, -1.20 - math.cos(i * 0.052) * 0.22) for i in range(-9, 10)], 0.003, "paint-2f5d3a", segments=6)); fuse("tool", p)
