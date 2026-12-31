"""Shapes that many assets are made of: boards with their own grain, bent and turned parts, extruded outlines, thin sheets, and small hardware.
Everything keeps its texture coordinates in real meters."""
import math, random
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import *


def rect(w, t, r=0.004, steps=2):
    """A rounded rectangle, w across and t thick, as (a, b) pairs, counterclockwise."""
    r = min(r, w * 0.49, t * 0.49); out = []
    for sx, sy, a0 in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        for i in range(steps + 1): a = math.radians(a0 + 90 * i / steps); out.append((sx * (w / 2 - r) + r * math.cos(a), sy * (t / 2 - r) + r * math.sin(a)))
    return out


def smooth_line(points, steps):
    """Catmull-Rom through points of any size; returns steps + 1 tuples, evenly spread over the spans."""
    out = []; n = len(points)
    for i in range(steps + 1):
        t = i / steps * (n - 1); k = min(int(t), n - 2); u = t - k; p = [points[max(0, min(n - 1, k + d))] for d in (-1, 0, 1, 2)]
        out.append(tuple(0.5 * (2 * p[1][c] + (p[2][c] - p[0][c]) * u + (2 * p[0][c] - 5 * p[1][c] + 4 * p[2][c] - p[3][c]) * u * u + (3 * p[1][c] - p[0][c] - 3 * p[2][c] + p[3][c]) * u ** 3) for c in range(len(points[0]))))
    return out


def turned(name, profile, mat, segments=40, angle=35, around=False, **kw):
    """lathe() with its texture wrapped around instead of smeared. around: the texture's u runs up the side, for wood."""
    o = lathe(name, profile, mat, segments=segments, **kw); me = o.data; su, sv = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    R = max(r for r, _ in profile); turns = max(1, round(2 * math.pi * R * 0.85 / (sv if around else su))); d = {}; s = 0
    for i, (r, z) in enumerate(profile): s += math.dist(profile[i - 1], (r, z)) if i else 0; d[(round(r, 6), round(z, 6))] = s
    keys = list(d); arr = np.array(keys)
    for p in me.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for i in p.loop_indices:
            v = me.vertices[me.loops[i].vertex_index].co; r = math.hypot(v.x, v.y); a = math.atan2(v.y, v.x) if r > 1e-6 else a0; a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi
            q = a / (2 * math.pi) * turns, d[keys[np.abs(arr - (r, v.z)).sum(1).argmin()]]; uv.data[i].uv = (q[1] / su, q[0]) if around else (q[0], q[1] / sv)
    smooth(o, angle); return o


def copy(o, at=(0, 0, 0), turn=0.0, name=None):
    """Another object with the same mesh, moved for good."""
    me = o.data.copy(); me.transform(Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z")); c = bpy.data.objects.new(name or o.name, me); bpy.context.scene.collection.objects.link(c); c["role"] = o["role"]; return c


def slab(name, outline, z0, z1, mat, edge=0.003, strips=None, seed=1, under=0.0, role="shell", steps=2, angle=35):
    """A flat top with any convex-ish outline (counterclockwise x, y) and eased edges, cut lengthwise into glued strips whose grain differs.
    strips: the y values of the glue lines. under: how far the lower edge is cut back (a knife edge)."""
    pts = [Vector(p) for p in outline]; n = len(pts); area = sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n))
    if area < 0: pts = pts[::-1]
    nor = []
    for i in range(n): a, b = (pts[i] - pts[i - 1]).normalized(), (pts[(i + 1) % n] - pts[i]).normalized(); m = Vector((a.y + b.y, -a.x - b.x)); k = max(0.35, 1 + a.dot(b)); nor.append(m / k if m.length > 1e-6 else Vector((a.y, -a.x)))
    prof = [(edge + under, z0)] + ([(edge * 0.0 + 0.0, z0 + (z1 - z0) * 0.62)] if under else [(edge * (1 - math.sin(a)), z0 + edge * (1 - math.cos(a))) for a in (math.radians(90 * i / steps) for i in range(1, steps + 1))]) + [(edge * (1 - math.cos(a)), z1 - edge * (1 - math.sin(a))) for a in (math.radians(90 * i / steps) for i in range(0, steps + 1))]
    bm = bmesh.new(); R = [[bm.verts.new((p.x - q.x * d, p.y - q.y * d, z)) for p, q in zip(pts, nor)] for d, z in prof]
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    bm.faces.new(R[0][::-1]); bm.faces.new(R[-1])
    for y in strips or []: g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, y, 0), plane_no=(0, 1, 0))
    su, sv = material_spec(mat).get("size_m", [1, 1]); uv = bm.loops.layers.uv.new("UVMap"); rnd = random.Random(seed); cuts = [-1e9] + sorted(strips or []) + [1e9]; off = [(rnd.random(), rnd.random(), rnd.choice((-1, 1)), rnd.choice((-1, 1))) for _ in cuts]
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        c = f.calc_center_median(); k = next(i for i in range(len(cuts) - 1) if cuts[i] <= c.y < cuts[i + 1]); du, dv, fx, fy = off[k]
        for l in f.loops:
            p = l.vert.co; down = z1 - p.z                     # the sides carry a strip of the same wood that runs around
            l[uv].uv = (fx * p.x / su + du, fy * p.y / sv + dv) if abs(f.normal.z) > 0.6 else ((p.x if abs(f.normal.y) > abs(f.normal.x) else p.y) / su + du, down / sv + dv)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle); return o


def rounded(points, radius, steps=5):
    """The corners of a polygon (x, y), rounded, with extra points along long sides. radius: one number or one per corner."""
    n = len(points); out = []
    for i in range(n):
        a, b, c = Vector(points[i - 1]), Vector(points[i]), Vector(points[(i + 1) % n]); r = radius[i] if isinstance(radius, (list, tuple)) else radius; u, v = a - b, c - b; k = min(r, u.length * 0.45, v.length * 0.45); s, e = b + u.normalized() * k, b + v.normalized() * k
        for j in range(steps + 1): t = j / steps; out.append(tuple(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t))
    return out


def ground(o, z=0.0):
    """Presses feet that lean flat onto the floor."""
    for v in o.data.vertices:
        if v.co.z < z + 0.0004: v.co.z = z
    o.data.update(); return o


def fuse(name, objs):
    """join(), after giving every part texture coordinates. Parts without any would lose them in the join."""
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
        o.data.uv_layers[0].name = "UVMap"
    return join(name, objs)


def finish(name, bm, mat, role="shell", angle=35, hard=True, fix=True):
    """Turns a bmesh into an object with clean normals."""
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); (harden if hard else smooth)(o, angle); return o


def place(o, at=(0, 0, 0), toward=None, spin=0.0):
    """Turns a part whose axis is +Z toward a direction and moves it."""
    M = Matrix.Rotation(spin, 4, "Z")
    if toward is not None: M = Vector(toward).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ M
    o.data.transform(Matrix.Translation(at) @ M); o.data.update(); return o


def shift_uv(o, du=0.0, dv=0.0):
    for l in o.data.uv_layers[0].data: l.uv = (l.uv[0] + du, l.uv[1] + dv)
    return o


def grain(o, along="x", seed=0):
    k = "xyz".index(along); me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); su, sv = material_spec(me.materials[0].name).get("size_m", [1, 1]); r = random.Random(seed * 7 + 3); du, dv = r.random(), r.random()
    for p in me.polygons:
        n = p.normal; ax = max(range(3), key=lambda i: abs(n[i])); others = [i for i in range(3) if i != k]
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co
            if ax == k: a, b = c[others[0]], c[others[1]] + 0.3
            else: a, b = c[k], c[next(i for i in others if i != ax)] + (0.13 if ax == others[0] else 0.0) + 0.21 * (n[ax] > 0)
            uv.data[l].uv = (a / su + du, b / sv + dv)
    return o


def board(name, lo, hi, mat, along="x", bevel=0.0015, seed=0, role="shell"):
    """A wooden board. The grain runs along x, y, or z, also on its edges, and every seed cuts it from another place in the wood.
    The texture's grain runs along u."""
    o = box(name, lo, hi, mat, bevel=bevel, role=role); return grain(o, along, seed)


def rod(name, points, radii, mat, segments=8, role="dynamic", caps=True, closed=False):
    """A round bar through points, without extra steps between them."""
    P = [Vector(p) for p in points]; m = len(P); bm = bmesh.new(); L = []; x = None
    for i, p in enumerate(P):
        d = ((P[(i + 1) % m] - P[i - 1]) if closed else (P[min(i + 1, m - 1)] - P[max(i - 1, 0)])).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        L.append([bm.verts.new(p + (x * math.cos(a) + y * math.sin(a)) * r) for a in (2 * math.pi * k / segments for k in range(segments))])
    for i in range(m if closed else m - 1):
        a, b = L[i], L[(i + 1) % m]
        for k in range(segments): bm.faces.new((a[k], a[(k + 1) % segments], b[(k + 1) % segments], b[k]))
    if caps and not closed: bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])
    return finish(name, bm, mat, role, 50, hard=False)


def bend(points, steps=6):
    """A smooth line through points."""
    P = [Vector(p) for p in points]; out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        out += [0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / steps for i in range(steps))]
    return out + [P[-1]]


def corner_path(points, r, steps=5):
    """Straight pieces with round corners of radius r."""
    P = [Vector(p) for p in points]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, w = (a - b).normalized(), (c - b).normalized(); half = u.angle(w) / 2; t = r / math.tan(half); m = b + (u + w).normalized() * (r / math.sin(half)); s, e = b + u * t - m, b + w * t - m; total = s.angle(e); ax = s.cross(e).normalized()
        out += [m + Matrix.Rotation(total * i / steps, 3, ax) @ s for i in range(steps + 1)]
    return out + [P[-1]]


def outline(hw, hd, r, corner=4):
    """A rounded rectangle, counterclockwise."""
    pts = []; r = max(r, 1e-5)
    for cx, cy, a0 in ((hw - r, -hd + r, -90), (hw - r, hd - r, 0), (-hw + r, hd - r, 90), (-hw + r, -hd + r, 180)): pts += [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (math.radians(a0 + 90 * i / corner) for i in range(corner + 1))]
    return pts


def prism(name, sections, mat, r=0.003, corner=4, role="shell", angle=30, wall=False, center=(0, 0), hole=None):
    """A solid with a rounded rectangular plan. sections: (z, half width, half depth[, corner radius]) from bottom to top.
    wall: turned so that it hangs on a wall, z becoming the distance from it. hole: sections of an opening through the top, leading down."""
    bm = bmesh.new(); L = [[bm.verts.new((x, y, s[0])) for x, y in outline(s[1], s[2], s[3] if len(s) > 3 else r, corner)] for s in sections]; n = len(L[0])
    for a, b in zip(L, L[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bm.faces.new(L[0][::-1]); bm.faces.new(L[-1])
    if wall: bm.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    o = finish(name, bm, mat, role, angle); o.data.transform(Matrix.Translation((center[0], 0, center[1]) if wall else (*center, 0))); world_uv(o); return o


def extrude(name, poly, depth, mat, axis="y", at=0.0, bevel=0.0, role="shell", angle=35, segments=2):
    """A flat shape with thickness. poly: (a, b) pairs; axis y: a is x and b is z, from y=at to at+depth. axis z: a, b are x, y. axis x: a, b are y, z."""
    P = {"y": lambda a, b, c: (a, c, b), "z": lambda a, b, c: (a, b, c), "x": lambda a, b, c: (c, a, b)}[axis]; bm = bmesh.new(); A, B = [bm.verts.new(P(a, b, at)) for a, b in poly], [bm.verts.new(P(a, b, at + depth)) for a, b in poly]; n = len(poly)
    f = [bm.faces.new(A), bm.faces.new(B[::-1])]
    for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if bevel: bmesh.ops.bevel(bm, geom=list({e for g in f for e in g.edges}), offset=bevel, segments=segments, profile=0.5, affect="EDGES")
    o = finish(name, bm, mat, role, angle, fix=not bevel); world_uv(o); return o


def ribbon(name, points, width, thick, mat, up=(1, 0, 0), role="shell", bevel=0.0008):
    """A flat bar bent along points. up: the direction of its width."""
    P = [Vector(p) for p in points]; W = Vector(up).normalized(); bm = bmesh.new(); L = []; w, t, b = width / 2, thick / 2, bevel
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized(); n = d.cross(W).normalized(); L.append([bm.verts.new(p + W * a + n * c) for a, c in ((w, -t + b), (w, t - b), (w - b, t), (-w + b, t), (-w, t - b), (-w, -t + b), (-w + b, -t), (w - b, -t))])
    for a, b2 in zip(L, L[1:]):
        for k in range(8): bm.faces.new((a[k], a[(k + 1) % 8], b2[(k + 1) % 8], b2[k]))
    bm.faces.new(L[0]); bm.faces.new(L[-1]); o = finish(name, bm, mat, role, 40, hard=False); world_uv(o); return o


def sheet(name, P, mat, thick=0.0012, wrap=False, role="shell", angle=50, uv=None):
    """A thin sheet with two sides and closed edges. P[row][column] are points, rows from bottom to top, the outside on the right of the columns' way."""
    P = [[Vector(p) for p in r] for r in P]; m, n = len(P), len(P[0]); su, sv = material_spec(mat).get("size_m", [1, 1]); bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); Q = []
    for i in range(m):
        row = []
        for j in range(n):
            a, b = (P[i][(j + 1) % n], P[i][j - 1]) if wrap else (P[i][min(j + 1, n - 1)], P[i][max(j - 1, 0)]); c, d = P[min(i + 1, m - 1)][j], P[max(i - 1, 0)][j]; row.append(P[i][j] - (a - b).cross(c - d).normalized() * thick)
        Q.append(row)
    if uv is None:
        U = [[0.0] for _ in P]
        for i in range(m):
            for j in range(1, n + 1): U[i].append(U[i][-1] + (P[i][j % n] - P[i][j - 1]).length)
        V = [0.0]
        for i in range(1, m): V.append(V[-1] + (P[i][0] - P[i - 1][0]).length)
        uv = [[(U[i][j] - U[i][-1] / 2, V[i]) for j in range(n + 1)] for i in range(m)]
    A, B = [[bm.verts.new(p) for p in r] for r in P], [[bm.verts.new(p) for p in r] for r in Q]
    def face(vs, t, flip=False):
        if flip: vs, t = vs[::-1], t[::-1]
        f = bm.faces.new(vs)
        for l, c in zip(f.loops, t): l[lay].uv = (c[0] / su, c[1] / sv)
    cols = n if wrap else n - 1
    for i in range(m - 1):
        for j in range(cols): k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]; face([A[i][j], A[i][k], A[i + 1][k], A[i + 1][j]], t); face([B[i][j], B[i][k], B[i + 1][k], B[i + 1][j]], t, True)
    for i, flip in ((0, True), (m - 1, False)):
        for j in range(cols): k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], (uv[i][j + 1][0], uv[i][j + 1][1] + thick), (uv[i][j][0], uv[i][j][1] + thick)]; face([A[i][j], A[i][k], B[i][k], B[i][j]], t, flip)
    if not wrap:
        for j, flip in ((0, False), (n - 1, True)):
            for i in range(m - 1): t = [uv[i][j], uv[i + 1][j], (uv[i + 1][j][0] + thick, uv[i + 1][j][1]), (uv[i][j][0] + thick, uv[i][j][1])]; face([A[i][j], A[i + 1][j], B[i + 1][j], B[i][j]], t, flip)
    return finish(name, bm, mat, role, angle, hard=False, fix=False)


def screw(at, toward, r, mat, slot="plastic-black-matte", turn=0.6, cross=False, high=0.0012, role="dynamic"):
    """A screw head with its slot, sitting on a surface."""
    h = lathe("screw", [(r, -0.0004), (r, high * 0.35), (r * 0.80, high * 0.80), (r * 0.4, high), (0, high)], mat, segments=14, role=role); smooth(h, 50); out = [h]
    for k in range(2 if cross else 1): s = box("slot", (-r * (0.62 if cross else 0.86), -r * 0.13, high * 0.6), (r * (0.62 if cross else 0.86), r * 0.13, high + 0.00006), slot, 0, role=role); out.append(place(s, spin=k * math.pi / 2))
    return [place(o, at, toward, turn) for o in out]


class Leaves:
    """Thin leaves with two faces, all in one mesh. The texture holds `cells` leaves side by side, stem at the bottom."""
    def __init__(self, cells=1): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap"); self.cells = cells

    def leaf(self, path, width, shape, cell=0, up=(0, 0, 1), nx=2, fold=0.2, wave=0.0, waves=5.0, thick=0.0004, seed=0, twist=0.0):
        """path: points of the middle rib from stem to tip. shape(t): half width at t, at most 1. fold lifts the sides, wave ruffles the rim."""
        P = [Vector(p) for p in path]; n = len(P); T, L, prev = [], [], None; dist = [0.0]
        for a, b in zip(P, P[1:]): dist.append(dist[-1] + (b - a).length)
        for i, p in enumerate(P):
            d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); u = Vector(up) if prev is None else prev; r = d.cross(u); r = (r if r.length > 1e-4 else d.orthogonal()).normalized(); prev = u = r.cross(d).normalized(); t = dist[i] / dist[-1]
            if twist: q = Matrix.Rotation(twist * t, 3, d); r, u = q @ r, q @ u
            w = max(shape(t), 0.0) * width / 2; A, B = [], []; ku, kv = min(1.0, width / 0.020), min(1.0, dist[-1] / 0.080)      # small leaves show less of the picture, so that their veins stay fine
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


def hoop(name, profile, hw, hd, r, mat, corner=4, role="shell", angle=30):
    """A closed frame around a rounded rectangle. profile: closed list of (inset from the outside, z)."""
    bm = bmesh.new(); L = [[bm.verts.new((x, y, z)) for x, y in outline(hw - i, hd - i, max(r - i, 0.0004), corner)] for i, z in profile]; n = len(L[0])
    for a, b in zip(L, L[1:] + L[:1]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    o = finish(name, bm, mat, role, angle); world_uv(o); return o


def pane(name, corners, mat="glass-clear", role="glass"):
    """One flat sheet, counted as a whole pane of glass by the renderer."""
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(c) for c in corners], [], [tuple(range(len(corners)))]); o = add(name, me, mat, role=role); world_uv(o); return o


def stone(name, at, size, mat, seed=0, detail=3, rough=0.28, role="dynamic", spin=0.0):
    """A stone: a ball pushed in and out by noise, with a few flat breaks."""
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=detail, radius=1); off = Vector((seed * 3.1, seed * 1.7, seed * 0.9)); r = random.Random(seed); cuts = [(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized(), r.uniform(0.62, 0.85)) for _ in range(5)]
    for v in bm.verts:
        p = v.co.normalized(); q = p * (1 + rough * noise.noise(p * 1.3 + off) + rough * 0.45 * noise.noise(p * 3.1 + off))
        for n, d in cuts:
            if q.dot(n) > d: q -= n * (q.dot(n) - d) * 0.75
        v.co = Vector((q.x * size[0] / 2, q.y * size[1] / 2, q.z * size[2] / 2))
    bm.transform(Matrix.Translation(at) @ Matrix.Rotation(spin, 4, "Z")); o = finish(name, bm, mat, role, 60, hard=False); world_uv(o); return o


def mitred(name, profile, hw, hh, mat, role="shell", angle=30, seed=0, wall=True):
    """A picture-frame molding with mitred corners, standing against a wall at y=0. profile: closed list of (inset from the outside, distance from the wall). The grain follows each side."""
    bm = bmesh.new(); L = []
    for i, y in profile: L.append([bm.verts.new((sx * (hw - i), -y, sz * (hh - i))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    run = [0.0]
    for (a, b), (c, d) in zip(profile, profile[1:] + profile[:1]): run.append(run[-1] + math.hypot(c - a, d - b))
    uv = bm.loops.layers.uv.new("UVMap"); su, sv = material_spec(mat).get("size_m", [1, 1]); n = len(profile); r = random.Random(seed); off = [(r.random(), r.random()) for _ in range(4)]
    for j in range(n):
        a, b = L[j], L[(j + 1) % n]
        for k in range(4):
            m = (k + 1) % 4; q = [a[k], a[m], b[m], b[k]]; f = bm.faces.new(q)
            for l, t in zip(f.loops, (run[j], run[j], run[j + 1], run[j + 1])): c = l.vert.co; l[uv].uv = ((c.x if k in (0, 2) else c.z) / su + off[k][0], t / sv + off[k][1])
    for e in bm.edges:
        if all(abs(abs(v.co.x) - hw + (hh - abs(v.co.z))) < 1e-6 for v in e.verts) and e.is_valid and (e.verts[0].co.x * e.verts[1].co.x > 0) and (e.verts[0].co.z * e.verts[1].co.z > 0): e.smooth = False
    return finish(name, bm, mat, role, angle, hard=False)


def cushion_box(name, xs, ys, zs, r, mat, shape=None, low=None, role="shell"):
    """An upholstered block with round edges, open grid on every side but the bottom's middle. xs, ys, zs: grid lines. shape(x, y, z, normal) moves points."""
    hx, hy, z0, z1 = xs[-1], ys[-1], zs[0], zs[-1]; low = low or r * 0.5; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); V = {}; su, sv = material_spec(mat).get("size_m", [1, 1])
    def vert(x, y, z):
        key = (round(x, 5), round(y, 5), round(z, 5))
        if key not in V:
            p = Vector((x, y, z)); q = r if z > (z0 + z1) / 2 else low; c = Vector((max(xs[0] + r, min(hx - r, x)), max(ys[0] + r, min(hy - r, y)), max(z0 + low, min(z1 - r, z)))); d = p - c; k = max(abs(d.x) / r, abs(d.y) / r, abs(d.z) / q)
            if d.length > 1e-9 and k > 1e-9: d = Vector((d.x / r, d.y / r, d.z / q)); d = d.normalized() * k; n = d.normalized(); p = c + Vector((d.x * r, d.y * r, d.z * q))
            else: n = Vector((0, 0, 1))
            V[key] = bm.verts.new(p + shape(p, n) if shape else p)
        return V[key]
    def quad(P, T):
        f = bm.faces.new([vert(*p) for p in P])
        for l, t in zip(f.loops, T): l[uv].uv = (t[0] / su, t[1] / sv)
    pairs = lambda s: list(zip(s, s[1:]))
    for a, b in pairs(xs):
        for c, d in pairs(ys): quad([(a, c, z1), (b, c, z1), (b, d, z1), (a, d, z1)], [(a, c), (b, c), (b, d), (a, d)])
        for c, d in pairs(zs): quad([(a, ys[0], c), (b, ys[0], c), (b, ys[0], d), (a, ys[0], d)], [(a, ys[0] - z1 + c), (b, ys[0] - z1 + c), (b, ys[0] - z1 + d), (a, ys[0] - z1 + d)]); quad([(b, hy, c), (a, hy, c), (a, hy, d), (b, hy, d)], [(b, hy + z1 - c), (a, hy + z1 - c), (a, hy + z1 - d), (b, hy + z1 - d)])
    for a, b in pairs(ys):
        for c, d in pairs(zs): quad([(hx, a, c), (hx, b, c), (hx, b, d), (hx, a, d)], [(hx + z1 - c, a), (hx + z1 - c, b), (hx + z1 - d, b), (hx + z1 - d, a)]); quad([(xs[0], b, c), (xs[0], a, c), (xs[0], a, d), (xs[0], b, d)], [(xs[0] - z1 + c, b), (xs[0] - z1 + c, a), (xs[0] - z1 + d, a), (xs[0] - z1 + d, b)])
    return finish(name, bm, mat, role, 70, hard=False, fix=False)


def loft(name, rings, mat, caps=True, seed=1, role="shell", angle=35, hard=True, closed=False, uv_shift=None, flat_ends=True):
    """Skins rings of points into one solid. Grain (u) runs from ring to ring, v around the ring. closed: the last ring joins the first."""
    P = np.array([[tuple(p) for p in r] for r in rings], float); m, n = P.shape[:2]; su, sv = material_spec(mat).get("size_m", [1, 1]); r = random.Random(seed); du, dv = uv_shift or (r.random(), r.random())
    mids = P.mean(1); L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mids, axis=0), axis=1))]); wrap = np.concatenate([P, P[:, :1]], 1); V = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(wrap, axis=1), axis=2), 1)], 1); V = np.repeat(V.mean(0, keepdims=True), m, 0) * 0.5 + V * 0.5
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); B = [[bm.verts.new(p) for p in q] for q in P]
    def face(vs, uvs):
        f = bm.faces.new(vs)
        for l, t in zip(f.loops, uvs): l[lay].uv = (t[0] / su + du, t[1] / sv + dv)
    for i in range(m if closed else m - 1):
        k = (i + 1) % m; Lk = L[k] if k else L[-1] + np.linalg.norm(mids[0] - mids[-1])
        for j in range(n): q = (j + 1) % n; face([B[i][j], B[i][q], B[k][q], B[k][j]], [(L[i], V[i][j]), (L[i], V[i][j + 1]), (Lk, V[k][j + 1]), (Lk, V[k][j])])
    if caps and not closed:
        for i, back in ((0, True), (m - 1, False)):
            c = P[i] - mids[i]; a = c[0] / max(np.linalg.norm(c[0]), 1e-9); nrm = np.cross(c[0], c[n // 4 or 1]); nrm = nrm / max(np.linalg.norm(nrm), 1e-9); b = np.cross(nrm, a); t = [(float(x @ a) * 0.6, float(x @ b)) for x in c]; o = list(range(n)); o = o[::-1] if back else o
            face([B[i][j] for j in o], [t[j] for j in o])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role)
    harden(o, angle) if hard else smooth(o, angle); return o


def bar(name, path, w, t, mat, across=(1, 0, 0), r=0.004, corner=2, ease=0.002, **kw):
    """A wooden or metal bar with a rounded rectangular section along a line. across: which way its width w points (one vector, or one per point); t is
    its thickness. w and t may be lists. The two ends are eased."""
    P = [Vector(p) for p in path]; n = len(P); W = w if isinstance(w, (list, tuple)) else [w] * n; T = t if isinstance(t, (list, tuple)) else [t] * n; A = [Vector(a) for a in across] if isinstance(across[0], (list, tuple, Vector)) else [Vector(across)] * n
    rings = []
    def ring(p, d, a, w, t, r):
        x = (a - d * a.dot(d)).normalized(); y = d.cross(x); return [p + x * u + y * v for u, v in rect(w, t, r, corner)]
    for i in range(n):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized()
        if ease and i == 0:
            e = ease; rings.append(ring(P[0], d, A[0], W[0] - 2 * e, T[0] - 2 * e, max(r - e, 0.0004))); rings.append(ring(P[0] + d * e * 0.3, d, A[0], W[0] - 0.6 * e, T[0] - 0.6 * e, r)); rings.append(ring(P[0] + d * e, d, A[0], W[0], T[0], r))
        elif ease and i == n - 1:
            e = ease; rings.append(ring(P[i] - d * e, d, A[i], W[i], T[i], r)); rings.append(ring(P[i] - d * e * 0.3, d, A[i], W[i] - 0.6 * e, T[i] - 0.6 * e, r)); rings.append(ring(P[i], d, A[i], W[i] - 2 * e, T[i] - 2 * e, max(r - e, 0.0004)))
        else: rings.append(ring(P[i], d, A[i], W[i], T[i], r))
    return loft(name, rings, mat, **kw)


def round_corners(points, radius, steps=4):
    """Turns the corners of a bent wire into arcs."""
    P = [Vector(p) for p in points]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b), (c - b); r = min(radius, u.length * 0.49, v.length * 0.49); s, e = b + u.normalized() * r, b + v.normalized() * r
        for i in range(steps + 1): t = i / steps; out.append(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t)
    return out + [P[-1]]
