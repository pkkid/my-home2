"""Saddle stool: a thick slab dished along its length with high ends, golden sides, a darker rubbed top; four square legs that lean outward both ways, and
rungs at two heights."""
from bl.common import *
from tablekit import *

W, D, H, T, BLACK = 0.50, 0.38, 0.72, 0.062, "paint-black-wood"


def build():
    w, d = W / 2, D / 2; dish = 0.032; n, m = 28, 10
    top = lambda x, y: H - dish * (1 - min(1, abs(x) / (w - 0.018)) ** 2.0) * (1 - 0.10 * (y / d) ** 2) - 0.004 * max(0, (abs(x) - (w - 0.018)) / 0.018) ** 2
    low = lambda x: H - T - dish * 0.55 * (1 - (x / w) ** 2)
    e = 0.006; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); xs = [-w + e * k for k in (0, 0.3, 1)] + [(-w + e) + (2 * w - 2 * e) * i / n for i in range(1, n)] + [w - e * k for k in (1, 0.3, 0)]; rings = []
    for x in xs:
        end = min(w - abs(x), e); lift = e * (1 - math.sqrt(max(0, 1 - (1 - end / e) ** 2))); y1 = d - lift * 1.0; r = 0.0075; zt = lambda y: top(x, y) - lift; zl = low(x) + lift * 0.6; q = []
        for a in (0, 30, 60, 90): a = math.radians(a); q.append((y1 - r + r * math.cos(a), zt(y1) - r + r * math.sin(a)))
        for k in range(1, m): y = (y1 - r) * (1 - 2 * k / m); q.append((y, zt(y)))
        for a in (90, 120, 150, 180): a = math.radians(a); q.append((-y1 + r + r * math.cos(a), zt(y1) - r + r * math.sin(a)))
        q += [(-y1, zl + 0.004), (-y1 + 0.004, zl), (y1 - 0.004, zl), (y1, zl + 0.004)]; rings.append([bm.verts.new((x, y, z)) for y, z in q])
    k = len(rings[0]); tops = set(range(1, 6 + m))
    def paint(f, is_top):
        f.material_index = 0 if is_top else 1
        for l in f.loops: p = l.vert.co; l[uv].uv = (p.x + 0.37, p.y + 0.41) if is_top or f.normal.z < -0.7 else ((p.x + 0.1, p.z + 0.23) if abs(f.normal.y) > 0.5 else (p.z * 0.4 + 0.62, p.y + 0.3))
    for a, b in zip(rings, rings[1:]):
        for i in range(k): f = bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i])); f.normal_update(); paint(f, i in tops)
    for r_ in (rings[0], rings[-1]): f = bm.faces.new(r_); f.normal_update(); paint(f, False)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); me = bpy.data.meshes.new("seat"); bm.to_mesh(me); bm.free(); add("seat", me, ["wood-antique-dark", "wood-antique-gold"]); harden(bpy.data.objects["seat"], 40)
    # legs: 36 mm square, leaning outward so that the feet stand under the corners of the seat
    ax, ay, fx, fy = 0.172, 0.118, 0.228, 0.166; zt = H - T + 0.008; at = lambda sx, sy, z: Vector((sx * (fx + (ax - fx) * z / zt), sy * (fy + (ay - fy) * z / zt), z)); parts = []
    for sx in (-1, 1):
        for sy in (-1, 1): parts.append(bar("leg", [at(sx, sy, zt * t) for t in (0, 0.5, 1)], 0.037, 0.037, BLACK, across=(1, 0, 0), r=0.003, ease=0.0016, seed=sx + 2 * sy + 5))
    for s in (-1, 1):
        z = 0.205; a, b = at(-1, s, z), at(1, s, z); parts.append(bar("rung", [a, a.lerp(b, 0.5), b], 0.034, 0.018, BLACK, across=(0, 0, 1), r=0.0025, ease=0, seed=9 + s))
        z = 0.300; a, b = at(s, -1, z), at(s, 1, z); parts.append(bar("rung", [a, a.lerp(b, 0.5), b], 0.034, 0.018, BLACK, across=(0, 0, 1), r=0.0025, ease=0, seed=19 + s))
        z = zt - 0.028; a, b = at(-1, s, z), at(1, s, z); parts.append(bar("apron", [a, a.lerp(b, 0.5), b], 0.048, 0.018, BLACK, across=(0, 0, 1), r=0.0025, ease=0, seed=29 + s)); a, b = at(s, -1, z), at(s, 1, z); parts.append(bar("apron", [a, a.lerp(b, 0.5), b], 0.048, 0.018, BLACK, across=(0, 0, 1), r=0.0025, ease=0, seed=39 + s))
    ground(fuse("legs", parts))
