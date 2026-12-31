"""Two bent steel brackets with rubber sleeves, each screwed to a stud. A ladder lies in them on its side."""
from bl.common import *


def pipe(name, points, radii, mat, **kw): return tube(name, [Vector(p) for p in points], radii, mat, **kw)

STEEL, RUB = "steel-galvanized", "plastic-red-gloss"
AT = 0.9


def build():
    P = []
    for s in (-1, 1):
        x = s * AT; P.append(box("plate", (x - 0.016, -0.004, -0.095), (x + 0.016, 0.0, 0.040), STEEL, bevel=0.0012))
        for z in (-0.078, 0.022): o = lathe("screw", [(0, 0.0035), (0.004, 0.003), (0.0062, 0.0008), (0.0064, 0)], STEEL, segments=12); o.data.transform(Matrix.Translation((x, -0.004, z)) @ Matrix.Rotation(math.pi / 2, 4, "X")); P.append(o)
        P.append(pipe("arm", [(x, -0.002, -0.0065), (x, -0.06, -0.0065), (x, -0.160, -0.0065), (x, -0.172, -0.004), (x, -0.179, 0.006), (x, -0.181, 0.035)], [0.0045] * 6, STEEL, segments=8))
        P.append(pipe("sleeve", [(x, -0.030, -0.0065), (x, -0.160, -0.0065), (x, -0.172, -0.004), (x, -0.179, 0.006), (x, -0.181, 0.038)], [0.0064] * 5, RUB, segments=9)); P.append(pipe("brace", [(x, -0.003, -0.074), (x, -0.105, -0.010)], [0.0042] * 2, STEEL, segments=8))
    for o in P:
        if not o.data.uv_layers: world_uv(o)
    o = join("ladder-hooks", P); o["role"] = "dynamic"
