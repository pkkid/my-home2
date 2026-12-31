"""Bottle of orange juice with an orange cap."""
from groceries import *


def build():
    r = lambda d, z, c=0.024: (-0.044 + d, 0.044 - d, -0.044 + d, 0.044 - d, max(c - d * 0.3, 0.006), z); J = "juice-orange"
    P = [loft("bottle", [r(0.010, 0.0008), r(0.004, 0.0015), r(0.0010, 0.006), r(0, 0.012), r(0, 0.040), r(0.0010, 0.043), r(0.0014, 0.046), r(0.0014, 0.121), r(0.0010, 0.124), r(0, 0.127), r(0, 0.140), r(0.0030, 0.152), r(0.0100, 0.165, 0.028), r(0.0190, 0.177, 0.0245), r(0.0265, 0.1860, 0.0174), r(0.0290, 0.1900, 0.0149), r(0.0290, 0.1960, 0.0149)], J, plane="xy", k=6, hard=False, angle=50)]
    q = [(x, y) for x, y in rr(-0.0428, 0.0428, -0.0428, 0.0428, 0.0238, 8)]; q = q + q[:1]; L = [0.0]                                  # the label follows the rounded square
    for a, b in zip(q, q[1:]): L.append(L[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    V = [(x, y, z) for x, y in q for z in (0.0475, 0.1195)]; me = bpy.data.meshes.new("label"); me.from_pydata(V, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(q) - 1)]); l = me.uv_layers.new(name="UVMap"); U = []
    off = min(range(len(q)), key=lambda i: abs(q[i][0]) + (9 if q[i][1] > 0 else 0)); start = L[off] / L[-1] if abs(q[off][0]) < 0.004 else next(((L[i] + (0 - q[i][0]) / (q[i + 1][0] - q[i][0]) * (L[i + 1] - L[i])) / L[-1] for i in range(len(q) - 1) if q[i][1] < -0.04 and q[i + 1][1] < -0.04 and q[i][0] * q[i + 1][0] <= 0 and q[i][0] != q[i + 1][0]), 0.0)
    ccw = sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(q, q[1:])) > 0
    for p in me.polygons:
        i = p.index
        for li, (j, v) in zip(p.loop_indices, ((i, 0), (i + 1, 0), (i + 1, 1), (i, 1))): t = (L[j] / L[-1] - start + 0.25); base = math.floor((L[i] + L[i + 1]) / 2 / L[-1] - start + 0.25); t = min(max(t - base, 0.001), 0.999); l.data[li].uv = spot("juice", t if ccw else 1 - t, v)
    o = add("label", me, FRIDGE); smooth(o, 60); (o.data.polygons[0].normal.dot(o.data.polygons[0].center * Vector((1, 1, 0)) if False else Vector((o.data.polygons[0].center.x, o.data.polygons[0].center.y, 0))) < 0) and o.data.flip_normals(); P.append(o)
    c = together("cap", [cap(0.0190, 0.1945, 0.2130, "plastic-orange-red")], "dynamic"); c.data.transform(Matrix.Translation((0, 0, -0.0008))); P += [lathe("ring", [(0.0188, 0.1905), (0.0194, 0.1912), (0.0194, 0.1932), (0.0186, 0.1940)], "plastic-orange-red", segments=32)]; together("juice", P, "dynamic").data.transform(Matrix.Translation((0, 0, -0.0008)))
