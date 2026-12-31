"""A low clipped hedge, 5.2 m long, for the far side of the street: a soft dark body covered with leaves."""
import random
from bl.common import *
from mathutils import noise


def build():
    W, D, H = 5.2, 0.62, 0.78; rnd = random.Random(6); bm = bmesh.new(); nx = 64
    prof = [(-0.46, 0.0), (-0.49, 0.25), (-0.49, 0.55), (-0.46, 0.80), (-0.36, 0.95), (-0.15, 1.0), (0.15, 1.0), (0.36, 0.95), (0.46, 0.80), (0.49, 0.55), (0.49, 0.25), (0.46, 0.0)]
    def spot(i, p):
        t = i / nx; e = min(t, 1 - t) * W; k = 1 - 0.35 * max(0, 1 - e / 0.12) ** 2; x = (t - 0.5) * (W - 0.10); q = Vector((x, p[0] * D * k * 0.94, p[1] * H * (0.95 + 0.05 * k) - 0.03)); return q + Vector((noise.noise(q * 5), noise.noise(q * 5 + Vector((9, 0, 0))), noise.noise(q * 5 + Vector((0, 7, 0))) * (p[1] > 0.1))) * 0.045 + Vector((noise.noise(q * 11), noise.noise(q * 11 + Vector((5, 0, 0))), noise.noise(q * 11 + Vector((0, 3, 0))) * (p[1] > 0.1))) * 0.022
    rows = [[bm.verts.new(spot(i, p)) for p in prof] for i in range(nx + 1)]
    for a, b in zip(rows, rows[1:]):
        for j in range(len(prof) - 1): bm.faces.new((a[j], a[j + 1], b[j + 1], b[j]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("body"); bm.to_mesh(me); faces = [(f.calc_area(), [v.co.copy() for v in f.verts], f.normal.copy()) for f in bm.faces]; bm.free(); body = add("body", me, "hedge-clipped-green", role="dynamic"); smooth(body, 80); world_uv(body)
    v, f = [], []; pick = rnd.choices(faces, [a for a, *_ in faces], k=3000)
    for _, P, n in pick:
        a, b, c = P[0], P[1], P[2 if len(P) < 4 or rnd.random() < 0.5 else 3]; s, t = rnd.random(), rnd.random(); s, t = (1 - s, 1 - t) if s + t > 1 else (s, t); p = a + (b - a) * s + (c - a) * t + n * rnd.uniform(-0.004, 0.016); way = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0.5, 1))); way = (way - n * way.dot(n) * 0.65).normalized(); up = (n + Vector((rnd.gauss(0, 0.45), rnd.gauss(0, 0.45), rnd.gauss(0.25, 0.4)))).normalized(); side = way.cross(up).normalized(); l = rnd.uniform(0.026, 0.046); w = l * 0.30; k = len(v)
        v += [p, p + way * l * 0.5 + side * w, p + way * l, p + way * l * 0.5 - side * w]; f.append((k, k + 1, k + 2, k + 3) if side.cross(way).dot(n) > 0 else (k, k + 3, k + 2, k + 1))
    me = bpy.data.meshes.new("leaves"); me.from_pydata(v, [], f); me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c for q in f for i in q for c in ((0.5, 0), (0.98, 0.5), (0.5, 1), (0.02, 0.5))[i % 4]]); add("leaves", me, "leaf-gloss-dark", role="dynamic")
