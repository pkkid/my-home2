"""A steel tip dart, 0.15 long, tip at the origin and pointing along +Y."""
from garagekit import *


def build():
    kw = dict(role="dynamic"); steel, back = "metal-chrome-polished", (0, -1, 0); O = (0, 0, 0)
    point = [(0, 0), (0.00035, 0.0006), (0.00065, 0.003), (0.00105, 0.010), (0.00115, 0.014), (0.00115, 0.032)]
    barrel = [(0.00115, 0.0312), (0.0022, 0.0318), (0.0029, 0.0335), (0.0030, 0.0365)]; z = 0.0370
    while z < 0.0725:                                      # ring grips, closer together and thicker toward the middle
        r = 0.0031 + 0.0007 * math.sin(math.pi * (z - 0.037) / 0.042); barrel += [(r, z), (r, z + 0.0010), (r - 0.00035, z + 0.0013), (r - 0.00035, z + 0.0018)]; z += 0.0021
    barrel += [(0.0032, 0.0745), (0.0030, 0.0800), (0.0026, 0.0815), (0.0017, 0.0820)]
    shaft = [(0.0017, 0.0816), (0.0028, 0.0818), (0.0029, 0.0836), (0.0021, 0.0850), (0.0019, 0.0930), (0.0022, 0.1010), (0.0025, 0.1080), (0.0025, 0.1185), (0.0022, 0.1192), (0, 0.1192)]
    p = [turned(point, O, back, steel, 10, 50, **kw), turned(barrel, O, back, "metal-nickel-polished", 16, 30, **kw), turned(shaft, O, back, "plastic-black-gloss", 12, 40, **kw)]
    fuse("dart", p, "dynamic"); out = [(0.0008, 0.1085), (0.0045, 0.1095), (0.0165, 0.1205), (0.0180, 0.1235), (0.0180, 0.1420), (0.0166, 0.1452), (0.0095, 0.1492), (0.0070, 0.1500), (0.0008, 0.1488)]; fl = []
    for k in range(4):                                     # four wings, a red one beside a black one, thin film folded in the middle
        a = math.radians(45 + 90 * k); f = plate([(r, -y) for r, y in out], 0.00022, "plastic-red-gloss" if k % 2 else "plastic-black-gloss", 0, "xy", -0.00011, **kw); f.data.transform(Matrix.Rotation(a, 4, "Y")); fl.append(f)
    fuse("flights", fl, "dynamic")
