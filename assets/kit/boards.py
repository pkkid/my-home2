"""Wooden boards for the plank textures (materials/wood-plank-rustic/make.py): each board takes one row of the texture, grain along its
length, end grain on its ends, and softly worn edges. Used by the coffee table, the TV console, and the side table."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import add, harden, material_spec

ROWS = {"wood-plank-rustic": 12, "wood-plank-light": 6, "wood-pine-walnut": 10}        # the last row is end grain


def board(name, size, at, mat, row=0, axis="x", face="z", u=0.0, wear=1.0, edge=0.0022, every=0.055, seed=1, flip=False, ends=(0, 0), flat_bottom=False):
    """A board of size (length, width, thickness) centered at `at`. `axis`: where its length points, `face`: where its good face points ("-y" for a front).
    `u` slides along the grain, `ends` cuts the two ends at an angle: how far they lean over the width, in meters."""
    L, W, T = size; rnd = random.Random(seed); bm = bmesh.new(); edge = min(edge, T * 0.3); off = Vector((seed * 3.7, seed * 1.3, 0))
    n = max(2, round(L / every)); xs = [0, edge * 0.35, edge * 1.2] + [edge * 1.2 + (L - 2.4 * edge) * (i + (0.3 * (rnd.random() - 0.5) if 0 < i < n else 0)) / n for i in range(1, n)] + [L - edge * 1.2, L - edge * 0.35, L]
    corners = [(1, 1), (-1, 1), (-1, -1), (1, -1)]; rings = []
    for k, x in enumerate(xs):
        end = min(x, L - x); lift = 0 if end >= edge * 1.19 else edge * (0.75 if end == 0 else 0.22); ring = []
        for c, (sy, sz) in enumerate(corners):
            q = noise.noise(Vector((x * 9, c * 5.1, 0)) + off); chip = max(0, noise.noise(Vector((x * 23, c * 7.7, 9)) + off) - 0.42) * 3.2
            r = edge * (1 + wear * (0.55 * q + 1.5 * chip)); r = max(edge * 0.45, min(r, T * 0.42)); r2 = r * 0.8
            hw, ht = W / 2 - lift, T / 2 - lift
            pts = [(hw, ht - r2), (hw - r * 0.29, ht - r2 * 0.29), (hw - r, ht)]
            if sy * sz < 0: pts.reverse()
            ring += [(sy * y, sz * z) for y, z in pts]
        lean = lambda y: (ends[0] * (1 - x / L) + ends[1] * x / L) * y / W
        rings.append([bm.verts.new((x - L / 2 + lean(y), y, z)) for y, z in ring])
    m = len(rings[0]); uv = bm.loops.layers.uv.new("UVMap"); rows = ROWS[mat]; S = material_spec(mat)["size_m"][0]; h = S / rows; pad = 0.003; low = S - (row + 1) * h + pad; room = h - 2 * pad; squeeze = min(1, room / W)
    slide, side = rnd.uniform(0, 0.4), rnd.uniform(0, max(0.0, room - T)); endu, endv = rnd.uniform(0, S), rnd.uniform(0, max(0, room - T))
    sg = -1 if flip else 1
    def coords(co, kind):
        x, y, z = co
        if kind == "end": return ((endu + y) / S, (pad + endv + z + T / 2) / S)
        if kind == "side": return ((u + x + 0.31) / S, (low + side + z + T / 2) / S)
        return ((u + x + (0.77 if kind == "under" else 0)) / S, (low + room / 2 + sg * y * squeeze) / S)
    def face_uv(f, kind):
        for l in f.loops: l[uv].uv = coords(l.vert.co, kind)
    for a, b in zip(rings, rings[1:]):
        for i in range(m):
            j = (i + 1) % m; f = bm.faces.new((a[i], a[j], b[j], b[i])); v = f.calc_center_median()
            kind = "side" if abs(abs(v.y) - W / 2) < abs(abs(v.z) - T / 2) else ("top" if v.z > 0 else "under"); face_uv(f, kind)
    for r in (rings[0], rings[-1]): face_uv(bm.faces.new(r), "end")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    X = {"x": Vector((1, 0, 0)), "y": Vector((0, 1, 0)), "z": Vector((0, 0, 1))}[axis] if isinstance(axis, str) else Vector(axis).normalized()
    Z = {"z": Vector((0, 0, 1)), "-y": Vector((0, -1, 0)), "x": Vector((1, 0, 0)), "-x": Vector((-1, 0, 0)), "y": Vector((0, 1, 0)), "-z": Vector((0, 0, -1))}[face]; Y = Z.cross(X)
    M = Matrix((X, Y, Z)).transposed().to_4x4(); M.translation = Vector(at); bm.transform(M)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat); harden(o, 40); return o


def planks(name, lo, hi, mat, rows, along="x", face="z", gap=0.0012, uneven=0.0008, seed=1, widths=None, **kw):
    """Boards side by side filling the box from lo to hi, with tiny gaps. rows: which texture row each board takes."""
    lo, hi = Vector(lo), Vector(hi); ax = "xyz"; a = ax.index(along); t = ax.index(face[-1]); w = 3 - a - t; n = len(rows); widths = widths or [1] * n; total = sum(widths); pos = lo[w]; out = []; rnd = random.Random(seed)
    for i, r in enumerate(rows):
        width = (hi[w] - lo[w] - gap * (n - 1)) * widths[i] / total; mid = (lo + hi) / 2; mid[w] = pos + width / 2; mid[a] += rnd.uniform(-uneven, uneven); mid[t] += rnd.uniform(-uneven, 0) * 0.5 * (1 if not face.startswith("-") else -1)
        out.append(board(f"{name}-{i}", (hi[a] - lo[a] - 2 * uneven, width, hi[t] - lo[t]), mid, mat, row=r, axis=along, face=face, u=rnd.uniform(0, 1.2), seed=seed * 31 + i, flip=rnd.random() < 0.5, **kw)); pos += width + gap
    return out


def grain(o, along, seed=1, end_scale=1.0):
    """Runs an even veneer along one axis of a part, from a different place in the texture for each seed."""
    me = o.data; uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap"); S = material_spec(me.materials[0].name)["size_m"]; a = "xyz".index(along); r = random.Random(seed); du, dv = r.random(), r.random()
    for p in me.polygons:
        n = max(range(3), key=lambda i: abs(p.normal[i])); others = [i for i in range(3) if i != n]
        i, j = (a, [k for k in others if k != a][0]) if n != a else others
        for l in p.loop_indices:
            c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = (c[i] / S[0] + du, c[j] / S[1] * (1 if p.normal[n] > 0 else -1) + dv + 0.13 * n)
    return o
