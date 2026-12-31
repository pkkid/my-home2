"""The pouch of Sealed with Wax: red velvet, slumped a little to one side, drawn shut with a golden cord. web/src/letters/pieces.ts makes the same one for the table, so change both."""
import math, random
from mathutils import Vector
from bl.common import *

LINE = [(0.0005, 0), (0.041, 0.0005), (0.053, 0.007), (0.0575, 0.022), (0.054, 0.042), (0.041, 0.06), (0.022, 0.0735), (0.0155, 0.079), (0.0165, 0.084), (0.026, 0.094), (0.0335, 0.104), (0.031, 0.1035), (0.018, 0.09), (0.0005, 0.082)]


def soft(line, n=4):
    """The same outline with rounder bends: a smooth line through all points."""
    out = []
    for k in range(len(line) - 1):
        a, b, c, d = line[max(k - 1, 0)], line[k], line[k + 1], line[min(k + 2, len(line) - 1)]
        for i in range(n):
            t = i / n; out.append(tuple(max(0.0005 if j == 0 else 0, 0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3)) for j in (0, 1)))
    return out + [line[-1]]


def build():
    r = random.Random(23); a0, a1 = r.random() * 6, r.random() * 6
    cloth = lathe("pouch", soft(LINE), "velvet-red", segments=78, role="dynamic")
    for v in cloth.data.vertices:
        x, y, z = v.co; a = math.atan2(y, x); tight = math.exp(-(((z - 0.08) / 0.02) ** 2))
        k = 1 + 0.03 * math.sin(a * 4 + a0) + (0.03 + 0.13 * tight) * math.sin(a * 13 + a1) + 0.02 * math.sin(a * 7 + z * 60)
        v.co = (x * k + z * z * 0.9, y * k * 0.93, z)
    smooth(cloth, 80); x = 0.0057; cords = []
    for i, z in enumerate((0.0772, 0.0806)):
        cords.append(tube(f"ring{i}", [Vector((x + 0.0172 * math.cos(t * math.tau / 24), 0.0172 * math.sin(t * math.tau / 24), z)) for t in range(25)], [0.0014] * 25, "knit-wool-mustard", segments=8, role="dynamic"))
    for s in (-1, 1):
        cords.append(tube(f"end{s}", [Vector(q) for q in ((x + s * 0.004, -0.0165, 0.079), (x + s * 0.014, -0.036, 0.07), (x + s * 0.022, -0.055, 0.034), (x + s * 0.03, -0.06, 0.003), (x + s * 0.04, -0.0615, 0.0016))], [0.0012] * 5, "knit-wool-mustard", segments=7, role="dynamic"))
    for o in (cloth, *cords): world_uv(o)
    world_uv(join("game", [cloth, *cords]))
