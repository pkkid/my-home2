"""Outdoor table: five dark planks on two cleats, with a hole for a parasol, on two square loops of black steel tube."""
from bl.common import *
from porchkit import *

WOOD, STEEL = "wood-chestnut-dark", "metal-black-powder"


def build():
    w, d, h, t = 0.65, 0.41, 0.74, 0.027; parts = []; n = 5; b = (2 * d - (n - 1) * 0.003) / n; r = random.Random(3)
    hole = lathe("cutter", [(0, h - 0.1), (0.0245, h - 0.1), (0.0245, h + 0.1), (0, h + 0.1)], WOOD, segments=36)
    for i in range(n):
        y = -d + i * (b + 0.003); o = box("plank", (-w, y, h - t - r.uniform(0, 0.0004)), (w, y + b, h - r.uniform(0, 0.0007)), WOOD, bevel=0.0035)
        if i == 2:
            m = o.modifiers.new("hole", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = hole; apply(o); harden(o, 35)
        parts.append(lay(o, (1, 0, 0), 20 + i))
    bpy.data.objects.remove(hole)
    for s in (-1, 1): parts.append(plank("cleat", (s * 0.40 - 0.045, -d + 0.045, h - t - 0.0250), (s * 0.40 + 0.045, d - 0.045, h - t - 0.0005), WOOD, (0, 1, 0), 30 + s, bevel=0.003))
    ring = lathe("ring", [(0.0245, h - t + 0.002), (0.0205, h - t + 0.002), (0.0205, h + 0.0008), (0.0215, h + 0.0018), (0.0290, h + 0.0018), (0.0300, h + 0.0006), (0.0300, h - 0.0008)], "plastic-black-satin", segments=36, role="shell"); parts.append(ring)
    k = 0.040; zt = h - t - 0.0008                                                      # square tube; the loops stand at the ends, outside the cleats
    for s in (-1, 1):
        x0, x1 = s * 0.555 - k / 2, s * 0.555 + k / 2; y1 = 0.362
        for q in (-1, 1): a0, a1 = sorted((q * y1, q * (y1 - k))); parts.append(box("post", (x0, a0, k + 0.0004), (x1, a1, zt - k - 0.0004), STEEL, bevel=0.003))
        parts.append(box("low", (x0, -y1, 0.0), (x1, y1, k), STEEL, bevel=0.003)); parts.append(box("high", (x0, -y1, zt - k), (x1, y1, zt), STEEL, bevel=0.003))
        for q in (-1, 1): parts += bolt((s * 0.555, q * 0.17, zt - k + 0.0002), (0, 0, -1), r=0.005)
    fuse("table", parts)
