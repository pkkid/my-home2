"""Modeling helpers shared by the dining room and nook furniture: lofted wooden parts with the grain along them, rounded bars, thin sheets, turned parts,
and glued-up boards. Everything keeps its texture coordinates in real meters."""
import math, random
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import add, apply_transform, box, harden, join, lathe, material, material_spec, smooth, world_uv
from shapes import (bar, copy, ground, loft, rect, round_corners, rounded, slab, smooth_line, turned)


def rod(name, points, radii, mat, segments=10, role="shell", caps=True, closed=False, angle=50, seed=1):
    """A round bar through points, without extra steps between them. closed: a ring."""
    P = [Vector(p) for p in points]; n = len(P); rings = []; x = None
    for i, p in enumerate(P):
        d = (P[(i + 1) % n if closed else min(i + 1, n - 1)] - P[i - 1 if closed or i else 0]).normalized(); x = (d.orthogonal() if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x); r = radii[i] if isinstance(radii, (list, tuple)) else radii
        rings.append([p + (x * math.cos(a) + y * math.sin(a)) * r for a in (2 * math.pi * k / segments for k in range(segments))])
    return loft(name, rings, mat, caps=caps, role=role, hard=False, angle=angle, closed=closed, seed=seed)


def shell(name, P, mat, thick=0.0012, uv=None, wrap=False, role="shell", angle=50, edges=True):
    """A thin sheet with two sides and closed edges. P[row][column]; thick goes against the normal. uv in meters, or distances along the sheet."""
    P = np.array([[tuple(p) for p in r] for r in P], float); m, n = P.shape[:2]; su, sv = material_spec(mat).get("size_m", [1, 1])
    nxt = np.roll(P, -1, 1) if wrap else np.concatenate([P[:, 1:], P[:, -1:]], 1); prv = np.roll(P, 1, 1) if wrap else np.concatenate([P[:, :1], P[:, :-1]], 1)
    N = np.cross(nxt - prv, np.gradient(P, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9); Q = P - N * thick
    if uv is None:
        ring = np.concatenate([P, P[:, :1]], 1) if wrap else P; c = ring.shape[1]
        U = np.concatenate([np.zeros((m, 1)), np.cumsum(np.linalg.norm(np.diff(ring, axis=1), axis=2), 1)], 1); V = np.concatenate([np.zeros((1, c)), np.cumsum(np.linalg.norm(np.diff(ring, axis=0), axis=2), 0)], 0); uv = np.dstack([U, V])
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); a = [[bm.verts.new(p) for p in r] for r in P]; b = [[bm.verts.new(p) for p in r] for r in Q]
    def face(vs, uvs):
        f = bm.faces.new(vs)
        for l, t in zip(f.loops, uvs): l[lay].uv = (t[0] / su, t[1] / sv)
    cols = n if wrap else n - 1
    for i in range(m - 1):
        for j in range(cols): k = (j + 1) % n; t = [uv[i][j], uv[i][j + 1], uv[i + 1][j + 1], uv[i + 1][j]]; face([a[i][j], a[i][k], a[i + 1][k], a[i + 1][j]], t); face([b[i][j], b[i + 1][j], b[i + 1][k], b[i][k]], [t[0], t[3], t[2], t[1]])
    if edges:
        for i, flip in ((0, True), (m - 1, False)):
            for j in range(cols): k = (j + 1) % n; e = [a[i][j], a[i][k], b[i][k], b[i][j]]; o = np.array([0, thick]); t = [uv[i][j], uv[i][j + 1], uv[i][j + 1] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
        if not wrap:
            for j, flip in ((0, False), (n - 1, True)):
                for i in range(m - 1): e = [a[i][j], a[i + 1][j], b[i + 1][j], b[i][j]]; o = np.array([thick, 0]); t = [uv[i][j], uv[i + 1][j], uv[i + 1][j] + o, uv[i][j] + o]; face(e[::-1] if flip else e, t[::-1] if flip else t)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); smooth(o, angle); return o


def place(o, at=(0, 0, 0), toward=None, turn=0.0):
    """Turns a part whose axis is +Z toward a direction and moves it. turn: degrees around its own axis first."""
    M = Matrix.Rotation(math.radians(turn), 4, "Z")
    if toward is not None: M = Vector(toward).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ M
    o.data.transform(Matrix.Translation(at) @ M); o.data.update(); return o


def fuse(name, objs):
    """join(), after giving every part texture coordinates. Parts without any would lose them in the join."""
    objs = [o for o in objs if o]
    for o in objs:
        if not o.data.uv_layers: world_uv(o)
        o.data.uv_layers[0].name = "UVMap"
    return join(name, objs)


def grain(o, along, seed=1):
    """Runs an even veneer along one axis of a box-like part, from a different place in the texture for each seed."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = material_spec(me.materials[0].name).get("size_m", [1, 1]); a = "xyz".index(along); r = random.Random(seed); du, dv = r.random(), r.random()
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); others = [i for i in range(3) if i != n]; i, j = (a, [k for k in others if k != a][0]) if n != a else others
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[i] / S[0] + du, c[j] / S[1] * (1 if p.normal[n] > 0 else -1) + dv + 0.13 * n)
    return o


def board(name, lo, hi, mat, along="x", seed=1, bevel=0.002, **kw): return grain(box(name, lo, hi, mat, bevel=bevel, **kw), along, seed)


def screw(at, toward, r=0.004, mat="metal-black-powder"):
    return place(lathe("screw", [(0, 0.0018), (r * 0.6, 0.0016), (r * 0.95, 0.0006), (r, 0)], mat, segments=12, role="dynamic"), at, toward)


def cushion(name, outline, z0, z1, mat, edge=0.02, crown=0.012, bulge=0.003, rings=7, seed=1, wrinkle=0.0012):
    """Upholstery over a frame with any outline (counterclockwise x, y): rounded sides, a soft crown, cloth laid flat on top and pulled down at the sides."""
    P = np.array(outline, float); n = len(P); c = P.mean(0); T = np.roll(P, -1, 0) - np.roll(P, 1, 0); N = np.stack([T[:, 1], -T[:, 0]], 1); N /= np.linalg.norm(N, axis=1, keepdims=True); off = Vector((seed * 1.7, seed * 2.3, 0)); wob = lambda x, y: wrinkle * noise.noise(Vector((x * 7, y * 7, 0)) + off)
    size = np.linalg.norm(P - c, axis=1); rows = [(P - N * 0.004, np.full(n, z0)), (P, np.full(n, z0 + 0.004))]; top = z1 - crown
    for k in range(1, 4): t = k / 4; rows.append((P + N * bulge * math.sin(math.pi * t), np.full(n, z0 + 0.004 + (top - edge - z0 - 0.004) * t)))
    for k in range(5): a = math.radians(90 * k / 4); rows.append((P - N * edge * (1 - math.cos(a)), np.full(n, top - edge * (1 - math.sin(a)))))
    inner = P - N * edge
    for k in range(1, rings): t = k / rings; Q = c + (inner - c) * (1 - t); q = 1 - (1 - t) ** 2.2; rows.append((Q, top + crown * q + np.array([wob(x, y) for x, y in Q]) * q))
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); su, sv = material_spec(mat).get("size_m", [1, 1]); V = []; U = []
    drop = 0.0; uvs = []
    for i in range(len(rows) - 1, -1, -1):
        Q, z = rows[i]
        if i < len(rows) - 1: Qi, zi = rows[i + 1]; drop = drop + np.maximum(0, np.hypot(np.linalg.norm(Q - Qi, axis=1), z - zi) - np.linalg.norm(Q - Qi, axis=1)) if i < 10 else 0.0
        uvs.insert(0, Q + N * np.reshape(drop, (-1, 1)) if np.ndim(drop) else Q)
    for Q, z in rows: V.append([bm.verts.new((x, y, h)) for (x, y), h in zip(Q, z)])
    m = bm.verts.new((c[0], c[1], z1))
    def face(vs, t):
        f = bm.faces.new(vs)
        for l, q in zip(f.loops, t): l[lay].uv = (q[0] / su, q[1] / sv)
    for a, b, ua, ub in zip(V, V[1:], uvs, uvs[1:]):
        for i in range(n): j = (i + 1) % n; face((a[i], a[j], b[j], b[i]), (ua[i], ua[j], ub[j], ub[i]))
    for i in range(n): j = (i + 1) % n; face((V[-1][i], V[-1][j], m), (uvs[-1][i], uvs[-1][j], c))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); smooth(o, 80); return o
