"""A small yellow note that lies flat along its sticky edge at the back and curls up a little in front. The origin is the middle of its underside.
What is written on it changes with every reset, so web/src/engine/lock.ts writes it. The texture coordinates run once over the sheet."""
from bl.common import *


def build():
    n, S = 8, 0.076; V, Q, T = [], [], []
    for side in (0, 1):
        for j in range(n + 1):
            for i in range(n + 1): u, v = i / n, j / n; w = max(0, 1 - v / 0.72); V.append(((u - 0.5) * S, (v - 0.5) * S + 0.0018 * w * w, 0.0003 + 0.0002 * side + 0.0072 * w ** 2.2 * (0.86 + 0.14 * u))); T.append((u, v))
    m = n + 1
    for side in (0, 1):
        for j in range(n):
            for i in range(n): a = side * m * m + j * m + i; q = (a, a + 1, a + m + 1, a + m); Q.append(q if side else q[::-1])
    me = bpy.data.meshes.new("note"); me.from_pydata(V, [], Q); uv = me.uv_layers.new(name="UVMap")
    for l in me.loops: uv.data[l.index].uv = T[l.vertex_index]
    o = add("note", me, "paper-sticky-yellow", role="dynamic"); smooth(o, 60)
