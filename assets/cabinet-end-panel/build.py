"""End of the lower cabinets beside the range: a painted panel with a cap strip, a baseboard, a towel bar, and a sliver of granite on top."""
from cabinetry import *


def build():
    a, b = -0.060, 0.0695; face, wall = -0.292, 0.322
    P = [board((a, face, 0), (b, wall, 0.8735), bevel=0.002), board((a - 0.006, face - 0.004, 0.826), (b - 0.002, wall - 0.001, 0.8737), bevel=0.002, seed=1), board((a - 0.012, face - 0.002, 0), (a + 0.002, wall, 0.093), bevel=0.0015, seed=2), board((a - 0.008, face, 0.0925), (a + 0.002, wall, 0.100), bevel=0.003, seed=3)]
    finish("panel", P); slab("counter", -0.07, b + 0.0005, -0.32, wall, 0.914, ends=(True, False), radius=(0.03, 0), offset=(0.7, 0.2))
    y0, y1, z, x = -0.235, 0.215, 0.775, a - 0.048; parts = [tube("bar", [Vector((x, y0 - 0.012, z)), Vector((x, 0, z)), Vector((x, y1 + 0.012, z))], [0.0048] * 3, NICKEL, segments=12)]
    for y in (y0, y1):
        o = lathe("post", [(0.0, 0.0), (0.0135, 0.0), (0.0135, 0.003), (0.0095, 0.0065), (0.0062, 0.011), (0.0056, 0.036), (0.0078, 0.040), (0.0088, 0.048), (0.0074, 0.055), (0.0, 0.058)], NICKEL, segments=14); o.data.transform(Matrix.Translation((a, y, z)) @ Matrix.Rotation(math.radians(-90), 4, "Y")); parts.append(o)
    finish("towel-bar", parts, "dynamic")
