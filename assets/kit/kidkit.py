"""Parts shared by the furniture of the two kids' rooms. The general helpers follow those of the entry rooms (assets/kit/hallkit.py)
and the dining room; plank() cuts boards from the acacia textures (materials/wood-acacia-weathered/make.py)."""
import math, random
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import *
from shapes import (Leaves, bar, bend, board, copy, corner_path, cushion_box, extrude, finish, fuse, grain, hoop, loft, mitred, outline, pane, place,
    prism, rect, ribbon, rod, round_corners, rounded, screw, sheet, shift_uv, slab, smooth_line, stone)


def turned(name, profile, mat, segments=48, around=False, angle=35, **kw):
    """lathe() with texture coordinates in meters that run around the piece."""
    o = lathe(name, profile, mat, segments=segments, **kw); me = o.data; su, sv = material_spec(mat).get("size_m", [1, 1]); uv = me.uv_layers.new(name="UVMap"); R = max(r for r, _ in profile); s = 0; d = []
    for i, (r, z) in enumerate(profile): s += math.dist(profile[i - 1], (r, z)) if i else 0; d.append((r, z, s))
    for p in me.polygons:
        a0 = math.atan2(p.center.y, p.center.x)
        for l in p.loop_indices:
            v = me.vertices[me.loops[l].vertex_index].co; r = math.hypot(v.x, v.y); a = math.atan2(v.y, v.x) if r > 1e-6 else a0; a = a0 + (a - a0 + math.pi) % (2 * math.pi) - math.pi; t = min(d, key=lambda q: abs(q[0] - r) + abs(q[1] - v.z))[2]
            a, b = a * R * 0.85, t; uv.data[l].uv = (b / su, a / sv) if around else (a / su, b / sv)
    smooth(o, angle); return o


def bulb(name, at, toward=(0, 0, 1), size=1.0, segments=20, shape="round"):
    """A lit bulb and its metal cap. `at` is where the glass meets the metal."""
    p = {"round": [(12.6, -2), (13.0, 2), (15.4, 11), (20.0, 23), (25.6, 36), (29.0, 47), (30.0, 56), (28.8, 65), (24.6, 74), (17.0, 81.5), (8.4, 85.6), (0, 86.6)],
         "candle": [(11.0, -2), (12.0, 3), (14.5, 12), (17.0, 22), (17.8, 32), (16.8, 44), (13.6, 57), (9.0, 69), (4.6, 78), (1.6, 83), (0, 84)]}[shape]
    g = lathe(name, [(r * size / 1000, z * size / 1000) for r, z in p], "bulb-warm", segments=segments, role="light"); place(g, at, toward)
    s = turned(name + "-cap", [(0.0110 * size, -0.014 * size), (0.0132 * size, -0.011 * size), (0.0132 * size, 0.0004), (0.0126 * size, 0.0012)], "metal-aluminum-satin", segments=segments, role="dynamic"); return g, place(s, at, toward)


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


def plank(name, lo, hi, mat, along="x", face="z", row=0, u=None, wear=1.0, edge=0.0022, every=0.07, seed=1, flip=False, role="shell", ends=(0, 0)):
    """An acacia board filling the box from lo to hi, grain along its length, end grain on its ends, edges softly worn. face: where its good side points.
    row: which of the fourteen rows of the texture it starts in; boards wider than 125 mm run on into the next rows, like glued-up staves.
    ends: how far each end leans over the width of the board."""
    lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); ax = "xyz"; a = ax.index(along); t = ax.index(face[-1]); w = 3 - a - t; d = hi - lo; L, W, T = d[a], d[w], d[t]
    rnd = random.Random(seed * 97 + row); bm = bmesh.new(); edge = min(edge, T * 0.3, W * 0.3); off = Vector((seed * 3.7, seed * 1.3, 0)); n = max(1, round(L / every))
    xs = [0, edge * 0.35, edge * 1.2] + [edge * 1.2 + (L - 2.4 * edge) * (i + 0.3 * (rnd.random() - 0.5)) / n for i in range(1, n)] + [L - edge * 1.2, L - edge * 0.35, L]; rings = []
    for x in xs:
        end = min(x, L - x); lift = 0 if end >= edge * 1.19 else edge * (0.75 if end == 0 else 0.22); ring = []
        for c, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            q = noise.noise(Vector((x * 9, c * 5.1, 0)) + off); chip = max(0, noise.noise(Vector((x * 23, c * 7.7, 9)) + off) - 0.42) * 3.2; r = edge * (1 + wear * (0.55 * q + 1.5 * chip)); r = max(edge * 0.45, min(r, T * 0.42, W * 0.42)); r2 = r * 0.8; hw, ht = W / 2 - lift, T / 2 - lift
            pts = [(hw, ht - r2), (hw - r * 0.29, ht - r2 * 0.29), (hw - r, ht)]
            ring += [(sy * y, sz * z) for y, z in (pts[::-1] if sy * sz < 0 else pts)]
        rings.append([bm.verts.new((x - L / 2 + (ends[0] * (1 - x / L) + ends[1] * x / L) * y / W, y, z)) for y, z in ring])
    m = len(rings[0]); uv = bm.loops.layers.uv.new("UVMap"); S, h = 2.0, 0.125; rows = math.ceil(W / h - 1e-6); row = min(row % 14, 14 - rows); room = max(0.0, rows * h - W - 0.006); v0 = S - (row + rows) * h + 0.003 + rnd.uniform(0, room) + W / 2; u0 = rnd.uniform(0, 2) if u is None else u; sg = -1 if flip else 1; side = S - (rnd.randrange(14) + 1) * h + 0.004 + rnd.uniform(0, max(0, h - T - 0.008)); eu, ev = rnd.uniform(0, 1.6), rnd.uniform(0.004, max(0.005, 0.245 - T))
    def paint(f, kind):
        for l in f.loops:
            x, y, z = l.vert.co; l[uv].uv = [q / S for q in {"end": (eu + y, ev + z + T / 2), "side": (u0 + x + 0.31, side + z + T / 2), "top": (u0 + x, v0 + sg * y), "under": (u0 + x + 0.77, v0 - sg * y)}[kind]]
    for a1, b1 in zip(rings, rings[1:]):
        for i in range(m): j = (i + 1) % m; f = bm.faces.new((a1[i], a1[j], b1[j], b1[i])); v = f.calc_center_median(); paint(f, "side" if abs(abs(v.y) - W / 2) < abs(abs(v.z) - T / 2) else ("top" if v.z > 0 else "under"))
    for q in (rings[0], rings[-1]): paint(bm.faces.new(q), "end")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); X = Vector([1.0 if i == a else 0.0 for i in range(3)]); Z = Vector([(-1.0 if face[0] == "-" else 1.0) if i == t else 0.0 for i in range(3)]); Y = Z.cross(X); M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = (lo + hi) / 2; bm.transform(M)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role=role); harden(o, 40); return o


def pivot(o, at):
    """Moves an object's origin without moving the object."""
    o.data.transform(Matrix.Translation(-Vector(at))); o.location = at; return o
