"""Three small trophies without any writing."""
from lowerkit import *


def build():
    G, S = "metal-brass-polished", "granite-black"; p = []
    for x, h, w in ((-0.21, 0.050, 0.075), (0.0, 0.030, 0.062), (0.20, 0.030, 0.062)): p.append(box("base", (x - w / 2, -w / 2, 0), (x + w / 2, w / 2, h), S, 0.002)); p.append(box("plate", (x - w * 0.33, -w / 2 - 0.0008, h * 0.25), (x + w * 0.33, -w / 2 + 0.0004, h * 0.75), G, 0.0003, role="dynamic"))
    q = [box("column", (-0.228, -0.018, 0.050), (-0.192, 0.018, 0.165), "vinyl-turquoise", 0.003), turned("cap", [(0, 0), (0.026, 0), (0.026, 0.006), (0.012, 0.012), (0.008, 0.022), (0.010, 0.030), (0, 0.030)], G, segments=24)]; q[1].data.transform(Matrix.Translation((-0.21, 0, 0.165)))
    star = [(-0.21 + (0.036 if i % 2 == 0 else 0.015) * math.sin(math.pi * i / 5), 0.230 + (0.036 if i % 2 == 0 else 0.015) * math.cos(math.pi * i / 5)) for i in range(10)]; q.append(extrude("star", star, 0.008, G, at=-0.004, bevel=0.0015))
    cup = turned("cup", [(0, 0), (0.021, 0), (0.021, 0.004), (0.007, 0.010), (0.0055, 0.030), (0.009, 0.036), (0.026, 0.055), (0.031, 0.085), (0.032, 0.105), (0.0335, 0.107), (0.0325, 0.109), (0.030, 0.106), (0.024, 0.060), (0, 0.045)], G, segments=36); cup.data.transform(Matrix.Translation((0, 0, 0.030))); q.append(cup)
    for s in (-1, 1): q.append(rod("handle", bend([(s * 0.030, 0, 0.128), (s * 0.048, 0, 0.126), (s * 0.050, 0, 0.105), (s * 0.028, 0, 0.088)], 5), 0.0026, G, segments=8))
    ball = turned("ball", [(0.028 * math.sin(math.pi * i / 14), 0.028 - 0.028 * math.cos(math.pi * i / 14)) for i in range(15)], "metal-nickel-polished", segments=28); ball.data.transform(Matrix.Translation((0.20, 0, 0.070))); stem = turned("stem", [(0, 0), (0.018, 0), (0.018, 0.004), (0.006, 0.012), (0.006, 0.036), (0.013, 0.043), (0.008, 0.044)], G, segments=24); stem.data.transform(Matrix.Translation((0.20, 0, 0.030))); q += [ball, stem]; fuse("trophies", p + q)
