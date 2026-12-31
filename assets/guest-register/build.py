"""White slot register in a ceiling tile."""
from lowerkit import *


def build():
    M = "enamel-white-warm"; p = [mitred("frame", [(0, 0), (0, 0.004), (0.003, 0.008), (0.020, 0.010), (0.024, 0.008), (0.024, 0)], 0.28, 0.065, M)]
    for o in p: o.data.transform(Matrix.Rotation(math.radians(90), 4, "X")); o.data.update()
    p.append(box("dark", (-0.257, -0.042, -0.0016), (0.257, 0.042, -0.0004), "plastic-black-matte", 0, role="dynamic"))
    for i in range(26): x = -0.245 + 0.49 * i / 25; p.append(bar("fin", [(x, -0.042, -0.006), (x, 0.042, -0.006)], 0.0012, 0.009, M, across=(1, 0, 0), r=0.0004, corner=1, ease=0.0, role="dynamic"))
    p.append(box("mid", (-0.257, -0.003, -0.011), (0.257, 0.003, -0.002), M, 0.001, role="dynamic")); fuse("register", p)
