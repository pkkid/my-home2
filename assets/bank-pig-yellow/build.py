"""A glossy yellow pig with a coin slot in its back, a money bank. An own design."""
from kidkit import *


from plush import *


def build():
    y, k = "plastic-yellow-gloss", "plastic-black-gloss"; b = grow("pig", [((0, 0.010, 0.070), (0.050, 0.066, 0.049)), ((0, -0.050, 0.080), (0.038, 0.036, 0.036)), ((0, -0.083, 0.075), (0.0185, 0.012, 0.0155))] + [((s * 0.027, a, 0.027), (0.0150, 0.0150, 0.027), (0, 0, 0), 3, 0.55) for s in (-1, 1) for a in (-0.028, 0.044)]+ [((s * 0.0255, -0.043, 0.1130), (0.0125, 0.0052, 0.0185), (28, s * 20, s * 14)) for s in (-1, 1)], y, 6000, voxel=0.0018, soften=34, flat=0.004); parts = [bar("snout", [(0, -0.0905, 0.075), (0, -0.0965, 0.075)], 0.036, 0.030, y, across=(1, 0, 0), r=0.0140, corner=8, ease=0.0014)]
    for s in (-1, 1): h, n = on(b, (s * 0.0200, -0.078, 0.0930), (s * 0.45, -1, 0.35)); parts += [bead(h - n * 0.0004, n, 0.0046, k), bead(h + n * 0.0034 + Vector((0, 0, 0.0012)), n, 0.0011, "plastic-white"), ball("nostril", (s * 0.0068, -0.0966, 0.0755), (0.0026, 0.0009, 0.0042), "rubber-black", sub=2)]
    tail = [(0.007 * math.cos(a) * min(1, a), 0.074 + 0.0022 * a, 0.082 + 0.007 * math.sin(a) + 0.0004 * a) for a in np.linspace(0, 8.6, 30)]; parts.append(rod("tail", tail, 0.0026, y, 9)); parts.append(ball("tail-end", tail[-1], (0.0026,) * 3, y, sub=2)); parts.append(patch("slot", b, (0, 0.014, 0.115), (0, 0, 1), 0.0017, 0.0165, "rubber-black", 0.0002, rings=2, sides=20)); fuse("details", parts); ground(None)
