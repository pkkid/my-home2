"""A matte black skate-style helmet with small round vents, hanging by its chin straps over a bicycle grip. Dome toward -Y."""
from garagekit import *

MAT, FOAM, WEB, BLK = "plastic-black-matte", "backing-black", "fabric-speaker-black", "plastic-black-satin"
A, B, H = 0.139, 0.121, 0.150                              # half length, half width, depth
D = dict(role="dynamic")
TILT = math.radians(-9)


def point(u, v, off=0.0):
    """u: around, v: 0 at the crown, 1 at the rim. The rim is cut higher over the ears."""
    a, b, h = A + off, B + off, H + off; e = 0.86; c, s = math.cos(u), math.sin(u); lim = 1.60 + 0.10 * math.cos(2 * u) + 0.03 * math.cos(u); t = v * lim; r = math.sin(min(t, math.pi / 2)) ** e if t < math.pi / 2 else 1.0 - 0.10 * (t - math.pi / 2) ** 2
    egg = 1 - 0.04 * c                                     # wider at the back of the head
    return V((a * r * c, -h * math.cos(t) - 0.0, b * egg * r * s))


def dome():
    n, m = 88, 26; bm = bmesh.new(); top = bm.verts.new(point(0, 0)); G = [[bm.verts.new(point(2 * math.pi * i / n, (j + 1) / m)) for i in range(n)] for j in range(m)]
    for i in range(n): bm.faces.new((top, G[0][i], G[0][(i + 1) % n]))
    for j in range(m - 1):
        for i in range(n): k = (i + 1) % n; bm.faces.new((G[j][i], G[j + 1][i], G[j + 1][k], G[j][k]))
    # vents: take out a block of the net, move its edge onto a circle, and pull it inward
    for i, j in ((0, 9), (0, 15), (44, 9), (44, 15), (14, 12), (74, 12), (30, 12), (58, 12), (22, 17), (66, 17)):
        w = 4 if j < 9 else 2; q = [G[j + b][(i + a) % n] for a in range(-w, w + 1) for b in (-2, 2)] + [G[j + b][(i + a) % n] for a in (-w, w) for b in range(-1, 2)]; inner = [G[j + b][(i + a) % n] for a in range(-w + 1, w) for b in range(-1, 2)]; c = G[j][i].co.copy()
        no = (point(2 * math.pi * i / n, (j + 1) / m, 0.01) - point(2 * math.pi * i / n, (j + 1) / m)).normalized(); x = no.orthogonal().normalized(); y = no.cross(x); bmesh.ops.delete(bm, geom=inner, context="VERTS")
        ang = lambda p: math.atan2((p - c).dot(y), (p - c).dot(x)); q = sorted(q, key=lambda p: ang(p.co)); k = len(q); st = sum(ang(p.co) - 2 * math.pi * z / k for z, p in enumerate(q)) / k; ring = []
        for z, p in enumerate(q): t = st + 2 * math.pi * z / k; d = x * math.cos(t) + y * math.sin(t); f = c + d * 0.0062; f -= no * 0.0004; p.co = f; ring.append(d)
        prev = q
        for rr, dep in ((0.0055, 0.0009), (0.0051, 0.0028), (0.0050, 0.0180)):
            cur = [bm.verts.new(c + d * rr - no * dep) for d in ring]
            for z in range(k): bm.faces.new((prev[z], prev[(z + 1) % k], cur[(z + 1) % k], cur[z]))
            prev = cur
        bm.faces.new(prev)
    # rolled rim, foam inside
    prev = G[-1]; R = [point(2 * math.pi * i / n, 1.0) for i in range(n)]
    for off, dy in ((0.0008, 0.0012), (0.0002, 0.0030), (-0.0020, 0.0040), (-0.0050, 0.0034)):
        cur = [bm.verts.new(p + V((p.x, 0, p.z)).normalized() * off + V((0, dy, 0))) for p in R]
        for i in range(n): k = (i + 1) % n; bm.faces.new((prev[i], cur[i], cur[k], prev[k]))
        prev = cur
    skin = {tuple(round(c, 6) for c in v.co): None for ring in [[top]] + G for v in ring if v.is_valid}; bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("dome"); bm.to_mesh(me); bm.free(); o = add("dome", me, MAT, role="dynamic"); smooth(o, 42); me = o.data; p = [o]
    # around the vents the net is pulled out of shape, so the outer skin takes its normals from the true shape
    split = [tuple(c.vector) for c in me.corner_normals]
    for f in me.polygons:
        if all(tuple(round(c, 6) for c in me.vertices[i].co) in skin for i in f.vertices):
            for l in f.loop_indices: q = me.vertices[me.loops[l].vertex_index].co; split[l] = tuple(V((q.x / A ** 2, min(q.y, 0) / H ** 2, q.z / B ** 2)).normalized())
    me.normals_split_custom_set(split)
    secs = []
    for v, off in ((1.0, -0.0045), (0.985, -0.020), (0.9, -0.024), (0.7, -0.024), (0.45, -0.024), (0.2, -0.024), (0.04, -0.024)): secs.append([point(2 * math.pi * i / 36, v, off) + V((0, 0.003 if v == 1.0 else 0, 0)) for i in range(36)])
    p.append(loft(secs, FOAM, 50, caps=(False, True), sharp=False, **D))
    for u in (0, 60, 120, 180, 240, 300): c = point(math.radians(u + 0.01), 0.72, -0.026); p.append(moved(box("pad", (-0.022, -0.030, -0.004), (0.022, 0.030, 0.004), "fabric-mesh-black", bevel=0.0035, **D), c, -(c - V((0, -0.03, 0))), None))
    return p


def ribbon(path, normals, w, mat, t=0.0016):
    secs = []
    for k, (q, no) in enumerate(zip(path, normals)):
        d = (path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)]).normalized(); s = d.cross(no).normalized(); u = s.cross(d); secs.append([q + s * a * w / 2 + u * b * t / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return loft(secs, mat, 40, **D)


def build():
    p = dome(); rot = Matrix.Rotation(TILT, 4, "Y"); lo = 0
    for o in p: bake(o); o.data.transform(rot); o.data.update(); lo = min(lo, min(v.co.z for v in o.data.vertices))
    up = Matrix.Translation((0.004, 0, -lo))
    for o in p: o.data.transform(up); o.data.update()
    c = V((0, 0, 0.286)); r = 0.0192                       # the grip
    # two straps per side come from the ears, join in a divider, and run over the grip
    n = V((0, 1, 0)); wrap = []
    for k in range(13): a = math.radians(-22 + 224 * k / 12); wrap.append((c + V((r * math.cos(a), 0, r * math.sin(a))) + V((0, -0.052, 0)), V((math.cos(a), 0, math.sin(a)))))
    jr, jl = V((0.026, -0.044, 0.222)), V((-0.026, -0.044, 0.222)); path = [jr, jr.lerp(wrap[0][0], 0.5) + V((0.002, 0, 0))] + [w for w, _ in wrap] + [jl.lerp(wrap[-1][0], 0.5) - V((0.002, 0, 0)), jl]; norm = [V((1, 0, 0))] * 2 + [w for _, w in wrap] + [V((-1, 0, 0))] * 2; p.append(ribbon(path, norm, 0.0155, WEB))
    for s, j in ((1, jr), (-1, jl)):
        for y0, x0, z0 in ((-0.022, 0.050, 0.150), (-0.040, 0.034, 0.158)):
            e = V((s * x0, y0, z0)); q = [j + V((0, 0, 0.004)), j.lerp(e, 0.4) + V((s * 0.003, 0, 0)), j.lerp(e, 0.75) + V((s * 0.002, 0, 0)), e]; p.append(ribbon(q, [V((s, 0.2, 0.3))] * 4, 0.0150, WEB))
        p.append(moved(plate(rrect(-0.0125, -0.0105, 0.0125, 0.0105, 0.004, 3), 0.0045, BLK, 0.0014, "xy", -0.0022, **D), j, (s, 0.1, 0.1)))
    # buckle and the loose end of the strap
    b = c + V((0.0245, -0.052, -0.028)); p.append(box("buckle", b + V((-0.0045, -0.0125, -0.021)), b + V((0.0045, 0.0125, 0.021)), BLK, bevel=0.003, **D)); p.append(box("slot", b + V((0.0040, -0.0080, -0.006)), b + V((0.0052, 0.0080, 0.006)), "plastic-graphite", bevel=0.0005, **D))
    e = [b + V((0.004, 0, -0.018)), b + V((0.012, 0.002, -0.032)), b + V((0.017, 0.003, -0.052)), b + V((0.016, 0.002, -0.074))]; p.append(ribbon(e, [V((1, 0, 0.3)), V((1, 0, 0.2)), V((1, 0, 0)), V((1, 0, 0))], 0.0152, WEB))
    o = fuse("helmet", p, "dynamic"); m = min(v.co.z for v in o.data.vertices); o.data.transform(Matrix.Translation((0, 0, -m)))
