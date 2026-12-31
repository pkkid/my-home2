"""A round brush on a long twisted wire, for the soot in a boiler. It hangs by its loop on a screw hook, brush down. The origin is where the hook meets the wall. The hook stays, the brush can be taken."""
from famkit import *


def build():
    S, y = "steel-galvanized", -0.0275; rod("hook", round_corners([(0, 0.004, 0.004), (0, y, 0.004), (0, y - 0.006, 0.014)], 0.004, 3), 0.0018, S, segments=8, role="dynamic"); z0, z1 = -0.036, -0.505
    P = [rod("loop", [(0.0125 * math.sin(a), y, -0.0085 - 0.0125 * math.cos(a) + 0.0085) for a in (2 * math.pi * k / 20 for k in range(20))], 0.0016, S, segments=7, closed=True, role="dynamic")]
    for s in (0, math.pi): P.append(rod("twist", [(0.0016 * math.cos(s + k * 0.9), y + 0.0016 * math.sin(s + k * 0.9), -0.0125 + (z1 + 0.0125) * k / 110) for k in range(111)], 0.0016, S, segments=5, role="dynamic"))
    r = random.Random(4); V, F = [], []; n = 285                # stiff hairs, wound along the wire
    for k in range(n):
        t = k / n; z = -0.375 - 0.118 * t; a = 2.399 * k; R = 0.0265 * min(1, 6 * t + 0.55, 6 * (1 - t) + 0.45) * r.uniform(0.94, 1.0); d = Vector((math.cos(a), math.sin(a), r.uniform(-0.09, 0.09))); s = Vector((-math.sin(a), math.cos(a), 0)) * 0.0014; c = Vector((0, y, z)); i = len(V)
        V += [c - s * 0.5, c + s * 0.5, c + d * R + s, c + d * R - s, c + Vector((0, 0, -0.0010)), c + Vector((0, 0, 0.0010)), c + d * R + Vector((0, 0, 0.0011)), c + d * R - Vector((0, 0, 0.0011))]
        for q in (0, 4): F += [(i + q, i + q + 1, i + q + 2, i + q + 3), (i + q + 3, i + q + 2, i + q + 1, i + q)]
    me = bpy.data.meshes.new("hair"); me.from_pydata(V, [], F); o = add("hair", me, "brush-bristle-tan", role="dynamic"); world_uv(o); P.append(o)
    P.append(box("tip", (-0.003, y - 0.003, z1 - 0.004), (0.003, y + 0.003, z1 + 0.004), S, 0.001, role="dynamic")); o = fuse("brush", P); o["role"] = "dynamic"
