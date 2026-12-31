"""A screwdriver with a green and black handle, standing in a double wire ring on the pegboard. Two pegs at x = -0.0127 and 0.0127, the face of the board at y = 0."""
from garagekit import *

D = dict(role="dynamic")

GRN, BLK, C = "plastic-green-tool", "plastic-black-satin", "metal-chrome-brushed"


def build():
    p = []; r = 0.0021; c = V((0, -0.030, 0)); R = 0.0125
    for s in (-1, 1): p.append(pipe([(s * 0.0127, 0.0045, 0.0254 - r), (s * 0.0127, -0.004, 0.0254 - r), (s * 0.0127, -0.004, -r), (s * 0.0127, -0.018, -r)], r, C, bend=0.006, segments=8, steps=3, **D))
    p.append(pipe([c + V((R * math.cos(t), R * math.sin(t), -r)) for t in (2 * math.pi * k / 28 for k in range(28))], r, C, bend=0, segments=8, closed=True, **D)); p.append(pipe([(-0.0127, -0.0045, 0.0100), (0.0127, -0.0045, 0.0100)], r * 0.9, C, bend=0, segments=8, **D))
    # handle: lobed, a black soft zone, a neck that rests in the ring
    def ring(z, a, lobes=0.0): return [c + V(((a + lobes * math.cos(6 * t)) * math.cos(t), (a + lobes * math.cos(6 * t)) * math.sin(t), z)) for t in (2 * math.pi * k / 36 for k in range(36))]
    secs = lambda L: [ring(*q) for q in L]
    p.append(loft(secs([(0.0005, 0.0120), (0.0015, 0.0150), (0.0060, 0.0160), (0.0100, 0.0140), (0.0170, 0.0122), (0.0220, 0.0126, 0.0002)]), GRN, 50, sharp=False, **D)); p.append(loft(secs([(0.0220, 0.0128, 0.0002), (0.0280, 0.0140, 0.0007), (0.0450, 0.0155, 0.0011), (0.0650, 0.0158, 0.0011), (0.0800, 0.0148, 0.0008), (0.0860, 0.0138, 0.0004)]), BLK, 50, sharp=False, **D)); p.append(loft(secs([(0.0860, 0.0136, 0.0004), (0.0900, 0.0140, 0.0006), (0.0980, 0.0138, 0.0004), (0.1030, 0.0115), (0.1050, 0.0070)]), GRN, 50, sharp=False, **D))
    # blade with a flat tip
    p.append(rod(c + V((0, 0, 0.004)), c + V((0, 0, -0.112)), 0.0031, C, 14, **D)); q = lambda z, a, b: [c + V((x * a, y * b, z)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; p.append(loft([q(-0.110, 0.0024, 0.0024), q(-0.118, 0.0038, 0.0017), q(-0.128, 0.0034, 0.0007), q(-0.1300, 0.0033, 0.0005)], "metal-black", 40, **D)); fuse("screwdriver", p, "dynamic")
