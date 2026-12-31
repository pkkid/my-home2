"""Small potted plants: square and round white pots, soil, thick leaves, and thin blades. All leaves of one kind are one mesh."""
import random
from bathkit import *


def pot_square(top, foot, high, mat="ceramic-white-satin", wall=0.0035, fill=0.012, r=0.004):
    e = lambda w, i=0: rrect(w - 2 * i, w - 2 * i, r + 0.001, 4); k = lambda t: foot + (top - foot) * t; rows = [(e(foot, 0.003), 0), (e(foot, 0.0006), 0.0006), (e(foot), 0.003), (e(k(0.5)), high * 0.5), (e(top), high - 0.0015), (e(top, 0.0008), high), (e(top, wall - 0.0008), high), (e(top, wall), high - 0.0015), (e(k(1 - fill * 1.3 / high), wall), high - fill * 1.3)]
    return stack("pot", rows, mat, role="dynamic", angle=50, last=False) if False else _open("pot", rows, mat)


def pot_round(top, foot, high, mat="ceramic-white-satin", wall=0.003, fill=0.010, seg=28):
    c = lambda a: oval(a, a, seg); k = lambda t: foot + (top - foot) * t; return _open("pot", [(c(foot - 0.003), 0), (c(foot - 0.0005), 0.0006), (c(foot), 0.003), (c(k(0.5)), high * 0.5), (c(top), high - 0.0015), (c(top - 0.0008), high), (c(top - wall + 0.0008), high), (c(top - wall), high - 0.0015), (c(k(1 - fill * 1.3 / high) - wall), high - fill * 1.3)], mat)


def _open(name, rows, mat):
    o = loft(name, [lay(p, z) for p, z in rows], mat, first=True, role="dynamic", angle=50); s = sum(p.normal.z * p.area for p in o.data.polygons if p.center.z < 1e-4)
    if s > 0: o.data.flip_normals()
    smooth(o, 50); return o


def soil(points, z, seed=1):
    m = [lay([(x * k, y * k) for x, y in points], 0) for k in (1.0, 0.8, 0.5, 0.2)]; rows = [[(x, y, z + 0.0016 * noise.noise(Vector((x * 160, y * 160, seed))) + (0.0015 if i else 0)) for x, y, _ in r] for i, r in enumerate(m)]; o = loft("soil", rows, "soil-potting", last=True, role="dynamic", angle=80)
    if sum(p.normal.z for p in o.data.polygons) < 0: o.data.flip_normals()
    world_uv(o); return o


class Greens:
    """cells: how many leaf pictures lie side by side in the texture."""
    def __init__(self, cells=4): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap"); self.cells = cells

    def _skin(self, rows, close):
        for a, b in zip(rows, rows[1:]):
            n = len(a)
            for i in range(n if close else n - 1):
                q = [a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]]; q = [v for k, v in enumerate(q) if v[0] not in [w[0] for w in q[:k]]]
                if len(q) > 2 and not self.bm.faces.get([v[0] for v in q]):
                    f = self.bm.faces.new([v[0] for v in q])
                    for l, v in zip(f.loops, q): l[self.uv].uv = v[1]

    def fat(self, at, way, up, length, width, high, cell, bend=0.5, ny=6, rim=7, shape=None):
        """A juicy leaf: flat on top, round below, with a small point."""
        f = Vector(way).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f); at = Vector(at); y = z = an = prev = 0.0; rows = []; shape = shape or (lambda t: (0.55 + 1.3 * t if t < 0.35 else 1.0) * max(0.0, 1 - max(0, (t - 0.5) / 0.5) ** 2.0))
        for j in range(ny + 1):
            t = 1 - (1 - j / ny) ** 1.35; an += bend * (t - prev); y += math.cos(an) * (t - prev) * length; z += math.sin(an) * (t - prev) * length; prev = t; w = shape(t) * width / 2; h = high * (0.3 + 0.7 * min(1, shape(t)))
            if j == ny: v = self.bm.verts.new(at + f * y + u * z); rows.append([(v, ((cell + 0.5) / self.cells, 0.99))] * rim); break
            row = []
            for i in range(rim): a = i / rim * 2 * math.pi; c, s = math.cos(a), math.sin(a); q = 0.25 * h * s if s > 0 else 0.75 * h * s; row.append((self.bm.verts.new(at + r * (c * w) + f * (y - math.sin(an) * q) + u * (z + math.cos(an) * q + 0.12 * w * c * c)), ((cell + 0.5 + 0.44 * c) / self.cells, 0.01 + 0.97 * t)))
            rows.append(row)
        self._skin(rows, True)

    def blade(self, at, way, up, length, width, cell, droop=0.6, ny=4, fold=0.35, shape=None):
        """A thin leaf, folded a little along its middle, visible from both sides."""
        f = Vector(way).normalized(); r = f.cross(Vector(up)).normalized(); u = r.cross(f); at = Vector(at); y = z = an = prev = 0.0; rows = []; shape = shape or (lambda t: math.sin(math.pi * min(1, 0.12 + 0.88 * t)) ** 0.8 if t < 1 else 0)
        for j in range(ny + 1):
            t = j / ny; an -= droop * (t - prev); y += math.cos(an) * (t - prev) * length; z += math.sin(an) * (t - prev) * length; prev = t; w = shape(t) * width / 2; p = at + f * y + u * z; tv = 0.01 + 0.97 * t; mid = (self.bm.verts.new(p), ((cell + 0.5) / self.cells, tv))
            if w < 1e-5: rows.append([mid] * 3)
            else: rows.append([(self.bm.verts.new(p - r * w + u * w * fold), ((cell + 0.06) / self.cells, tv)), mid, (self.bm.verts.new(p + r * w + u * w * fold), ((cell + 0.94) / self.cells, tv))])
        self._skin(rows, False)

    def done(self, name, mat, both=False, thick=0.0):
        if both:                                           # leaves need a face on both sides: a mirrored copy a hair below
            g = bmesh.ops.duplicate(self.bm, geom=self.bm.verts[:] + self.bm.edges[:] + self.bm.faces[:]); new = [e for e in g["geom"] if isinstance(e, bmesh.types.BMFace)]; vs = [e for e in g["geom"] if isinstance(e, bmesh.types.BMVert)]; self.bm.normal_update()
            for v in vs: v.co -= v.normal * 0.00025
            bmesh.ops.reverse_faces(self.bm, faces=new)
        else: bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces[:])
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 80); return o
