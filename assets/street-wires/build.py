"""The wires along the street, and one down to the house across the road. In house coordinates. See assets/street-kit/poles.py."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "street-kit"))
from ground import *

from poles import AT, CABLES, LINE, NEUTRAL, PINS
MAT = "paint-2b2b2c"


def build():
    v, f = [], []
    def wire(a, b, sag, r, n=16, sides=5):
        a, b = V(a), V(b); d = (b - a).normalized(); s = d.cross(V((0, 0, 1))).normalized(); u = s.cross(d); k = len(v)
        for i in range(n + 1): t = i / n; p = a.lerp(b, t) - V((0, 0, 4 * sag * t * (1 - t))); v.extend(p + (s * math.cos(q) + u * math.sin(q)) * r for q in (2 * math.pi * j / sides for j in range(sides)))
        f.extend((k + (i + 1) * sides + j, k + (i + 1) * sides + (j + 1) % sides, k + i * sides + (j + 1) % sides, k + i * sides + j) for i in range(n) for j in range(sides))
    spot = lambda x, y, z, dx=0.0: V(at(x, LINE, land(x, LINE))) + V((-dx, -y, z))                                        # the poles are turned by 180 degrees
    for x0, x1 in zip(AT, AT[1:]):
        for i, (y, z) in enumerate(PINS): wire(spot(x0, y, z + 0.012, 0.165 if i < 2 else 0.13), spot(x1, y, z + 0.012, 0.165 if i < 2 else 0.13), 0.62 + 0.05 * i, 0.009)
        wire(spot(x0, *NEUTRAL), spot(x1, *NEUTRAL), 0.72, 0.010)
        for (y, z), r, s in zip(CABLES, (0.017, 0.026), (0.60, 0.78)): wire(spot(x0, y - 0.035, z), spot(x1, y - 0.035, z), s, r)
    p = spot(13, NEUTRAL[0], NEUTRAL[1]); wire(p, (15.35, -32.66, 5.02), 0.42, 0.016, 12)                              # to the butter yellow house
    me = bpy.data.meshes.new("wires"); me.from_pydata(v, [], f); o = add("wires", me, MAT, role="dynamic"); me.polygons.foreach_set("use_smooth", [True] * len(f)); me.update()
