"""Parts shared by the things in the basement."""
import math, pathlib, sys
import bmesh, bpy, numpy as np
from mathutils import Matrix, Vector, noise
from bl.common import *

LIGHT = "plastic-resin-light"


def sheet_of(name, rows, mat, closed=False, cap=False, angle=40, **kw):
    """A skin over rows of points, each row as long as the others. closed: every row is a ring. cap: the last ring is filled. The right side out is found by itself."""
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rows]; n = len(V[0])
    for a, b in zip(V, V[1:]):
        for k in range(n if closed else n - 1): j = (k + 1) % n; bm.faces.new((a[k], a[j], b[j], b[k]))
    if cap: bm.faces.new(V[-1])
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=1e-6); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, **kw); harden(o, angle)
    c = sum((v.co for v in me.vertices), Vector()) / len(me.vertices)
    if closed:
        if sum((p.center - c).to_2d().dot(p.normal.to_2d()) * p.area for p in me.polygons) < 0: me.flip_normals(); harden(o, angle)
    elif sum(p.normal.z * p.area for p in me.polygons) < 0 if max(v.co.z for v in me.vertices) - min(v.co.z for v in me.vertices) < 0.03 else sum(-p.normal.y * p.area for p in me.polygons) < 0: me.flip_normals(); harden(o, angle)
    return o


def filled(o, z0, z1, start=0.0):
    """Lays the picture of what is inside around a box or on a drawer, from z0 up to z1. start: where along the picture, in meters."""
    me = o.data; uv = me.uv_layers.new(name="UVMap")
    for p in me.polygons:
        side = (0 if p.normal.y < 0 else 0.84) if abs(p.normal.y) >= abs(p.normal.x) else (0.40 if p.normal.x > 0 else 1.22)
        for l in p.loop_indices: c = me.vertices[me.loops[l].vertex_index].co; uv.data[l].uv = ((start + side + (c.x if side in (0, 0.84) else c.y) * (-1 if side > 0.8 else 1)) / 1.68, (c.z - z0) / (z1 - z0))
    return o


def rounded2(w, d, r, n=4):
    """A rectangle with round corners, counterclockwise."""
    return [(sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)) for sx, sy, t in ((1, 1, 0), (-1, 1, 1), (-1, -1, 2), (1, -1, 3)) for a in ((t + k / n) * math.pi / 2 for k in range(n + 1))]
def rounded(w, d, r, z, n=4): return [(x, y, z) for x, y in rounded2(w, d, min(r, w / 2.2, d / 2.2), n)]


def shift(o, u, v):
    """Moves the grain, so that no two boards look the same."""
    if not o.data.uv_layers: world_uv(o)
    for d in o.data.uv_layers["UVMap"].data: d.uv = (d.uv[0] + u, d.uv[1] + v)


def drop():
    """Bakes in how parts were turned, and puts the lowest point on the floor."""
    obs = [o for o in bpy.data.objects if o.type == "MESH"]; bpy.context.view_layer.update(); low = min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)
    for o in obs: o.data.transform(Matrix.Translation((0, 0, -low)) @ o.matrix_world); o.matrix_world = Matrix()


def resin_shelf(W, D, levels, mat, leg, lip=0.050):
    """A plastic shelf that plugs together: vented trays with a deep rim on round posts. levels: the tops of the trays."""
    r = 0.024; trays, posts = [], []; X, Y = W / 2 - 0.040, D / 2 - 0.040
    for z in levels:
        trays.append(sheet_of("rim", [rounded(W - 2 * i, D - 2 * i, 0.030, q, 3) for i, q in ((0.006, z - lip), (0.0, z - lip + 0.003), (0.0, z - 0.004), (0.004, z), (0.012, z), (0.014, z - 0.003), (0.014, z - 0.007))], mat, closed=True))
        trays.append(sheet_of("under", [rounded(W - 2 * i, D - 2 * i, 0.028, q, 3) for i, q in ((0.012, z - lip), (0.013, z - 0.010))], mat, closed=True)); trays[-1].data.flip_normals()
        trays.append(box("rim-foot", (-W / 2 + 0.03, -D / 2 + 0.0062, z - lip), (W / 2 - 0.03, -D / 2 + 0.0125, z - lip + 0.002), mat, 0))
        n = 11; gap = (W - 0.10) / n                         # bars from front to back with slots between them
        for k in range(n + 1): x = -W / 2 + 0.05 + gap * k; w = 0.021; trays.append(box("bar", (x - w, -D / 2 + 0.013, z - 0.016), (x + w, D / 2 - 0.013, z - 0.0045), mat, 0.0))
        for y in (-D / 6, D / 6): trays.append(box("cross", (-W / 2 + 0.013, y - 0.012, z - 0.0175), (W / 2 - 0.013, y + 0.012, z - 0.0052), mat, 0.0))
    at = [0.0, *levels]
    for a, b in zip(at, at[1:]):
        for sx in (-1, 1):
            for sy in (-1, 1): c = lathe("post", [(r * 0.93, a), (r, a + 0.02), (r, b - lip + 0.004)], leg, 18); c.location = (sx * X, sy * Y, 0); posts.append(c)
    for q in posts: q.data.transform(q.matrix_basis); q.matrix_basis = Matrix()
    join("trays", trays); join("posts", posts)


def pipe(points, r, mat="metal-copper-pipe", seg=10, bend=None, role="dynamic"):
    """A pipe with straight runs and round elbows."""
    P = [Vector(p) for p in points]; bend = bend or r * 2.6; Q = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = (a - b).normalized(), (c - b).normalized(); k = min(bend, (a - b).length * 0.45, (c - b).length * 0.45); p0, p2 = b + u * k, b + v * k; Q += [p0 * (1 - t) ** 2 + b * 2 * t * (1 - t) + p2 * t * t for t in (0, 0.25, 0.5, 0.75, 1)]
    Q.append(P[-1]); bm = bmesh.new(); loops = []; x = None
    for k, p in enumerate(Q):
        d = (Q[min(k + 1, len(Q) - 1)] - Q[max(k - 1, 0)]).normalized(); x = (d.cross(Vector((0.3, 0.9, 0.2)) if abs(d.y) < 0.9 else Vector((1, 0, 0))) if x is None else x - d * x.dot(d)).normalized(); y = d.cross(x)
        loops.append([bm.verts.new(p + (x * math.cos(t) + y * math.sin(t)) * r) for t in (2 * math.pi * i / seg for i in range(seg))])
    for a, b in zip(loops, loops[1:]):
        for i in range(seg): bm.faces.new((a[i - 1], a[i], b[i], b[i - 1]))
    bm.faces.new(loops[0][::-1]); bm.faces.new(loops[-1]); me = bpy.data.meshes.new("pipe"); bm.to_mesh(me); bm.free(); o = add("pipe", me, mat, role=role); smooth(o, 50); return o


def drum(profile, at, way, mat, seg=28, role="shell"):
    """A turned part that points in a direction. profile: (radius, distance along the way)."""
    o = lathe("drum", profile, mat, seg, role=role); o.data.transform(Matrix.Translation(at) @ Vector((0, 0, 1)).rotation_difference(Vector(way)).to_matrix().to_4x4()); return o


PY, PZ = 0.115, 0.70                                            # middle of the cover plate on the left side of the boiler


def flue():
    """What a yearly service needs, on the left side: a cover plate on four nuts, the smoke passages with their soot, a tray, and the smoke pipe to the wall. Everything that moves has its origin where it turns."""
    X = -0.285; IRON, GRAY = "metal-paint-gray", "steel-galvanized"; dark = [box("back", (-0.062, PY - 0.124, PZ - 0.104), (-0.060, PY + 0.124, PZ + 0.104), "soot-black", 0)]
    dark += [box("wall", (X + 0.004, PY + s * 0.1235, PZ - 0.104), (-0.060, PY + s * 0.1255, PZ + 0.104), "firebrick-black", 0) for s in (-1, 1)] + [box("wall", (X + 0.004, PY - 0.124, PZ + s * 0.1035), (-0.060, PY + 0.124, PZ + s * 0.1055), "firebrick-black", 0) for s in (-1, 1)]
    for k in range(4): y = PY - 0.078 + 0.052 * k; dark.append(box("vane", (-0.250, y - 0.005, PZ - 0.060), (-0.061, y + 0.005, PZ + 0.1035), IRON, 0.002))
    dark += [box("tray", (-0.275, PY - 0.112, PZ - 0.103), (-0.080, PY + 0.112, PZ - 0.0995), GRAY, 0.0006)] + [box("rim", (-0.275, PY + a, PZ - 0.103), (-0.080, PY + b, PZ - 0.083), GRAY, 0.0006) for a, b in ((-0.112, -0.1105), (0.1105, 0.112))] + [box("rim", (-0.275, PY - 0.112, PZ - 0.103), (-0.2735, PY + 0.112, PZ - 0.083), GRAY, 0.0006)]; join("flue", dark)
    n = 22; V, F = [], []                                      # soot hangs on the front edges and faces of the vanes like fur
    for k in range(4):
        y = PY - 0.078 + 0.052 * k; first = len(V)
        for j in range(n + 1):
            z = PZ - 0.063 + 0.166 * j / n
            for i, (dx, dy) in enumerate(((0.15, -0.0062), (0.05, -0.0085), (0.0, -0.0095), (-0.0085, -0.004), (-0.0085, 0.004), (0.0, 0.0095), (0.05, 0.0085), (0.15, 0.0062))): q = 1 + 0.55 * noise.noise(Vector((k * 7 + i * 1.3, z * 95, dx * 40))); V.append((-0.250 + dx - (0.004 * q if dx <= 0 else 0), y + dy * (0.75 + 0.35 * q), z))
        for j in range(n): F += [(first + j * 8 + i, first + (j + 1) * 8 + i, first + (j + 1) * 8 + i + 1, first + j * 8 + i + 1) for i in range(7)]
    me = bpy.data.meshes.new("soot"); me.from_pydata(V, [], F); o = add("soot", me, "soot-black", role="dynamic"); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(me); bm.free()
    if sum(p.normal.x * p.area for p in me.polygons if p.center.x < -0.250) > 0: me.flip_normals()
    smooth(o, 60); o.data.transform(Matrix.Translation((0.061, 0, 0))); o.location = (-0.061, 0, 0)
    V, F = [], []; a, b = 14, 14                               # the heap in the tray. It grows from nothing, so its origin is the bottom of the tray
    for j in range(b + 1):
        for i in range(a + 1): u, v = 2 * i / a - 1, 2 * j / b - 1; h = max(0, (1 - u * u) * (1 - v * v)) ** 0.6; V.append((u * 0.088, v * 0.104, h * (0.021 + 0.013 * noise.noise(Vector((u * 3, v * 3, 5))) + 0.004 * noise.noise(Vector((u * 13, v * 13, 2))))))
    F = [(j * (a + 1) + i, j * (a + 1) + i + 1, (j + 1) * (a + 1) + i + 1, (j + 1) * (a + 1) + i) for j in range(b) for i in range(a)]; me = bpy.data.meshes.new("ash"); me.from_pydata(V, [], F); o = add("ash", me, "soot-black", role="dynamic"); smooth(o, 60); o.location = (-0.180, PY, PZ - 0.0992)
    # the plate hangs on its front edge, so that it swings away from the pipe behind it
    y0 = PY - 0.142; c = [box("p", (X - 0.006, y0, PZ - 0.122), (X - 0.001, PY + 0.142, PZ + 0.122), "enamel-black", 0.0015), box("rope", (X - 0.0012, PY - 0.130, PZ - 0.110), (X + 0.0035, PY + 0.130, PZ + 0.110), "firebrick-black", 0.002), box("grip", (X - 0.030, PY + 0.060, PZ - 0.040), (X - 0.024, PY + 0.072, PZ + 0.040), GRAY, 0.002)] + [box("post", (X - 0.026, PY + 0.061, PZ + s * 0.034 - 0.005), (X - 0.004, PY + 0.071, PZ + s * 0.034 + 0.005), GRAY, 0.001) for s in (-1, 1)] + [drum([(0.0055, -0.020), (0.0055, 0.020)], (X - 0.005, y0 - 0.002, PZ + s * 0.080), (0, 0, 1), GRAY, 10) for s in (-1, 1)]
    for q in c: q["role"] = "dynamic"
    c = join("cover", c); c.data.transform(Matrix.Translation((-(X - 0.005), -(y0 - 0.002), -PZ))); c.location = (X - 0.005, y0 - 0.002, PZ)
    for k, (sy, sz) in enumerate(((-1, 1), (1, 1), (1, -1), (-1, -1))): o = drum([(0.0155, 0), (0.0155, 0.0012), (0.0105, 0.0014), (0.0105, 0.0085), (0.0060, 0.0088), (0.0060, 0.0130), (0, 0.0130)], (0, 0, 0), (-1, 0, 0), GRAY, 6, "dynamic"); o.name = f"nut-{k + 1}"; o.location = (X - 0.0062, PY + sy * 0.118, PZ + sz * 0.098)


def smoke():
    """The smoke pipe: up out of the top at the right side, a bend, and level toward the back wall. A tee with the round draft opening, the draft fan with its motor at the end, and from its side a short pipe into the clay flue tile
    that sticks out of the right wall (x 0.585, the back wall is y 1.09). Red sealant at the joints around the fan."""
    G, RED, TILE, CEM = "steel-galvanized", "plastic-red-button", "terracotta-clay", "concrete-block-gray"; x, z, r = 0.165, 1.150, 0.076; fy, R = 0.895, 0.128
    band = lambda at, way, r=r: drum([(r, -0.010), (r + 0.0030, -0.008), (r + 0.0030, 0.008), (r, 0.010)], at, way, G, 32)
    g = [pipe([(x, 0.225, 0.945), (x, 0.225, z), (x, fy - 0.045, z)], r, G, 32, 0.135, "shell"), drum([(r, 0), (r + 0.028, 0.001), (r + 0.026, 0.004), (r, 0.006)], (x, 0.225, 0.949), (0, 0, 1), G, 32), band((x, 0.385, z), (0, 1, 0)), band((x, 0.625, z), (0, 1, 0))]
    ty = 0.745; g += [drum([(r, 0), (r, 0.185), (r + 0.004, 0.187), (r + 0.004, 0.215), (r - 0.003, 0.216), (r - 0.004, 0.150), (0, 0.150)], (x, ty, z), (-1, 0, 0), G, 32)]      # the draft opening, with the round flap a little open
    flap = drum([(r - 0.007, 0), (r - 0.007, 0.0016), (0, 0.0016)], (0, 0, 0), (-1, 0, 0), "metal-aluminum-satin", 32); flap.data.transform(Matrix.Translation((x - 0.200, ty, z)) @ Matrix.Rotation(math.radians(14), 4, "Y")); g.append(flap)
    g += [drum([(0.004, 0), (0.004, 2 * r - 0.012)], (x - 0.200, ty - r + 0.006, z + 0.006), (0, 1, 0), G, 8)]
    g += [drum([(r + 0.004, -0.052), (R - 0.012, -0.050), (R, -0.044), (R, -0.036), (R + 0.005, -0.034), (R + 0.005, -0.028), (R, -0.026), (R, 0.040), (R - 0.010, 0.050), (0.050, 0.052), (0.050, 0.060), (0, 0.060)], (x, fy, z), (0, 1, 0), G, 44)]
    a, b = Vector((x + 0.070, fy, z + 0.040)), Vector((0.330, fy, 1.230)); w = (b - a).normalized(); g += [pipe([a, b, (0.44, fy, 1.245)], 0.056, G, 28, 0.05, "shell")]; join("smoke-pipe", g)
    m = [drum([(0.036, 0), (0.044, 0.004), (0.044, 0.060), (0.036, 0.068), (0, 0.069)], (x, fy + 0.058, z), (0, 1, 0), "plastic-black-matte", 24), box("cap", (x - 0.090, fy + 0.050, z - 0.040), (x - 0.030, fy + 0.112, z + 0.036), "plastic-black-matte", 0.005)]; join("draft-motor", m)
    join("sealant", [drum([(r - 0.001, 0), (r + 0.0075, 0.002), (r + 0.006, 0.017), (r - 0.001, 0.022)], (x, fy - 0.076, z), (0, 1, 0), RED, 32)] + [drum([(0.055, 0), (0.0625, 0.002), (0.061, 0.014), (0.055, 0.018)], a + w * t, w, RED, 28) for t in (0.062, 0.100)])
    q = box("tile", (0.365, fy - 0.112, 1.245 - 0.118), (0.583, fy + 0.112, 1.245 + 0.118), TILE, 0.034); harden(q, 40); q["role"] = "shell"
    c = [box("cement", (0.358, fy - 0.088, 1.245 - 0.094), (0.368, fy + 0.088, 1.245 + 0.094), CEM, 0.004), drum([(0.056, -0.012), (0.070, -0.010), (0.086, 0.002), (0, 0.004)], (0.357, fy, 1.241), (1, 0, 0), CEM, 28)]; join("cement", c); join("flue-tile", [q])
    join("fan-cable", [pipe([(x - 0.060, fy + 0.080, z - 0.038), (x - 0.060, fy + 0.080, 0.98), (x - 0.060, 0.500, 0.86), (x - 0.060, 0.470, 0.86)], 0.0075, "steel-galvanized", 10, 0.07)])



def boiler():
    Y0, Y1 = -0.16, 0.48; T = 2.255; blocks = []
    for i, y in enumerate((-0.17, 0.165)):
        for s in (-1, 1): blocks.append(box("block", (s * 0.004, y, 0), (s * 0.30, y + 0.327, 0.195), "concrete-block-gray", 0.004))
    join("blocks", blocks); Y = "enamel-cream-yellow"; skin = box("case", (-0.285, Y0, 0.197), (0.285, Y1, 0.95), Y, 0.010); cut(skin, (-0.30, PY - 0.125, PZ - 0.105), (-0.04, PY + 0.125, PZ + 0.105)); harden(skin, 35); case = [skin, box("base", (-0.275, Y0 + 0.012, 0.1945), (0.275, Y1 - 0.012, 0.21), "plastic-black-matte", 0.002)]
    case += [box("seam", (-0.2862, 0.335, 0.215), (-0.2845, 0.3385, 0.935), "backing-black", 0), box("plate", (-0.19, Y0 - 0.006, 0.30), (0.19, Y0 + 0.002, 0.70), "enamel-black", 0.003)]; join("case", case)
    # the burner in front: flange, blast tube, housing with its motor, transformer on top
    B, C = "enamel-black", "enamel-ivory-outdoor"; b = [drum([(0.105, 0), (0.105, 0.012), (0.060, 0.014), (0.060, 0.09), (0, 0.09)], (0.02, Y0 - 0.005, 0.46), (0, -1, 0), "steel-galvanized"), drum([(0.095, -0.105), (0.108, -0.10), (0.108, 0.02), (0.098, 0.03), (0, 0.032)], (0.055, Y0 - 0.155, 0.46), (1, 0, 0), C, 36)]
    b += [drum([(0.072, 0), (0.076, 0.004), (0.076, 0.115), (0.066, 0.128), (0.030, 0.132), (0, 0.132)], (0.085, Y0 - 0.155, 0.46), (1, 0, 0), B), drum([(0.040, 0), (0.042, 0.004), (0.042, 0.06), (0.034, 0.066), (0, 0.067)], (-0.05, Y0 - 0.155, 0.46), (-1, 0, 0), "metal-paint-gray", 24), box("top", (-0.045, Y0 - 0.215, 0.555), (0.095, Y0 - 0.095, 0.635), B, 0.006), box("relay", (-0.030, Y0 - 0.268, 0.42), (0.085, Y0 - 0.225, 0.52), "metal-paint-gray", 0.004)]; join("burner", b)
    # controls on the front top edge: a red box and a black one, with plain faces
    q = [box("red", (-0.015, Y0 - 0.055, 0.80), (0.095, Y0 + 0.002, 0.935), "plastic-red-gloss", 0.004), box("black", (0.105, Y0 - 0.060, 0.79), (0.205, Y0 + 0.002, 0.925), "plastic-black-matte", 0.004), box("gray", (0.225, Y0 - 0.045, 0.62), (0.280, Y0 + 0.002, 0.74), "metal-paint-gray", 0.003)]
    q += [box("plate", (0.012, Y0 - 0.0562, 0.836), (0.068, Y0 - 0.0545, 0.908), "steel-galvanized", 0.0008, role="dynamic"), box("slot", (0.034, Y0 - 0.0566, 0.860), (0.046, Y0 - 0.0556, 0.884), "backing-black", 0, role="dynamic"), drum([(0.034, 0), (0.036, 0.003), (0.036, 0.022), (0.032, 0.025), (0, 0.025)], (-0.13, Y0 - 0.0, 0.84), (0, -1, 0), "metal-silver-satin", 24, "dynamic"), drum([(0.030, 0), (0, 0.0006)], (-0.13, Y0 - 0.0252, 0.84), (0, -1, 0), "paper-carton-white", 24, "dynamic")]; join("controls", q)
    s = box("switch", (-0.0042, -0.0135, -0.0045), (0.0042, 0.002, 0.0045), "plastic-red-button", 0.0015, role="dynamic"); s.data.transform(Matrix.Rotation(math.radians(-28), 4, "X")); s.location = (0.040, Y0 - 0.0555, 0.872)
    s = box("needle", (-0.0011, -0.0008, -0.006), (0.0011, 0, 0.022), "plastic-black-matte", 0, role="dynamic"); s.location = (-0.13, Y0 - 0.0259, 0.84)
    # the oil filter with its thin copper line, and the hose to the burner
    f = [drum([(0.052, 0), (0.054, 0.003), (0.054, 0.062), (0.050, 0.070), (0.020, 0.074), (0.020, 0.086), (0, 0.087)], (-0.20, Y0 - 0.075, 0.44), (0, 0, 1), "plastic-white", 24), drum([(0.046, 0), (0.050, 0.004), (0.050, 0.030), (0.054, 0.032), (0.054, 0.040), (0, 0.040)], (-0.20, Y0 - 0.075, 0.40), (0, 0, 1), "plastic-red-gloss", 24), box("arm", (-0.212, Y0 - 0.03, 0.408), (-0.188, Y0 + 0.002, 0.436), "steel-galvanized", 0.002)]; join("filter", f)
    p = [pipe([(-0.255, Y0 - 0.075, 0.42), (-0.33, Y0 - 0.075, 0.42), (-0.33, Y0 - 0.075, 0.012), (-0.33, 0.43, 0.012)], 0.006), pipe([(-0.145, Y0 - 0.075, 0.42), (-0.10, Y0 - 0.10, 0.36), (-0.04, Y0 - 0.17, 0.33), (0.02, Y0 - 0.20, 0.36)], 0.007, "plastic-black-matte", 8, 0.04)]
    # hot water: up from the case to a header, four zones with valves up to the joists, and the way back down
    zs = (-0.17, -0.06, 0.05, 0.16); hy, hz = 0.10, 1.22; p += [pipe([(-0.10, 0.10, 0.94), (-0.10, 0.10, hz), (0.23, 0.10, hz)], 0.019, seg=14), pipe([(-0.21, 0.10, hz), (0.23, 0.10, hz)], 0.019, seg=14)]
    for k, x in enumerate(zs): p += [pipe([(x, hy, hz), (x, hy, T)], 0.0115, seg=12)]
    v = [x for u in zs for x in (box("valve", (u - 0.034, hy - 0.050, 1.60), (u + 0.034, hy + 0.030, 1.72), "metal-aluminum-satin", 0.003, role="dynamic"), drum([(0.0165, 0), (0.0165, 0.075)], (u, hy, 1.525), (0, 0, 1), "metal-brass", 14, "dynamic"), drum([(0.0150, 0), (0.0150, 0.022)], (u, hy, 1.99), (0, 0, 1), "metal-copper-pipe", 14, "dynamic"))]; join("valves", v)
    p += [pipe([(0.335, 0.28, T), (0.335, 0.28, 0.62), (0.335, -0.02, 0.62), (0.335, -0.02, 0.33), (0.27, -0.02, 0.33)], 0.0185, seg=14), pipe([(0.23, hy, hz), (0.37, hy, hz), (0.37, -0.02, hz), (0.37, -0.45, hz), (0.37, -0.45, T)], 0.0145, seg=12)]
    pump = [drum([(0.036, 0), (0.052, 0.006), (0.052, 0.050), (0.046, 0.058), (0.046, 0.120), (0.040, 0.128), (0, 0.130)], (0.335, 0.262, 0.86), (0, -1, 0), "paint-burner-green", 24), box("cap", (0.310, 0.10, 0.905), (0.360, 0.18, 0.955), "metal-paint-gray", 0.003)] + [drum([(0.036, 0), (0.036, 0.014)], (0.335, 0.28, z), (0, 0, 1), "metal-paint-gray", 6, "dynamic") for z in (0.775, 0.925)]; join("pump", pump)
    # the expansion tank lies on top, beside the smoke pipe and over the back edge
    ex, ey, ez = -0.062, 0.425, 1.112; e = [drum([(0, -0.235), (0.06, -0.232), (0.115, -0.212), (0.143, -0.175), (0.150, -0.13), (0.150, -0.003), (0.1525, -0.001), (0.1525, 0.004), (0.150, 0.006), (0.150, 0.13), (0.143, 0.175), (0.115, 0.212), (0.06, 0.232), (0, 0.235)], (ex, ey, ez), (0, 1, 0), "enamel-blue-gray", 36)]
    e += [box("cradle", (ex - 0.07, y - 0.010, 0.949), (ex + 0.07, y + 0.010, 0.981), "metal-paint-gray", 0.002) for y in (0.32, 0.45)]; join("expansion", e); p.append(pipe([(ex, 0.195, ez), (ex, 0.10, ez), (ex, 0.10, hz)], 0.0095))
    join("pipes", p); c = [pipe([(0.155, Y0 - 0.03, 0.92), (0.155, Y0 - 0.03, 1.75), (0.12, Y0 + 0.02, 2.02), (-0.10, 0.02, 2.12), (-0.28, 0.02, T - 0.008)], 0.0095, "steel-galvanized", 10, 0.16), pipe([(0.155, Y0 - 0.03, 0.80), (0.155, Y0 - 0.09, 0.70), (0.08, Y0 - 0.15, 0.63)], 0.0085, "steel-galvanized", 10, 0.05), pipe([(0.25, Y0 - 0.02, 0.62), (0.25, Y0 - 0.05, 0.54), (0.17, Y0 - 0.10, 0.52)], 0.0075, "steel-galvanized", 8, 0.03)]; join("conduit", c)
    flue(); smoke()
    for o in bpy.data.objects:
        if o.location.length > 0: o.location += Vector((-0.016, -0.079, 0))
        else: o.data.transform(Matrix.Translation((-0.016, -0.079, 0)))
