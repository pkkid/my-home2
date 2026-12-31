"""Parts shared by the outdoor furniture, lights, pots, and the hardware on walls and roof. The first half is a copy of the entry rooms' kit, so that changes there never move anything here."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import *
from shapes import (bend, board, corner_path, cushion_box, extrude, finish, fuse, grain, hoop, mitred, outline, pane, place, prism, ribbon, rod, screw,
    sheet, shift_uv, stone)


def turned(name, profile, mat, segments=48, around=False, angle=35, **kw):
    """lathe() with texture coordinates in meters that run around the piece."""
    o = lathe(name, profile, mat, segments=segments, **kw); me = o.data; su, sv = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.new(name="UVMap"); R = max(r for r, _ in profile); W = R * 0.85; s = 0; d = []
    if around is False and 2 * math.pi * W / su > 0.75: W = max(1, round(2 * math.pi * W / su)) * su / (2 * math.pi)      # a whole number of pictures around, so that no seam shows
    for i, (r, z) in enumerate(profile): s += math.dist(profile[i - 1], (r, z)) if i else 0; d.append((r, z, s))
    for p in me.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co; r = math.hypot(v.x, v.y); a = math.atan2(v.y, v.x) if r > 1e-6 else a0; a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi; t = min(d, key=lambda q: abs(q[0] - r) + abs(q[1] - v.z))[2]
            a, b = a * W, t; uv.data[l].uv = (b / su, a / sv) if around else (a / su, b / sv)
    smooth(o, angle); return o


def bulb(name, at, toward=(0, 0, 1), size=1.0, segments=20, shape="round"):
    """A lit bulb and its metal cap. `at` is where the glass meets the metal."""
    p = {"round": [(12.6, -2), (13.0, 2), (15.4, 11), (20.0, 23), (25.6, 36), (29.0, 47), (30.0, 56), (28.8, 65), (24.6, 74), (17.0, 81.5), (8.4, 85.6), (0, 86.6)],
         "candle": [(11.0, -2), (12.0, 3), (14.5, 12), (17.0, 22), (17.8, 32), (16.8, 44), (13.6, 57), (9.0, 69), (4.6, 78), (1.6, 83), (0, 84)]}[shape]
    g = lathe(name, [(r * size / 1000, z * size / 1000) for r, z in p], "bulb-warm", segments=segments, role="light"); place(g, at, toward)
    s = turned(name + "-cap", [(0.0110 * size, -0.014 * size), (0.0132 * size, -0.011 * size), (0.0132 * size, 0.0004), (0.0126 * size, 0.0012)], "metal-aluminum-satin", segments=segments, role="dynamic"); return g, place(s, at, toward)


class Leaves:
    """Thin leaves with two faces, all in one mesh. The texture holds `cells` leaves side by side, stem at the bottom."""
    def __init__(self, cells=1): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap"); self.cells = cells

    def leaf(self, path, width, shape, cell=0, up=(0, 0, 1), nx=2, fold=0.2, wave=0.0, waves=5.0, thick=0.0004, seed=0, twist=0.0, whole=False):
        """path: points of the middle rib from stem to tip. shape(t): half width at t, at most 1. fold lifts the sides, wave ruffles the rim."""
        P = [Vector(p) for p in path]; n = len(P); T, L, prev = [], [], None; dist = [0.0]
        for a, b in zip(P, P[1:]): dist.append(dist[-1] + (b - a).length)
        for i, p in enumerate(P):
            d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = Vector(up) if prev is None else prev; r = d.cross(u); r = (r if r.length > 1e-4 else d.orthogonal()).normalized(); prev = u = r.cross(d).normalized(); t = dist[i] / dist[-1]
            if twist: q = Matrix.Rotation(twist * t, 3, d); r, u = q @ r, q @ u
            w = max(shape(t), 0.0) * width / 2; A, B = [], []; ku, kv = min(1.0, width / 0.020), min(1.0, dist[-1] / 0.080)
            if whole: ku = kv = 1.0      # petals show their whole picture. Small leaves show less of the picture, so that their veins stay fine
            for s in ([0.0] if w < 1e-5 else [k / nx for k in range(-nx, nx + 1)]):
                ruffle = wave * width * abs(s) ** 2 * math.sin(t * waves * 2 * math.pi + seed * 1.7 + (1.3 if s < 0 else 0)) if wave else 0; q = p + r * s * w + u * (abs(s) ** 1.4 * w * fold + ruffle); edge = abs(s) == 1 or w < 1e-5; o = u * thick * (0 if edge else 0.5); uv = ((cell + 0.5 + 0.485 * s * shape(t) * ku) / self.cells, 0.012 + 0.976 * (0.5 + (t - 0.5) * kv))
                a = self.bm.verts.new(q + o); A.append((a, uv)); B.append((a if edge else self.bm.verts.new(q - o), uv))
            T.append(A); L.append(B)
        for rows, back in ((T, 0), (L, 1)):
            for a, b in zip(rows, rows[1:]):
                for i in range(max(len(a), len(b)) - 1): self.face([a[min(i, len(a) - 1)], a[min(i + 1, len(a) - 1)], b[min(i + 1, len(b) - 1)], b[min(i, len(b) - 1)]], back)

    def face(self, q, back):
        q = [v for i, v in enumerate(q) if v[0] not in [w[0] for w in q[:i]]]; q = q[::-1] if back else q
        if len(q) < 3 or self.bm.faces.get([v[0] for v in q]): return
        f = self.bm.faces.new([v[0] for v in q])
        for l, v in zip(f.loops, q): l[self.uv].uv = v[1]

    def stalk(self, path, r0, r1, sides=5, cell=0):
        """A round stalk that takes its color from the middle rib of a leaf."""
        P = [Vector(p) for p in path]; R = []
        for i, p in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); x = d.cross(Vector((0.31, 0.93, 0.17))).normalized(); y = x.cross(d); r = r0 + (r1 - r0) * i / (len(P) - 1); R.append([self.bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (k / sides * 2 * math.pi for k in range(sides))])
        for j, (a, b) in enumerate(zip(R, R[1:])):
            for i in range(sides): self.face([(a[i], ((cell + 0.49) / self.cells, 0.03 + 0.5 * j / len(P))), (a[i - 1], ((cell + 0.51) / self.cells, 0.03 + 0.5 * j / len(P))), (b[i - 1], ((cell + 0.51) / self.cells, 0.03 + 0.5 * (j + 1) / len(P))), (b[i], ((cell + 0.49) / self.cells, 0.03 + 0.5 * (j + 1) / len(P)))], 0)
        self.face([(v, ((cell + 0.5) / self.cells, 0.6)) for v in R[-1]], 1)

    def done(self, name, mat, role="dynamic", angle=75):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


# ---------------------------------------------------------------- added for outdoors

def lay(o, way, seed=0):
    """Texture coordinates in meters for a board in any direction: u runs along `way`, v across it, and every seed starts elsewhere in the picture."""
    me = o.data; d = Vector(way).normalized(); uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); r = random.Random(seed * 7 + 3); du, dv = r.random(), r.random(); sizes = [material_spec(m.name).get("size_m", [1, 1]) for m in me.materials]; e = d.orthogonal().normalized(); f = d.cross(e)
    for p in me.polygons:
        su, sv = sizes[p.material_index]; n = p.normal; a, b = (e, f) if abs(n.dot(d)) > 0.8 else (d, None)
        if b is None: b = n.cross(d).normalized()
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c.dot(a) / su + du, c.dot(b) / sv + dv)
    return o


def pole(name, points, radii, mat, segments=12, role="shell", along=False, caps=True, once=False, closed=False, angle=50):
    """rod() whose texture winds around it: u around, v along the pole. along: turned, u along the pole, v around. once: the picture goes around exactly one time."""
    P = [Vector(p) for p in points]; m = len(P); su, sv = material_spec(mat).get("size_m", [1, 1]); bm = bmesh.new(); lay_ = bm.loops.layers.uv.new("UVMap"); L, D, x = [], [0.0], None
    for i, p in enumerate(P):
        d = ((P[(i + 1) % m] - P[i - 1]) if closed else (P[min(i + 1, m - 1)] - P[max(i - 1, 0)])).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        L.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (2 * math.pi * k / segments for k in range(segments))])
        if i: D.append(D[-1] + (p - P[i - 1]).length)
    if closed: D.append(D[-1] + (P[0] - P[-1]).length)
    girth = 2 * math.pi * (radii if not isinstance(radii, (list, tuple)) else max(radii)); full = (sv if along else su) if once else girth
    if closed and not once: full = girth
    for i in range(m if closed else m - 1):
        a, b = L[i], L[(i + 1) % m]
        for k in range(segments):
            f = bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
            for l, (q, t) in zip(f.loops, ((k, D[i]), (k + 1, D[i]), (k + 1, D[i + 1]), (k, D[i + 1]))): q = q / segments * full; l[lay_].uv = (t / su, q / sv) if along else (q / su, t / sv)
    if caps and not closed:
        for ring in (L[0][::-1], L[-1]):
            f = bm.faces.new(ring); c = sum((v.co for v in ring), Vector()) / len(ring); ax = (ring[0].co - c).normalized(); ay = (ring[1].co - c); ay = (ay - ax * ay.dot(ax)).normalized()
            for l in f.loops: q = l.vert.co - c; l[lay_].uv = (q.dot(ax) / su, q.dot(ay) / sv)
    return finish(name, bm, mat, role, angle, hard=False)


def loop_of(points): return [Vector(p) for p in points]


def slab(name, poly, x0, x1, mat, way, seed=0, bevel=0.004, segments=2, axis="x"):
    """A board cut to a side view: poly in (y, z), from x0 to x1."""
    return lay(extrude(name, poly, x1 - x0, mat, axis=axis, at=x0, bevel=bevel, segments=segments), way, seed)


def plank(name, lo, hi, mat, way, seed=0, bevel=0.004): return lay(box(name, lo, hi, mat, bevel=bevel), way, seed)


def bolt(at, toward, r=0.0055, mat="metal-black-powder", turn=0.4): return screw(at, toward, r, mat, turn=turn, cross=True, high=r * 0.42, role="shell")


def turn_all(objs, M):
    for o in objs: o.data.transform(M); o.data.update()
    return objs


def grid_panel(name, P, mat, thick, shift=(0.0, 0.0), role="shell", **kw):
    """sheet() whose texture starts at another place, so that neighboring panels differ."""
    o = sheet(name, P, mat, thick=thick, role=role, **kw); su, sv = material_spec(mat).get("size_m", [1, 1]); return shift_uv(o, shift[0], shift[1])


def bar(name, a, b, wide, thick, mat, up, role="shell", bevel=0.0004): return ribbon(name, [a, b], wide, thick, mat, up=up, role=role, bevel=bevel)


def filament_bulb(at, toward, profile, wires, size=1.0, segments=26, wire=0.0007, stem=True):
    """A clear bulb. profile: (radius, distance) in millimeters from the socket's edge outward. wires: lines of glowing wire, same units.
    Returns the glass, the glowing wires, and the glass stem with its two holders."""
    k = size / 1000; g = lathe("envelope", [(r * k, z * k) for r, z in profile], "glass-clear", segments=segments, role="glass"); f = [rod("filament", [tuple(c * k for c in p) for p in w], wire, "bulb-warm", 6, role="light") for w in wires]; s = []
    if stem:
        z = min(p[2] for w in wires for p in w); s.append(turned("mount", [(0.0045 * size, -0.001), (0.0040 * size, z * k * 0.4), (0.0022 * size, z * k * 0.8), (0, z * k * 0.86)], "glass-frosted-white", 10, role="dynamic"))
        for w in wires[:1]:
            for p in (w[0], w[-1]): s.append(rod("holder", [(0.0012 * size * (1 if p[0] >= 0 else -1), 0, z * k * 0.70), tuple(c * k for c in p)], 0.00035, "metal-aluminum-satin", 5))
    for o in [g] + f + s: place(o, at, toward)
    return g, f, s


def halogen(hw, hh, deep, mat, r=0.012, tube_=0.085):
    """The inside of a floodlight, seen through its glass: it looks along +Z, the front glass is at z=0. Returns pan, glass, glowing tube."""
    pan = loft_(("pan"), [outline3(hw, hh, r, -0.0015), outline3(hw * 0.94, hh * 0.92, r, -deep * 0.25), outline3(hw * 0.60, hh * 0.34, r * 0.4, -deep)], "metal-aluminum-satin", cap=True); glass = pane("front", outline3(hw + 0.001, hh + 0.001, r, 0.0)); L = min(tube_, hw * 1.15); z = -deep * 0.62
    glow = rod("glow", [(-L / 2, 0, z), (L / 2, 0, z)], 0.0046, "bulb-warm", 12, role="light"); ends = [place(turned("end", [(0.0062, 0), (0.0062, 0.012), (0.0045, 0.014), (0, 0.014)], "enamel-white-outdoor", 14), (s * (L / 2 - 0.001), 0, z), (s, 0, 0)) for s in (-1, 1)]
    return pan, glass, glow, ends


def outline3(hw, hd, r, z, corner=4): return [(x, y, z) for x, y in outline(hw, hd, r, corner)]


def loft_(name, rings, mat, role="shell", angle=30, cap=False, flip=False, closed=False):
    """A surface through closed rings of points with the same number of points each. cap: closes the last ring."""
    bm = bmesh.new(); L = [[bm.verts.new(p) for p in r] for r in rings]; n = len(L[0])
    for a, b in zip(L, L[1:] + (L[:1] if closed else [])):
        for k in range(n): q = (a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]); bm.faces.new(q[::-1] if flip else q)
    if cap: bm.faces.new(L[-1] if not flip else L[-1][::-1])
    o = finish(name, bm, mat, role, angle, fix=False); world_uv(o); return o
