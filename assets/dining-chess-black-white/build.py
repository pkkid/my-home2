"""Black and white chess board with a full Staunton set in the start position. White stands on the -Y side, black on the +Y side.
Every piece is made once and copied. The knights are carved from an outline: thickness, mane, cheek, eye, nostril, and mouth come from code."""
import math, random
import numpy as np
from mathutils import geometry
from bl.common import *
from boards import grain

SIDE, THICK, SQ = 0.42, 0.020, 0.0455
MM = 0.00088


def turned(profile, segments):
    """Spins (radius, height) points in millimeters, from the underside up."""
    o = lathe("turned", [(r * MM, z * MM) for r, z in profile], None, segments=segments); smooth(o, 42); return o


def curve(points, n):
    """A smooth line through a few (radius, height) points."""
    out = []
    for k in range(len(points) - 1):
        a, b, c, d = points[max(k - 1, 0)], points[k], points[k + 1], points[min(k + 2, len(points) - 1)]
        for i in range(n):
            t = i / n; out.append(tuple(0.5 * (2 * b[j] + (c[j] - a[j]) * t + (2 * a[j] - 5 * b[j] + 4 * c[j] - d[j]) * t * t + (3 * b[j] - a[j] - 3 * c[j] + d[j]) * t ** 3) for j in (0, 1)))
    return out + [points[-1]]


def base(r, h): return [(r * 0.96, 0), (r, 0.9), (r, 3.0), (r * 0.9, 4.8 * h), (r * 0.885, 5.3 * h), (r * 0.84, 6.5 * h), (r * 0.72, 7.1 * h)]      # wide foot with the usual two steps


def pawn(): return turned(base(13.6, 1) + [(8.8, 8.2), (6.4, 11.6), (4.9, 17), (4.4, 23.6), (7.6, 25.0), (7.9, 25.9), (4.8, 27.3)] + [(7.7 * math.sin(a), 33.4 - 7.7 * math.cos(a)) for a in (0.8, 1.25, 1.7, 2.15, 2.62, math.pi)], 18)
def bishop():
    o = turned(base(15.6, 1.1) + [(10.4, 9.4), (7.2, 13.6), (5.3, 23), (4.8, 36.6), (8.6, 38.0), (9.0, 38.9), (6.2, 40.2), (7.4, 41.5), (5.6, 43.0), (7.4, 46), (8.1, 49.6), (6.8, 56), (4.2, 60.4), (1.9, 63.0), (2.9, 64.9), (2.4, 66.2), (0, 66.7)], 18)
    c = box("slit", (-0.0008, -0.02, -0.007), (0.0008, 0.02, 0.012), None, bevel=0); c.data.transform(Matrix.Translation((0, -0.0058, 0.0545)) @ Matrix.Rotation(math.radians(-38), 4, "X") @ Matrix.Rotation(math.radians(90), 4, "Z") @ Matrix.Rotation(0, 4, "X"))
    m = o.modifiers.new("slit", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; apply(o); bpy.data.objects.remove(c); smooth(o, 38); return o
def rook():
    o = turned(base(15.8, 1.1) + [(10.8, 9.4), (8.2, 14), (7.1, 22), (6.9, 32), (9.6, 33.2), (10, 34.1), (8.6, 35.3), (11.0, 39.6), (11.2, 47.5), (10.7, 48), (8.3, 48), (8.1, 47.6), (8.1, 43.4), (0, 43.2)], 20)
    for k in range(3):
        c = box("notch", (-0.02, -0.0015, 0.0445), (0.02, 0.0015, 0.06), None, bevel=0); c.data.transform(Matrix.Rotation(math.radians(60 * k + 30), 4, "Z")); m = o.modifiers.new("n", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; apply(o); bpy.data.objects.remove(c)
    smooth(o, 38); return o
def crown(r, z): return [(7.6, z + 0.9), (8, z + 1.7), (6.4, z + 2.9), (8.8, z + 4.0), (9.2, z + 4.9), (6.3, z + 6.2), (6.1, z + 8.5), (7.3, z + 14.5), (r, z + 21.5)]
def queen():
    o = turned(base(17.6, 1.25) + [(11.8, 10.6), (7.9, 16), (5.9, 27), (5.4, 46)] + crown(10.6, 46.6) + [(10.9, 69.0), (10.2, 69.4), (8.2, 68.6), (6.6, 70), (3.2, 72.2), (2.3, 73), (3.2, 75.4), (2.2, 77.4), (0, 77.9)], 22)
    parts = [o]
    for k in range(9):                                         # scalloped rim
        a = k * 2 * math.pi / 9; c = lathe("bite", [(0, -0.004), (0.0024, -0.004), (0.0024, 0.004), (0, 0.004)], None, segments=8); c.data.transform(Matrix.Rotation(a, 4, "Z") @ Matrix.Translation((0.0104, 0, 0.0703)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
        m = o.modifiers.new("n", "BOOLEAN"); m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.object = c; apply(o); bpy.data.objects.remove(c)
    smooth(o, 38); return o
def king():
    o = turned(base(18.4, 1.3) + [(12.4, 11), (8.5, 17), (6.3, 29), (5.8, 50)] + crown(10.8, 50.6) + [(11.1, 73.2), (10.6, 73.8), (9.0, 74.5), (5.6, 77.6), (2.5, 80.0), (3.1, 81.3), (0, 82.4)], 22)
    out = [(-1.5, 81.6), (-1.0, 85.6), (-4.1, 84.9), (-4.1, 89.7), (-1.1, 89.0), (-1.7, 93.6), (1.7, 93.6), (1.1, 89.0), (4.1, 89.7), (4.1, 84.9), (1.0, 85.6), (1.5, 81.6)]
    bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x * MM, -0.0016, z * MM)) for x, z in out]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in e["geom"] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0.0032, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.00055, segments=1, affect="EDGES"); me = bpy.data.meshes.new("cross"); bm.to_mesh(me); bm.free(); c = add("cross", me); smooth(c, 40); return join("king", [o, c])


OUTLINE = [(11.2, 13.4), (12.7, 17.5), (12.6, 22.5), (10.4, 27.2), (7.4, 30.6), (7.0, 32.4), (9.2, 32.6), (12.2, 30.9), (15.2, 30.1), (17.3, 31.4), (17.7, 34.0), (16.4, 37.0), (13.2, 41.6), (10.2, 46.4), (8.4, 50.4), (7.7, 54.2), (6.2, 58.2), (4.0, 55.6), (1.4, 54.2), (-3.4, 52.4), (-8.0, 48.0), (-11.2, 41.6), (-12.9, 34.4), (-13.4, 27), (-12.9, 19.5), (-11.8, 13.4)]


def knight_head(goal):
    P = np.array(curve(OUTLINE, 5)[:-1] + [OUTLINE[-1]]); Q = np.roll(P, -1, 0)
    def dist(p, a, b): d = b - a; t = np.clip(((p[:, None] - a) * d).sum(2) / np.maximum((d * d).sum(1), 1e-9), 0, 1); return np.sqrt((((p[:, None] - a) - d * t[..., None]) ** 2).sum(2))
    def inside(p): c = np.zeros(len(p), bool); x, y = p.T; ok = [((a[1] > y) != (b[1] > y)) & (x < (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1] + 1e-12) + a[0]) for a, b in zip(P, Q)]; return np.logical_xor.reduce(ok)
    step = 0.62; g = np.array([(x + (step / 2 if j % 2 else 0), y) for j, y in enumerate(np.arange(13, 59, step * 0.87)) for x in np.arange(-15, 19, step)]); g = g[inside(g)]; g = g[dist(g, P, Q).min(1) > 0.42]
    pts = np.concatenate([P, g]); d = dist(pts, P, Q).min(1); d[:len(P)] = 0; f, z = pts.T
    s = np.clip((z - 13.4) / 41, 0, 1); smoothstep = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(np.clip((v - a) / (b - a), 0, 1))
    half = 9.6 - 4.4 * smoothstep(0.0, 0.62, s) - 1.2 * smoothstep(0.62, 1, s)                                   # half thickness: neck to head
    muzzle = smoothstep(4, 16, f) * smoothstep(27, 31, z); half = half * (1 - muzzle) + (4.0 + 0.5 * smoothstep(15, 17, f)) * muzzle
    R = 3.6; t = half * np.sqrt(np.clip(1 - (1 - np.minimum(d / R, 1)) ** 2, 0, 1)); blob = lambda x, y, r: np.exp(-((f - x) ** 2 + (z - y) ** 2) / (r * r))
    t += 1.0 * blob(5.4, 39.2, 4.0) * (d > 0) - 0.9 * blob(11.8, 38.0, 2.2) + 0.7 * blob(9.4, 45.0, 1.7)         # cheek, hollow beside the nose, brow
    r = np.hypot((f - 9.0) * math.cos(0.7) - (z - 42.8) * math.sin(0.7), ((f - 9.0) * math.sin(0.7) + (z - 42.8) * math.cos(0.7)) * 1.5); t += 0.75 * np.exp(-(r / 1.0) ** 2) - 0.75 * np.exp(-((r - 1.9) / 0.55) ** 2)      # eye in its socket
    t -= 1.1 * np.exp(-(((f - 15.4) / 0.9) ** 2 + ((z - 34.8) / 0.7) ** 2)) + 0.8 * np.exp(-((z - 32.7 - 0.12 * (f - 12)) / 0.42) ** 2) * smoothstep(11.0, 12.6, f)        # nostril, mouth
    t -= 1.0 * np.exp(-(((f - 5.2) / 0.8) ** 2 + ((z - 53.6) / 2.6) ** 2)); t -= 0.7 * np.exp(-((np.hypot(f - 4.6, z - 38.8) - 6.9) / 0.6) ** 2) * smoothstep(2, 7, f) * smoothstep(40, 35, z)   # ear, line behind the jaw
    back = P[5 * 17:5 * 25 + 1]; bd = dist(pts, back[:-1], back[1:]); along = bd.argmin(1) * 1.0; near = bd.min(1); seg = np.linalg.norm(back[1:] - back[:-1], axis=1); run = np.concatenate([[0], np.cumsum(seg)])
    a, b = back[along.astype(int)], back[along.astype(int) + 1]; tt = np.clip(((pts - a) * (b - a)).sum(1) / ((b - a) ** 2).sum(1), 0, 1); arc = run[along.astype(int)] + tt * seg[along.astype(int)]
    mane = smoothstep(6.6, 5.6, near); t += 0.55 * mane * (d > 0.3); t -= 0.95 * np.exp(-((near - 6.4) / 0.55) ** 2)                 # the mane stands out, with a cut line and slanting locks
    lock = np.abs(((arc + near * 0.75) / 4.3) % 1 - 0.5) * 4.3; t -= 0.95 * np.exp(-(lock / 0.55) ** 2) * mane * smoothstep(0.2, 1.2, d)
    t = np.where(d > 0, np.maximum(t, 0.25), 0.0)
    vs, _, tris, *_ = geometry.delaunay_2d_cdt([Vector(p) for p in pts], [], [list(range(len(P)))], 1, 1e-6); vs = np.array([tuple(v) for v in vs]); assert len(vs) == len(pts)
    bm = bmesh.new(); L = [bm.verts.new((-w * MM, -x * MM, y * MM)) for (x, y), w in zip(pts, t)]; Rr = [L[i] if d[i] == 0 else bm.verts.new((t[i] * MM, -pts[i][0] * MM, pts[i][1] * MM)) for i in range(len(pts))]
    for q in tris:
        bm.faces.new([L[i] for i in q]); h = [Rr[i] for i in q][::-1]
        if len(set(h) - {L[i] for i in q}): bm.faces.new(h)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("head"); bm.to_mesh(me); bm.free(); o = add("head", me)
    m = o.modifiers.new("d", "DECIMATE"); m.ratio = goal / len(me.polygons); m.use_symmetry = True; m.symmetry_axis = "X"; apply(o); smooth(o, 55); return o


def knight(): return join("knight", [turned(base(15.6, 1.1) + [(13.0, 9.2), (13.2, 10.2), (12.3, 11.4), (13.4, 13.0), (12.8, 14.2), (0, 14.8)], 20), knight_head(900)])


def quad_sheet(name, mat, cells):
    """Flat squares, each with its own bit of veneer."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap"); S = material_spec(mat)["size_m"][0]; rnd = random.Random(name)
    for i, j in cells:
        x, y = (i - 4) * SQ, (j - 4) * SQ; du, dv, tw = rnd.random(), rnd.random(), rnd.uniform(-0.02, 0.02); f = bm.faces.new([bm.verts.new((x + a * SQ, y + b * SQ, THICK)) for a, b in ((0, 0), (1, 0), (1, 1), (0, 1))])
        for l, (a, b) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (a * SQ / S + du - tw * b, b * SQ / S + dv + tw * a)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); return add(name, me, mat, role="dynamic")


def build():
    dark = [(i, j) for i in range(8) for j in range(8) if (i + j) % 2 == 0]; light = [(i, j) for i in range(8) for j in range(8) if (i + j) % 2]
    parts = [quad_sheet("dark", "plastic-silver-gray", dark), quad_sheet("light", "acrylic-white", light)]; a, b = SIDE / 2, 4 * SQ
    for k in range(4):                                         # frame with mitred corners
        ring = [(b, 0, 0), (a - 0.0014, 0, 0), (a, 0, 0.0014), (a, 0, THICK - 0.0016), (a - 0.0005, 0, THICK - 0.0005), (a - 0.0016, 0, THICK), (b, 0, THICK)]
        bm = bmesh.new(); q = [[bm.verts.new((x, s * x, z)) for x, _, z in ring] for s in (-1, 1)]
        for i in range(6): bm.faces.new((q[0][i], q[0][i + 1], q[1][i + 1], q[1][i]))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new("frame"); bm.to_mesh(me); bm.free(); o = add("frame", me, "plastic-black-satin", role="dynamic")
        if sum((p.center.x - (a + b) / 2) * p.normal.x + (p.center.z - THICK / 2) * p.normal.z for p in o.data.polygons) < 0: o.data.flip_normals()
        harden(o, 30); grain(o, "y", 7 + k); o.data.transform(Matrix.Rotation(k * math.pi / 2, 4, "Z")); parts.append(o)
    o = join("board", parts); o["role"] = "dynamic"
    kinds = {"p": pawn(), "r": rook(), "n": knight(), "b": bishop(), "q": queen(), "k": king()}
    for o in kinds.values(): print("  ", o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "triangles")
    for color, mat, rows, turn in (("white", "acrylic-white", (0, 1), 180), ("black", "plastic-black-satin", (7, 6), 0)):
        rnd, copies = random.Random(color), []
        for row, line in zip(rows, ("rnbqkbnr", "pppppppp")):
            for i, k in enumerate(line):
                o = add("piece", kinds[k].data.copy(), role="dynamic"); o.data.materials.clear(); o.data.materials.append(material(mat)); grain(o, "z", hash((color == "black", row, i)) % 9999)
                o.data.transform(Matrix.Translation(((i - 3.5) * SQ + rnd.uniform(-1, 1) * 0.0016, (row - 3.5) * SQ + rnd.uniform(-1, 1) * 0.0016, THICK + 0.0002)) @ Matrix.Rotation(math.radians(turn + rnd.uniform(-1, 1) * (14 if k == "n" else 180 if k in "prq" else 9)), 4, "Z")); copies.append(o)
        o = join(f"pieces-{color}", copies); o["role"] = "dynamic"
    for o in kinds.values(): bpy.data.objects.remove(o)
