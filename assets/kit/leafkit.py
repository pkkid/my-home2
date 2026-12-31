"""Leaves, stalks, and pot soil for the small house plants, all gathered in one mesh per kind. Used by the three potted plants."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import add, smooth


class Leaves:
    def __init__(self): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")

    def leaf(self, at, forward, up, length, width, outline, cell, cells=2, nx=2, ny=7, fold=0.25, droop=0.5, curl=0.1, thick=0.0005, seed=0, lobe=0.0, disc=False):
        """A thin leaf with two faces. outline(t): half width at t from stem (0) to tip (1), at most 1. droop bends it down along its length (radians)."""
        f = Vector(forward).normalized(); u = Vector(up); r = f.cross(u).normalized(); u = r.cross(f); M = Matrix((r, f, u)).transposed(); at = Vector(at); top, low = [], []; y = z = 0.0; an = droop * -0.25
        cx, cy = cell % cells, cell // cells; off = Vector((seed * 1.7, seed * 0.9, seed * 2.3))
        for j in range(ny + 1):
            t = j / ny; tt = 0.5 - 0.5 * math.cos(math.pi * t) if disc else 1 - (1 - t) ** 1.25; w = max(outline(tt), 0.0) * width / 2; A, B = [], []
            if j: step = (tt - prev) * length; an += droop * (tt - prev) * 1.3; y += math.cos(an) * step; z -= math.sin(an) * step
            prev = tt; row = [0.0] if w < 1e-5 else [i / nx for i in range(-nx, nx + 1)]
            for s in row:
                x = s * w; h = abs(s) ** 1.3 * w * fold + curl * w * 0.5 * noise.noise(Vector((s * 1.6, tt * 2.6, 0)) + off) * 2; p = Vector((x * (1 - 0.12 * fold), y - lobe * length * abs(s) ** 1.6 * max(0, 1 - tt / 0.3) ** 1.5, z + h)); edge = abs(s) == 1 or w < 1e-5; n = Vector((-s * fold * 0.9, math.sin(an), math.cos(an))).normalized(); d = thick * (0.15 if edge else 1)
                uv = ((cx + 0.5 + s * outline(tt) * 0.49) / cells, (cy + 0.015 + tt * 0.97) / cells)
                a = self.bm.verts.new(at + M @ (p + n * d / 2)); A.append((a, uv)); B.append((a if edge else self.bm.verts.new(at + M @ (p - n * d / 2)), uv))
            top.append(A); low.append(B)
        for rows, back in ((top, 0), (low, 1)):
            for a, b in zip(rows, rows[1:]):
                n = max(len(a), len(b))
                for i in range(n - 1): self.face([a[min(i, len(a) - 1)], a[min(i + 1, len(a) - 1)], b[min(i + 1, len(b) - 1)], b[min(i, len(b) - 1)]], back)

    def face(self, q, back):
        q = [v for i, v in enumerate(q) if v[0] not in [w[0] for w in q[:i]]]
        if len(q) < 3: return
        if back: q = q[::-1]
        if self.bm.faces.get([v[0] for v in q]): return
        f = self.bm.faces.new([v[0] for v in q])
        for l, v in zip(f.loops, q): l[self.uv].uv = v[1]

    def fat(self, at, forward, up, length, width, height, outline, cell, cells=4, ny=6, bend=0.5, rim=8):
        """A thick, juicy leaf: flat on top, round below."""
        f = Vector(forward).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f); M = Matrix((r, f, u)).transposed(); at = Vector(at); rows = []; y = z = 0.0; an = 0.0; prev = 0.0
        for j in range(ny + 1):
            t = 1 - (1 - j / ny) ** 1.4; an += bend * (t - prev); y += math.cos(an) * (t - prev) * length; z += math.sin(an) * (t - prev) * length; prev = t; w = outline(t) * width / 2; h = height * (0.35 + 0.65 * min(1, outline(t))) * (1 if t < 0.98 else 0.2); row = []
            if j == ny: row = [(self.bm.verts.new(at + M @ Vector((0, y, z))), ((cell + 0.5) / cells, 0.995))] * rim
            else:
                for i in range(rim): a = i / rim * 2 * math.pi; c, s = math.cos(a), math.sin(a); hh = 0.28 * h * s if s > 0 else 0.72 * h * s; p = Vector((c * w, y - math.sin(an) * hh, z + math.cos(an) * hh + 0.10 * w * c * c)); row.append((self.bm.verts.new(at + M @ p), ((cell + 0.5 + 0.46 * c) / cells, t)))
            rows.append(row)
        for a, b in zip(rows, rows[1:]):
            for i in range(rim): self.face([a[(i + 1) % rim], a[i], b[i], b[(i + 1) % rim]], 0)

    def done(self, name, mat, role="dynamic"):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, mat, role=role); smooth(o, 75); return o


class Stalks:
    def __init__(self): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")

    def stalk(self, points, r0, r1, sides=5, steps=6):
        """A round stalk along a bezier curve through 3 or 4 control points."""
        P = [Vector(p) for p in points]; rings = []
        def at(t):
            q = P
            while len(q) > 1: q = [a.lerp(b, t) for a, b in zip(q, q[1:])]
            return q[0]
        for j in range(steps + 1):
            t = j / steps; p, d = at(t), (at(min(1, t + 0.02)) - at(max(0, t - 0.02))).normalized(); x = d.cross(Vector((0.31, 0.93, 0.17))).normalized(); y = x.cross(d); r = r0 + (r1 - r0) * t
            rings.append([self.bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (i / sides * 2 * math.pi for i in range(sides))])
        L = (P[-1] - P[0]).length
        for j, (a, b) in enumerate(zip(rings, rings[1:])):
            for i in range(sides):
                f = self.bm.faces.new((a[i], a[i - 1], b[i - 1], b[i]))
                for l, (u, v) in zip(f.loops, ((i, j), (i - 1, j), (i - 1, j + 1), (i, j + 1))): l[self.uv].uv = (u / sides * 0.25, v / steps * L / 0.05)
        self.bm.faces.new(rings[-1]); return at(1), (at(1) - at(0.94)).normalized()

    def done(self, name, mat, role="dynamic"):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:]); me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, mat, role=role); smooth(o, 70); return o


def soil(name, inside, z, seed=1, rings=6, segments=20, dome=0.004, role="dynamic"):
    """Uneven potting soil. inside(angle): how far it reaches."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); rows = []
    for j in range(rings + 1):
        t = j / rings; rows.append([bm.verts.new((c * t * inside(a), s * t * inside(a), z + dome * (1 - t * t) + (0.0022 * noise.noise(Vector((c * t * inside(a) * 90, s * t * inside(a) * 90, seed))) if j else 0))) for a, c, s in ((a, math.cos(a), math.sin(a)) for a in (i / segments * 2 * math.pi for i in range(segments if j else 1)))])
    for a, b in zip(rows, rows[1:]):
        for i in range(segments): bm.faces.new(list(dict.fromkeys([a[i % len(a)], b[i], b[(i + 1) % segments], a[(i + 1) % len(a)]])))
    for f in bm.faces:
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.12, l.vert.co.y / 0.12)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, "soil-potting", role=role); smooth(o, 80); return o


def lathe_uv(o, size):
    """Wraps a texture around a turned pot, in meters."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); big = max(math.hypot(v.co.x, v.co.y) for v in me.vertices); turns = max(1, round(2 * math.pi * big / size)); path = {}
    for p in me.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co; r = math.hypot(c.x, c.y); a = math.atan2(c.y, c.x) if r > 1e-5 else a0; a += round((a0 - a) / (2 * math.pi)) * 2 * math.pi; uv.data[l].uv = (a / (2 * math.pi) * turns, (c.z + abs(r - big) * 0.9) / size) if abs(p.normal.z) < 0.9 else (c.x / size, c.y / size)
    return o
