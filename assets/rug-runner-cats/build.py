"""Thin soft runner with rounded corners and an original row of cats. It lies almost flat."""
from kidkit import *


def build():
    W, D, r = 0.575, 0.20, 0.035; nx, ny = 40, 14; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rim = outline(W, D, r, 7)
    def z(x, y): return 0.0052 + 0.0011 * noise.noise(Vector((x * 5, y * 5, 1))) + 0.0005 * noise.noise(Vector((x * 17, y * 17, 4)))
    from mathutils.geometry import delaunay_2d_cdt
    ring = []
    for a, b in zip(rim, rim[1:] + rim[:1]): k = max(1, round((Vector(b) - Vector(a)).length / 0.03)); ring += [Vector(a).lerp(Vector(b), i / k) for i in range(k)]
    inner = [Vector((p.x * (1 - 0.007 / W), p.y * (1 - 0.007 / D))) for p in ring]; pts = inner + [Vector((-W + 2 * W * i / nx, -D + 2 * D * j / ny)) for i in range(1, nx) for j in range(1, ny) if abs(-W + 2 * W * i / nx) < W - 0.02 and abs(-D + 2 * D * j / ny) < D - 0.02 and not (abs(-W + 2 * W * i / nx) > W - r and abs(-D + 2 * D * j / ny) > D - r)]
    co, _, F, *_ = delaunay_2d_cdt(pts, [], [list(range(len(inner)))], 1, 1e-6); V = [bm.verts.new((p.x, p.y, z(p.x, p.y) + 0.0016)) for p in co]; n = len(ring)
    for f in F: q = [V[i] for i in f]; q = q if (q[1].co - q[0].co).cross(q[2].co - q[0].co).z > 0 else q[::-1]; bm.faces.new(q)
    a = [bm.verts.new((p.x * (1 - 0.0015 / W), p.y * (1 - 0.0015 / D), z(p.x, p.y) + 0.0002)) for p in ring]; b = [bm.verts.new((p.x, p.y, 0.0028)) for p in ring]; c = [bm.verts.new((p.x * (1 - 0.001 / W), p.y * (1 - 0.001 / D), 0.0)) for p in ring]
    for lo, hi in ((a, V[:n]), (b, a), (c, b)):
        for i in range(n): bm.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    bm.faces.new(c[::-1])
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (0.5 + l.vert.co.x / 1.15, 0.5 + l.vert.co.y / 0.40)
    me = bpy.data.meshes.new("rug"); bm.to_mesh(me); bm.free(); o = add("rug", me, "print-cat-runner", role="shell"); smooth(o, 60)
