"""A white and red lighthouse on a gray rock, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    b.sculpt((12, 11, 1), lambda x, y, z: "azure" if (x / 0.049) ** 2 + (y / 0.045) ** 2 < 1 else None, h=F, seg=8)
    b.sculpt((12, 11, 3), lambda x, y, z: ("dark-gray" if (round(x * 125) * 3 + round(y * 125) * 5 + round(z * 104)) % 4 == 0 else "gray") if ((x + 0.004) / 0.042) ** 2 + (y / 0.037) ** 2 < 1 - z / 0.050 else None, origin=(0, 0, F), seg=8, longest=2)
    z = F + 3 * B
    for k in range(11): r = 0.0205 - k * 0.00062; b.round((-0.004, 0, z), (-0.004, 0, z + B), r, "red" if k // 2 % 2 else "white", 28); z += B
    for k, a in ((2, 0), (6, 0), (4, 80), (8, -60)): q = math.radians(a - 90); r = 0.0205 - k * 0.00062; zz = F + 3 * B + k * B; b.M = Matrix.Translation((-0.004 + math.cos(q) * r, math.sin(q) * r, zz)) @ Matrix.Rotation(q + math.pi / 2, 4, "Z"); b.block((-0.0040, -0.0010, 0.0010), (0.0040, 0.0030, 0.0110), "navy"); b.block((-0.0052, -0.0018, -0.0008), (0.0052, 0.0030, 0.0010), "gray")
    b.M = Matrix.Translation((-0.004, -0.0202, F + 3 * B)); b.block((-0.0055, -0.0014, 0), (0.0055, 0.0030, 0.0175), "brown"); b.M = Matrix()
    b.round((-0.004, 0, z), (-0.004, 0, z + F), 0.0215, "dark-gray", 28)
    for k in range(12): q = 2 * math.pi * k / 12; b.round((-0.004 + 0.0200 * math.cos(q), 0.0200 * math.sin(q), z + F), (-0.004 + 0.0200 * math.cos(q), 0.0200 * math.sin(q), z + F + 0.0105), 0.0008, "white", 5)
    ring = [(-0.004 + 0.0200 * math.cos(2 * math.pi * k / 12), 0.0200 * math.sin(2 * math.pi * k / 12), z + F + 0.0108) for k in range(13)]
    for p, q in zip(ring, ring[1:]): b.round(p, q, 0.0010, "white", 6)
    b.round((-0.004, 0, z + F), (-0.004, 0, z + F + 0.0175), 0.0068, "yellow", 16)
    for k in range(6): q = 2 * math.pi * k / 6; b.round((-0.004 + 0.0115 * math.cos(q), 0.0115 * math.sin(q), z + F), (-0.004 + 0.0115 * math.cos(q), 0.0115 * math.sin(q), z + F + 0.0180), 0.0011, "dark-gray", 6)
    zt = z + F + 0.0180; b.round((-0.004, 0, zt), (-0.004, 0, zt + F), 0.0150, "red", 24); b.round((-0.004, 0, zt + F), (-0.004, 0, zt + 2.2 * F), 0.0110, "red", 20); b.round((-0.004, 0, zt + 2.2 * F), (-0.004, 0, zt + 3.4 * F), 0.0065, "red", 16); b.round((-0.004, 0, zt + 3.4 * F), (-0.004, 0, zt + 3.4 * F + 0.008), 0.0011, "dark-gray", 6)
    b.block((0.026, -0.026, F), (0.036, -0.016, F + 0.0125), "white"); b.wedge((0.0245, -0.0275, F + 0.0125), (0.031, -0.0145, F + 0.0195), "red", "-x"); b.wedge((0.031, -0.0275, F + 0.0125), (0.0375, -0.0145, F + 0.0195), "red", "+x")
    center([b.done()])
