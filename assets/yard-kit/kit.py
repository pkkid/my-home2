"""Modeling helpers for the yard: sawn lumber with real board faces and end grain, bolts, chains, ropes, soft molded plastic, and leaves that know the wind."""
import math, random
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import *

BAND, REPEAT = 0.146, (2.048, 1.022)                 # one board face in materials/lumber-treated-tan and its relatives, and the size of the whole picture
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def mesh_from(name, V, F, mat, T=None, role="shell", angle=35, hard=False, fix=False, index=None):
    """An object from points and faces. T: texture coordinates per face corner, in meters. index: material number per face."""
    bm = bmesh.new(); vs = [bm.verts.new(v) for v in V]; mats = [mat] if isinstance(mat, str) else mat; S = [material_spec(m).get("size_m", [1, 1]) for m in mats]; lay = bm.loops.layers.uv.new("UVMap") if T else None
    for k, f in enumerate(F):
        try: q = bm.faces.new([vs[i] for i in f])
        except ValueError: continue
        if index: q.material_index = index[k]
        if T:
            su, sv = S[index[k] if index else 0]
            for l, t in zip(q.loops, T[k]): l[lay].uv = (t[0] / su, t[1] / sv)
    if fix: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, angle) if hard else smooth(o, angle); return o


def fuse(name, objs):
    """join(), after giving every part texture coordinates. Parts without any would lose them in the join."""
    objs = [o for o in objs if o]
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
        o.data.uv_layers[0].name = "UVMap"
    return join(name, objs)


def shift(o, at=(0, 0, 0), M=None): o.data.transform(Matrix.Translation(at) @ (M or Matrix())); o.data.update(); return o


def hang(o, at):
    """Makes `at` the object's own origin, without moving what is seen."""
    o.data.transform(Matrix.Translation(-Vector(at))); o.location = at; return o


# ---------------------------------------------------------------- wood

def wood(o, along, seed, end="lumber-end-grain"):
    """Runs one sawn board face along every long side of a part, and end grain across its ends. Works in the part's own axes, for any shape cut from a board."""
    me = o.data; a = Vector(along).normalized(); r = random.Random(seed); p1 = a.orthogonal().normalized()
    if abs(a.z) < 0.9: p1 = (Z - a * a.z).normalized()
    p2 = a.cross(p1); P = [v.co.copy() for v in me.vertices]; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); su, sv = REPEAT
    if end and end not in [m.name for m in me.materials]: me.materials.append(material(end))
    sides = {}
    for k, t in enumerate((p2, -p1, -p2, p1)):              # side k looks toward p1, p2, -p1, -p2
        s = [p.dot(t) for p in P]; lo, hi = min(s), max(s); sides[k] = (t, (lo + hi) / 2, min(1, (BAND - 0.004) / max(hi - lo, 1e-6)), r.randrange(7), r.random() * su, r.choice((-1, 1)), r.choice((-1, 1)))
    cell = r.randrange(4); mid = sum(P, Vector()) / len(P); base = len(me.materials) - 1
    for f in me.polygons:
        n = f.normal
        if end and abs(n.dot(a)) > 0.75:
            f.material_index = base; e1, e2 = (n.cross(p1)).normalized(), p1
            for l in f.loop_indices: d = P[me.loops[l].vertex_index] - mid; uv.data[l].uv = ((cell % 2 + 0.5) / 2 + max(-.24, min(.24, d.dot(e1) / 0.32)), (cell // 2 + 0.5) / 2 + max(-.24, min(.24, d.dot(e2) / 0.32)))
            continue
        k = round(math.atan2(n.dot(p2), n.dot(p1)) / (math.pi / 2)) % 4; t, c, q, band, du, fu, fv = sides[k]
        for l in f.loop_indices: p = P[me.loops[l].vertex_index]; uv.data[l].uv = ((p.dot(a) * fu + du) / su, ((band + 0.5) * BAND + fv * (p.dot(t) - c) * q) / sv)
    return o


def prism(name, profile, lo, hi, axis, mat, bevel=0.004, steps=2, role="shell"):
    """A flat shape pushed through from lo to hi along an axis. profile: points in the other two axes, in the order y z, z x, or x y."""
    k = "xyz".index(axis); put = lambda a, b, h: Vector([(h, a, b), (b, h, a), (a, b, h)][k]); bm = bmesh.new()
    if sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(profile, profile[1:] + profile[:1])) < 0: profile = profile[::-1]
    A, B = [bm.verts.new(put(*p, lo)) for p in profile], [bm.verts.new(put(*p, hi)) for p in profile]; n = len(profile); bm.faces.new(A[::-1]); bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
    if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 0.35], offset=bevel, segments=steps, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, 50) if bevel else smooth(o); return o


def lumber(name, lo, hi, mat, along="x", seed=1, bevel=0.004, steps=2, role="shell", end="lumber-end-grain"):
    """A straight piece of sawn wood between two corners."""
    lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); k = "xyz".index(along); i, j = (k + 1) % 3, (k + 2) % 3
    return wood(prism(name, [(lo[i], lo[j]), (hi[i], lo[j]), (hi[i], hi[j]), (lo[i], hi[j])], lo[k], hi[k], along, mat, bevel, steps, role), (X, Y, Z)[k], seed, end)


# ---------------------------------------------------------------- round things

def pipe(name, points, radius, mat, sides=8, role="shell", closed=False, caps=True, angle=60, rough=0.0, seed=1):
    """A round bar or rope through points. radius: one number, one per point, or pairs (across, along up)."""
    P = [Vector(p) for p in points]; n = len(P); V, F, T = [], [], []; x = None; run = 0.0; R = radius if isinstance(radius, (list, tuple)) else [radius] * n; L = []
    for i, p in enumerate(P):
        d = (P[(i + 1) % n if closed else min(i + 1, n - 1)] - P[(i - 1) % n if closed or i else 0]).normalized()
        x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); ra, rb = R[i] if isinstance(R[i], (list, tuple)) else (R[i], R[i])
        if i: run += (p - P[i - 1]).length
        L.append(run); V += [p + x * math.cos(t) * ra + y * math.sin(t) * rb for t in (2 * math.pi * k / sides for k in range(sides))]
    end = run + (P[0] - P[-1]).length
    if closed:                                              # turn the last ring back to meet the first
        d = (P[1] - P[-1]).normalized(); q = V[0] - P[0]; xx = (x - d * x.dot(d)).normalized(); an = math.atan2(q.dot(d.cross(xx)), q.dot(xx)); off = round(an / (2 * math.pi / sides))
    else: off = 0
    for i in range(n if closed else n - 1):
        k = (i + 1) % n
        for j in range(sides):
            jj = (j + 1) % sides; w = -off if k == 0 else 0; r0 = max(R[i]) if isinstance(R[i], (list, tuple)) else R[i]; a, b = 2 * math.pi * r0 * j / sides, 2 * math.pi * r0 * (j + 1) / sides; e = L[k] if k else end
            F.append((i * sides + j, i * sides + jj, k * sides + (jj + w) % sides, k * sides + (j + w) % sides)); T.append(((L[i], a), (L[i], b), (e, b), (e, a)))
    if caps and not closed:
        for i, back in ((0, True), (n - 1, False)): f = [i * sides + j for j in range(sides)]; f = f[::-1] if back else f; F.append(tuple(f)); T.append(tuple(((V[v] - P[i]).x, (V[v] - P[i]).y + (V[v] - P[i]).z) for v in f))
    return mesh_from(name, V, F, mat, T, role=role, angle=angle)


def spline(points, steps=6, closed=False):
    P = [Vector(p) for p in points]; n = len(P); out = []; m = n if closed else n - 1; g = (lambda i: P[i % n]) if closed else (lambda i: P[max(0, min(n - 1, i))])
    for k in range(m):
        a, b, c, d = g(k - 1), g(k), g(k + 1), g(k + 2)
        for i in range(steps): t = i / steps; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out if closed else out + [P[-1]]


def round_corners(points, radius, steps=4, closed=False):
    P = [Vector(p) for p in points]; n = len(P); out = [] if closed else [P[0]]
    for i in range(n) if closed else range(1, n - 1):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]; u, v = a - b, c - b; r = min(radius, u.length * 0.49, v.length * 0.49); s, e = b + u.normalized() * r, b + v.normalized() * r
        for k in range(steps + 1): t = k / steps; out.append(s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t)
    return out if closed else out + [P[-1]]


def link(a, b, width, wire, side, turns=8, sides=5):
    """One chain link from a to b as points and faces."""
    a, b = Vector(a), Vector(b); d = (b - a).normalized(); h = width / 2 - wire; L = (b - a).length / 2 + wire * 0.9 - h; m = (a + b) / 2; line = []
    for k in range(turns): t = 2 * math.pi * (k + 0.5) / turns; line.append((math.cos(t) * h, math.sin(t) * h + (L if math.sin(t) > 0 else -L)))
    n = d.cross(side).normalized(); V = []
    for i in range(turns):
        p, q, s = Vector(line[i]), Vector(line[i - 1]), Vector(line[(i + 1) % turns]); tan = (s - q).normalized(); out = Vector((tan.y, -tan.x)); c = m + side * p.x + d * p.y; o3 = side * out.x + d * out.y
        V += [c + (o3 * math.cos(w) + n * math.sin(w)) * wire for w in (2 * math.pi * j / sides for j in range(sides))]
    F = [(i * sides + j, i * sides + (j + 1) % sides, ((i + 1) % turns) * sides + (j + 1) % sides, ((i + 1) % turns) * sides + j) for i in range(turns) for j in range(sides)]
    return V, F


def chain(name, top, bottom, mat, pitch=0.030, width=0.017, wire=0.0024, role="dynamic", first=X, turns=8, sides=5, sag=None):
    """A straight steel chain. Each link is turned a quarter against the one before."""
    top, bottom = Vector(top), Vector(bottom); d = bottom - top; n = max(1, round(d.length / pitch)); s = (Vector(first) - d.normalized() * Vector(first).dot(d.normalized())).normalized(); t = d.normalized().cross(s); V, F = [], []
    for i in range(n): v, f = link(top + d * i / n, top + d * (i + 1) / n, width, wire, s if i % 2 else t, turns, sides); b = len(V); V += v; F += [tuple(b + k for k in q) for q in f]
    o = mesh_from(name, V, F, mat, role=role, angle=80, fix=True); return o


def bolt(at, way, r=0.011, mat="steel-galvanized", washer=True, hexagon=True, role="shell"):
    """The head of a lag bolt with its washer. way: out of the wood."""
    M = Vector(way).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4(); parts = []; z = 0.0
    if washer: parts.append(lathe("washer", [(0, 0.0018), (r * 1.5, 0.0018), (r * 1.62, 0.0012), (r * 1.62, 0)], mat, segments=18, role=role)); z = 0.0016
    if hexagon: h = lathe("head", [(0, z + r * 0.74), (r * 0.80, z + r * 0.74), (r, z + r * 0.62), (r, z)], mat, segments=6, role=role); smooth(h, 25)
    else: h = lathe("head", [(0, z + r * 0.45), (r * 0.5, z + r * 0.40), (r * 0.86, z + r * 0.2), (r, z)], mat, segments=14, role=role)
    parts.append(h); return shift(fuse("bolt", parts), at, M)


def plate(name, outline, thick, mat, bevel=0.0008, role="shell"):
    """A flat sheet with any outline (x, y), front face at z = thick."""
    return prism(name, [tuple(p) for p in outline], 0, thick, "z", mat, bevel, 1, role)


# ---------------------------------------------------------------- soft molded shapes

def melt(name, objs, voxel, mat, triangles, smoothing=6, role="dynamic", angle=60):
    """Grows separate closed parts into one seamless molded body."""
    o = join(name, objs); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = voxel; apply(o)
    if smoothing: s = o.modifiers.new("s", "SMOOTH"); s.factor = 0.5; s.iterations = smoothing; apply(o)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if n > triangles: d = o.modifiers.new("d", "DECIMATE"); d.ratio = triangles / n; apply(o)
    o.data.materials.clear(); o.data.materials.append(material(mat)); o["role"] = role; smooth(o, angle)
    for u in list(o.data.uv_layers): o.data.uv_layers.remove(u)
    world_uv(o); return o


def oval(name, points, sizes, across=X, sides=16, power=2.0, mat=None):
    """A closed body with oval sections along a line. sizes: (across, thick) in full widths at each point. power 2 is an ellipse, more is boxier."""
    P = [Vector(p) for p in points]; n = len(P); V = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, n - 1)] - P[max(i - 1, 0)]).normalized(); a = (Vector(across) - d * Vector(across).dot(d)).normalized(); b = d.cross(a); w, t = sizes[i]
        for k in range(sides): c, s = math.cos(2 * math.pi * k / sides), math.sin(2 * math.pi * k / sides); V.append(p + a * math.copysign(abs(c) ** (2 / power), c) * w / 2 + b * math.copysign(abs(s) ** (2 / power), s) * t / 2)
    F = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)] + [tuple(range(sides))[::-1], tuple((n - 1) * sides + j for j in range(sides))]
    return mesh_from(name, V, F, mat or "plastic-black-matte", role="dynamic", fix=True)
