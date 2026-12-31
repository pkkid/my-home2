"""Spring flowers for pots: pansies, geraniums, and daisies. Every plant comes as two objects, `leaves` and `flowers`, apart from the pot, so that they can move in the breeze. All in meters, z=0 at the soil."""
import sys
from bl.common import *
from porchkit import *


def frame(at, look, spin=0.0):
    """Matrix that puts a flower drawn flat, face up and top toward +Y, at a point looking in a direction with its top up."""
    z = Vector(look).normalized(); y = Vector((0, 0, 1)) - z * z.z; y = (y if y.length > 0.05 else Vector((0, 1, 0)) - z * z.y).normalized(); x = y.cross(z); M = Matrix((x, y, z)).transposed().to_4x4(); return Matrix.Translation(at) @ M @ Matrix.Rotation(spin, 4, "Z")


def petal(L, M, ang, r0, length, width, cell, lift=0.0, curl=0.25, cup=0.0, peak=1.45, rows=5, nx=2, wave=0.0, seed=0, fold=0.12):
    """One petal of a flower, from r0 outward. lift: height over the middle, curl: how far its tip bends back, cup: how far it rises."""
    d = Vector((math.cos(ang), math.sin(ang), 0)); ts = [0, 0.25, 0.52, 0.76, 0.92, 1.0] if rows == 5 else ([0, 0.38, 0.78, 1.0] if rows == 3 else [0, 0.55, 1.0])
    path = [M @ (d * (r0 + length * t * (1 - 0.06 * t)) + Vector((0, 0, lift + length * (cup * t - curl * t ** 2.4)))) for t in ts]
    up = (M.to_3x3() @ Vector((0, 0, 1))); L.leaf(path, width, lambda t: max(0.16 * (1 - t), math.sqrt(max(0.0, 1 - (2 * min(1, t) ** peak - 1) ** 2))), cell=cell, up=up, nx=nx, fold=fold, wave=wave, waves=2.2, thick=0.0003, seed=seed, whole=True)


def spots(r, n, R, gap, square=False, tries=4000):
    out = []
    for _ in range(tries):
        x, y = r.uniform(-R, R), r.uniform(-R, R)
        if not square and x * x + y * y > R * R: continue
        if all((x - a) ** 2 + (y - b) ** 2 > gap * gap for a, b in out): out.append((x, y))
        if len(out) >= n: break
    return out


def stems(paths, r0, r1, sides=5, mat="stem-green"): return [rod("stem", bend(p, 3), [r0 + (r1 - r0) * i / (3 * (len(p) - 1)) for i in range(3 * (len(p) - 1) + 1)], mat, sides, caps=False) for p in paths]


def pansies(R, square, n, seed, z=0.0):
    """A low mound of pansies, violet and yellow."""
    r = random.Random(seed); L, F, S = Leaves(4), Leaves(6), []; dome = lambda x, y: 0.085 * (1 - 0.35 * (x * x + y * y) / (R * R))
    for k in range(int(n * 7.0)):
        x, y = spots(r, 1, R * 1.04, 0, square)[0]; q = math.hypot(x, y); d = Vector((x + r.gauss(0, 0.05), y + r.gauss(0, 0.05), 0)).normalized(); h = dome(x, y) * r.uniform(0.35, 0.92); base = Vector((x * 0.80, y * 0.80, z)); a = Vector((x, y, z + h)); ln = r.uniform(0.028, 0.042); w = ln * r.uniform(0.62, 0.74); e = r.uniform(-0.25, 0.55)
        path = [a, a + d * ln * 0.30 + Vector((0, 0, ln * e * 0.34)), a + d * ln * 0.66 + Vector((0, 0, ln * e * 0.55)), a + d * ln + Vector((0, 0, ln * (e * 0.6 - 0.22)))]; L.leaf(path, w, lambda t: max(0.10, math.sin(math.pi * min(1, t * 0.93 + 0.05) ** 0.80)) if t < 0.99 else 0, cell=r.randrange(4), nx=2, fold=0.24, wave=0.03, seed=k); L.stalk([base, base.lerp(a, 0.55) + Vector((0, 0, h * 0.12)), a], 0.0011, 0.0008, 4, r.randrange(4))
    for k, (x, y) in enumerate(spots(r, n, R * 1.0, R * (0.335 if square else 0.36), square)):
        q = Vector((x, y, 0)); h = dome(x, y) + r.uniform(0.020, 0.042); at = Vector((x * 1.10, y * 1.10, z + h)); look = q / R * 0.95 + Vector((r.gauss(0, 0.16), r.gauss(0, 0.16) - 0.10, 0.62)); M = frame(at, look, r.gauss(0, 0.16)); c = 0 if (k * 7 + seed) % 5 < 3 else 3; g = r.uniform(0.92, 1.12)
        for sgn in (-1, 1): petal(F, M, math.radians(90 + sgn * 29), 0.001, 0.0245 * g, 0.0270 * g, c, lift=-0.0014 + 0.0006 * sgn, curl=0.26, seed=k + sgn, wave=0.045)
        for sgn in (-1, 1): petal(F, M, math.radians(90 + sgn * 98), 0.001, 0.0205 * g, 0.0225 * g, c + 1, lift=0.0004 + 0.0002 * sgn, curl=0.18, seed=k + 5 + sgn, wave=0.04)
        petal(F, M, math.radians(270), 0.001, 0.0215 * g, 0.0290 * g, c + 2, lift=0.0012, curl=0.22, seed=k + 9, wave=0.05)
        n_ = M.to_3x3() @ Vector((0, 0, 1)); t = M.to_3x3() @ Vector((0, 1, 0)); S.append([Vector((x * 0.7, y * 0.7, z)), Vector((x * 0.95, y * 0.95, z + h * 0.55)), at - n_ * 0.010 + t * 0.006, at - n_ * 0.0005])
    return L.done("leaves", "leaf-pansy"), fuse("flowers", [F.done("petals", "petal-pansy")] + stems(S, 0.0013, 0.0010))


def daisies(R, n, seed, z=0.0):
    """Upright bushy daisies with white petals and yellow hearts."""
    r = random.Random(seed); L, F, S, H = Leaves(2), Leaves(4), [], []; ends = spots(r, n, R * 1.30, R * 0.42)
    for k, (x, y) in enumerate(ends):
        q = math.hypot(x, y) / (R * 1.3); h = 0.205 - 0.085 * q * q + r.uniform(-0.014, 0.016); at = Vector((x, y, z + h)); look = Vector((x, y, 0)) / R * 0.42 + Vector((r.gauss(0, 0.13), r.gauss(0, 0.13), 1)); M = frame(at, look, r.uniform(0, 6)); g = r.uniform(0.86, 1.10); m = 19
        for j in range(m): petal(F, M, 2 * math.pi * (j + r.uniform(-0.18, 0.18)) / m, 0.0048 * g, 0.0195 * g, 0.0074 * g, r.randrange(4), lift=0.0005 * (j % 2) + 0.0006, curl=r.uniform(0.05, 0.24), cup=0.08, peak=1.30, rows=3, nx=1, seed=j, fold=0.10)
        o = turned("heart", [(0.0058, -0.0002), (0.0068, 0.0012), (0.0060, 0.0030), (0.0038, 0.0043), (0, 0.0048)], "daisy-heart-yellow", 14); o.data.transform(M @ Matrix.Scale(g, 4)); H.append(o); up = M.to_3x3() @ Vector((0, 0, 1)); o = turned("cup", [(0.0012, -0.0045), (0.0050, -0.0024), (0.0066, 0.0004)], "stem-green", 10); o.data.transform(M @ Matrix.Scale(g, 4)); H.append(o)
        base = Vector((x * 0.32, y * 0.32, z)); mid = Vector((x * 0.72, y * 0.72, z + h * 0.52)); P = [base, mid, at - up * 0.028, at - up * 0.003]; S.append(P); C = bend(P, 6)
        for j in range(15):
            f = (j + r.random()) / 15 * 0.84; c = C[min(int(f * len(C)), len(C) - 2)]; a = j * 2.4 + r.uniform(-0.4, 0.4); d = Vector((math.cos(a), math.sin(a), 0)) + Vector((x, y, 0)) / R * 0.35; d.normalize(); ln = r.uniform(0.036, 0.060) * (1 - 0.40 * f); e = r.uniform(0.25, 0.75)
            L.leaf([c, c + d * ln * 0.35 + Vector((0, 0, ln * 0.35 * e)), c + d * ln * 0.70 + Vector((0, 0, ln * 0.52 * e)), c + d * ln + Vector((0, 0, ln * (0.5 * e - 0.10)))], ln * 0.44, lambda t: (0.20 + 0.80 * math.sin(math.pi * min(1, t ** 1.25))) * (1 + 0.16 * math.sin(t * 22)) if t < 0.99 else 0, cell=r.randrange(2), nx=1, fold=0.22, seed=j)
    return L.done("leaves", "leaf-mum"), fuse("flowers", [F.done("petals", "petal-daisy-white")] + H + stems(S, 0.0018, 0.0012, 6))


def round_leaf(bm, lay_, M, R, cell, cells, seed, spokes=27, rings=(0.0, 0.55, 1.0)):
    """A geranium leaf: round, scalloped, a notch at the stalk, waved, with two faces."""
    r = random.Random(seed); ph = r.uniform(0, 6); top, low = [], []
    for g, t in enumerate(rings):
        A, B = [], []
        for k in range(spokes + 1 if g else 1):
            a = math.radians(-90 + 13) + math.radians(334) * k / spokes; edge = g == len(rings) - 1; q = R * t * ((1 + 0.05 * math.cos(a * 9 + ph)) if edge else 1) * (1 + 0.05 * math.sin(a * 2 + ph)); h = R * (0.17 * t * t + 0.075 * t * t * math.sin(a * 5 + ph)); p = Vector((q * math.cos(a), q * math.sin(a), h)); uv = ((cell + 0.5 + 0.48 * t * math.cos(a)) / cells, 0.5 + 0.48 * t * math.sin(a)); v = bm.verts.new(M @ p); A.append((v, uv)); B.append((v if edge else bm.verts.new(M @ (p - Vector((0, 0, 0.0005)))), uv))
        top.append(A); low.append(B)
    for rows, back in ((top, False), (low, True)):
        for a, b in zip(rows, rows[1:]):
            for k in range(len(b) - 1):
                q = [a[min(k, len(a) - 1)], b[k], b[k + 1], a[min(k + 1, len(a) - 1)]]; q = q[:3] if len(a) == 1 else q; q = q[::-1] if back else q; f = bm.faces.new([v[0] for v in q])
                for l, v in zip(f.loops, q): l[lay_].uv = v[1]


def geranium(R, heads, leaves, seed, z=0.0):
    r = random.Random(seed); bm = bmesh.new(); lay_ = bm.loops.layers.uv.new("UVMap"); S, F, G = [], Leaves(4), []
    for k in range(leaves):
        a = k * 2.39996 + r.uniform(-0.2, 0.2); t = math.sqrt((k + 0.5) / leaves); q = R * 1.30 * t; h = 0.135 - 0.070 * t * t + r.uniform(-0.028, 0.014); at = Vector((q * math.cos(a), q * math.sin(a), z + h)); out = Vector((math.cos(a), math.sin(a), 0)); look = out * (0.20 + 0.85 * t) + Vector((r.gauss(0, 0.14), r.gauss(0, 0.14), 1))
        zv = look.normalized(); y = (out - zv * out.dot(zv)).normalized(); M = Matrix.Translation(at) @ Matrix((y.cross(zv), y, zv)).transposed().to_4x4(); round_leaf(bm, lay_, M, r.uniform(0.028, 0.044), k % 2, 2, k); S.append([Vector((q * 0.25 * math.cos(a), q * 0.25 * math.sin(a), z)), Vector((q * 0.62 * math.cos(a), q * 0.62 * math.sin(a), z + h * 0.62)), at - zv * 0.0004])
    leaf = fuse("leaves", [finish("blades", bm, "leaf-geranium", "dynamic", 70, hard=False, fix=False)] + stems(S, 0.0018, 0.0013, 5)); T = []
    for k, (x, y) in enumerate(spots(r, heads, R * 0.98, R * 0.62)):
        h = 0.215 - 0.03 * (x * x + y * y) / (R * R) + r.uniform(-0.022, 0.022); c = Vector((x * 1.10, y * 1.10, z + h)); T.append([Vector((x * 0.3, y * 0.3, z)), Vector((x * 0.85, y * 0.85, z + h * 0.55)), c - Vector((0, 0, 0.026))]); g = r.uniform(0.86, 1.08); m = 34
        for j in range(m):
            u = 1 - 1.30 * (j + 0.5) / m; a = j * 2.39996 + r.uniform(-0.25, 0.25); n_ = Vector((math.sqrt(1 - u * u) * math.cos(a), math.sqrt(1 - u * u) * math.sin(a), u)); at = c + Vector((n_.x * 0.031, n_.y * 0.031, n_.z * 0.021)) * g * r.uniform(0.80, 1.08); M = frame(at, n_ + Vector((r.gauss(0, 0.26), r.gauss(0, 0.26), 0.25)), r.uniform(0, 6)); cell = r.randrange(4)
            for i in range(5): petal(F, M, 2 * math.pi * i / 5, 0.0006, 0.0112, 0.0106, cell, lift=0.0003 * (i % 2), curl=0.10, cup=0.22, peak=1.5, rows=3, nx=1, seed=j + i, fold=0.05)
            if u > -0.35: G.append(rod("pedicel", [c - Vector((0, 0, 0.026)), at - n_ * 0.0005], [0.0007, 0.0009], "stem-green", 3, caps=False))
    return leaf, fuse("flowers", [F.done("petals", "petal-geranium")] + G + stems(T, 0.0025, 0.0019, 6))


def soil(outline_pts, z, mat="soil-potting", seed=0, bump=0.006):
    """Earth in a pot: rings from the wall to the middle, uneven."""
    bm = bmesh.new(); n = len(outline_pts); L = []
    for t in (1.0, 0.80, 0.55, 0.28): L.append([bm.verts.new((x * t, y * t, z + 0.010 * (1 - t) + bump * noise.noise(Vector((x * t * 30, y * t * 30, seed))))) for x, y in outline_pts])
    c = bm.verts.new((0, 0, z + 0.010))
    for a, b in zip(L, L[1:]):
        for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    for k in range(n): bm.faces.new((L[-1][k], L[-1][(k + 1) % n], c))
    o = finish("soil", bm, mat, "shell", 70, hard=False, fix=False); world_uv(o); return o


def ring(r, n=36): return [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
