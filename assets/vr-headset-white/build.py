"""A VR headset lying on a shelf: a rounded light gray visor with four cameras, a dark face cushion, two lenses, and a soft gray strap that has slumped behind it.
The front looks to -Y. Millimeters in the numbers, meters in the result."""
import math
import bmesh, bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from bl.common import *
MM, Z0 = .001, 52.0                                     # the middle of the visor is this high


def outline(w, h, r, n=9):
    """A rectangle with round corners, seen from the front, with evenly spread points: (x, z) from the middle. w, h: half sizes."""
    r = min(r, w, h) - .01; pts = []
    for sx, sz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        pts += [(sx * (w - r) + r * math.cos(math.radians(a0 + 90 * k / n)), sz * (h - r) + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    out = []
    for i, p in enumerate(pts):                          # the straight sides need points too, or they cannot bend
        q = pts[(i + 1) % len(pts)]; m = max(1, round(math.dist(p, q) / 9)); out += [(p[0] + (q[0] - p[0]) * k / m, p[1] + (q[1] - p[1]) * k / m) for k in range(m)]
    return out


def loft(name, rings, mat, front=False, back=False, angle=40):
    """rings: lists of points with equal length, from front to back."""
    bm = bmesh.new(); R = [[bm.verts.new(Vector(p) * MM) for p in r] for r in rings]; n = len(R[0])
    for a, b in zip(R, R[1:]):
        for i in range(n): bm.faces.new((a[i], b[i], b[(i + 1) % n], a[(i + 1) % n]))
    if front: bm.faces.new(R[0])
    if back: bm.faces.new(R[-1][::-1])
    if front and back: bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, angle); return o


COUNT = 72
def even(pts, n=COUNT):
    """The same outline with exactly n points, so that different ones can be joined."""
    P = pts + [pts[0]]; L = [0]
    for a, b in zip(P, P[1:]): L.append(L[-1] + math.dist(a, b))
    out = []; j = 0
    for k in range(n):
        s = L[-1] * k / n
        while L[j + 1] < s: j += 1
        t = (s - L[j]) / max(1e-9, L[j + 1] - L[j]); out.append((P[j][0] + (P[j + 1][0] - P[j][0]) * t, P[j][1] + (P[j + 1][1] - P[j][1]) * t))
    return out
def ring(y, w, h, r, bow=0.0, nose=0.0, up=0.0):
    """bow: how much further back the sides are than the middle, as a face needs it. nose: the notch at the bottom."""
    return [(x, y + bow * (x / 80) ** 2, Z0 + up + z + (nose * math.exp(-(x / 17) ** 2) if z < 0 else 0)) for x, z in even(outline(w, h, r))]


def band(name, path, across, wide, thick, mat="fabric-elastic-gray"):
    """A strap along a smooth line. across: the direction of its width at each point. wide: one number, or one for each point."""
    P = [Vector(p) for p in path]; X = [Vector(a).normalized() for a in across]; W = wide if isinstance(wide, (list, tuple)) else [wide] * len(P); pts, xs, ws = [], [], []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]
        for i in range(8): t = i / 8; pts.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)); xs.append(X[k].lerp(X[k + 1], t)); ws.append(W[k] + (W[k + 1] - W[k]) * t)
    pts.append(P[-1]); xs.append(X[-1]); ws.append(W[-1]); bm = bmesh.new(); uv = bm.loops.layers.uv.new("uv0"); R, along = [], [0]; prof = [(-.5, 0), (-.49, .36), (-.46, .5), (0, .54), (.46, .5), (.49, .36), (.5, 0), (.49, -.36), (.46, -.5), (0, -.54), (-.46, -.5), (-.49, -.36)]
    for k, p in enumerate(pts):
        d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized(); x = (xs[k] - d * xs[k].dot(d)).normalized(); n = x.cross(d); R.append([bm.verts.new((p + x * u * ws[k] + n * v * thick) * MM) for u, v in prof])
        if k: along.append(along[-1] + (p - pts[k - 1]).length)
    m = len(prof)
    for k, (a, b) in enumerate(zip(R, R[1:])):
        for i in range(m):
            j = (i + 1) % m; f = bm.faces.new((a[i], a[j], b[j], b[i])); v = lambda q: (prof[q][0] * ws[k]) / 25
            for l, c in zip(f.loops, ((along[k], i), (along[k], j), (along[k + 1], j), (along[k + 1], i))): l[uv].uv = (c[0] / 25, v(c[1]))
    bm.faces.new(R[0]); bm.faces.new(R[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 60); return o


def disc(name, at, way, profile, mat, segments=24):
    """Something round that looks in a direction, with its foot at a point."""
    o = lathe(name, [(r * MM, z * MM) for r, z in profile], mat, segments, role="dynamic"); o.data.transform(Matrix.Translation(Vector(at) * MM) @ Vector((0, 0, 1)).rotation_difference(Vector(way)).to_matrix().to_4x4()); return o


def camera(tree, at, way):
    """A round window laid onto the shell like a sticker with a little thickness, and the lens in its middle."""
    x = way.orthogonal().normalized(); y = way.cross(x); out = []
    def on(r, a, up):
        p = (at + (x * math.cos(a) + y * math.sin(a)) * r + way * 25) * MM; hit, n, *_ = tree.ray_cast(p, -way); return hit + way * up * MM
    for name, rows, mat, m in (("window", ((8.7, -.4), (8.7, .15), (8.4, .32), (6.5, .34), (4.2, .34), (2, .34)), "plastic-black-gloss", 32), ("eye", ((3.5, .30), (3.4, .62), (2.9, .70), (2.4, .50), (1.4, .72)), "screen-black-gloss", 20)):
        bm = bmesh.new(); R = [[bm.verts.new(on(r, 2 * math.pi * k / m, up)) for k in range(m)] for r, up in rows]
        for a, b in zip(R, R[1:]):
            for k in range(m): bm.faces.new((a[k], a[(k + 1) % m], b[(k + 1) % m], b[k]))
        bm.faces.new(R[-1]); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 50); out.append(o)
    return out


def build():
    P = []
    # The visor: a front shell with a soft edge all around, a fine seam, and the back shell that gets narrower
    P.append(loft("front", [ring(y, w, h, r) for y, w, h, r in ((0, 72, 31, 25), (.5, 78, 36.5, 29), (2, 83.5, 41, 32), (5, 89, 45.6, 35.5), (9.5, 93, 49, 38), (15, 95.2, 50.7, 40), (21, 95.75, 51, 40.5), (23.4, 95.7, 51, 40.5), (24, 95.2, 50.5, 40))], "plastic-headset-white", front=True))
    P.append(loft("seam", [ring(y, w, h, r) for y, w, h, r in ((23.2, 94.6, 49.9, 39.6), (25.4, 94.6, 49.9, 39.6))], "plastic-headset-gray"))
    P.append(loft("shell", [ring(y, w, h, r) for y, w, h, r in ((24.6, 95.2, 50.5, 40), (25.2, 95.6, 50.9, 40.4), (34, 95, 50.6, 40), (46, 92, 49.2, 38.5), (54, 88.5, 47.6, 37), (57, 86.5, 46.3, 36), (57.8, 84, 44.5, 34.5))], "plastic-headset-white"))
    # Behind it the dark holder of the cushion, open for the nose, then the cushion itself, curved like a face
    N = 17; P.append(loft("holder", [ring(y, w, h, r, b, n) for y, w, h, r, b, n in ((56.5, 83.5, 44, 34, 0, 2), (64, 81.5, 43.5, 33, 5, 9), (76, 80, 43.5, 32, 11, N), (78, 79, 42.6, 31.5, 11, N))], "plastic-headset-gray"))
    P.append(loft("cushion", [ring(y, w, h, r, b, n) for y, w, h, r, b, n in ((76.5, 78.5, 42, 31, 11, N), (77.5, 81.5, 44.5, 33, 11.5, N), (82, 82.8, 45.6, 34, 13, N), (88, 81.8, 44.8, 33, 14.5, N), (91.5, 78, 41.5, 30.5, 15, N), (92, 73.5, 37.5, 27, 15, N - 1), (89.5, 69.8, 34.4, 24, 14.5, N - 2), (83, 68.6, 33.4, 23, 13.5, N - 3))], "fabric-mesh-black", angle=70))
    P.append(loft("well", [ring(y, w, h, r, b, n) for y, w, h, r, b, n in ((84, 68.6, 33.4, 23, 13.5, N - 3), (66, 67.5, 33, 22, 6, 9), (48, 66, 31, 20, 0, 0))], "plastic-headset-gray", back=False))
    P.append(loft("floor", [ring(48.4, 66, 31, 20), ring(48, 20, 8, 7)], "plastic-headset-gray", back=True))
    for s in (-1, 1):
        P.append(disc("lens-ring", (s * 32, 47.8, Z0 + 1), (0, 1, 0), [(27, 0), (27, 7), (26, 8.6), (24.2, 9), (23, 8.2), (22.6, 6)], "plastic-black-satin", 40)); P.append(disc("lens", (s * 32, 47.8, Z0 + 1), (0, 1, 0), [(22.8, 6.2), (19, 8.6), (12, 10.6), (6, 11.4), (0, 11.6)], "screen-black-gloss", 40))
    # Four cameras in the corners, looking outward: a black window that follows the shell, and a small lens in it
    bm = bmesh.new(); [bm.from_mesh(o.data) for o in P if o.name.startswith(('front', 'shell'))]; tree = BVHTree.FromBMesh(bm); bm.free()
    for sx in (-1, 1):
        for at, way in (((sx * 82.2, 6.2, Z0 + 32.5), (sx * .62, -.70, .36)), ((sx * 70, 4.6, Z0 - 38), (sx * .30, -.66, -.69))):
            P += camera(tree, Vector(at), Vector(way).normalized())
    P.append(disc("light", (0, .25, Z0 - 27), (0, -1, 0), [(1.1, -.6), (1.1, .32), (0, .36)], "plastic-black-gloss", 12))
    # On the sides: the button to switch it on, sockets, and below the two keys for the volume
    P.append(disc("power", (94.9, 33, Z0 - 13), (1, .05, 0), [(4.2, -1), (4.2, 1.1), (3.6, 1.6), (0, 1.5)], "plastic-headset-white", 20)); P.append(disc("jack", (-94.9, 34, Z0 - 19), (-1, .05, 0), [(3.1, -.5), (3.1, .55), (2.5, .7), (1.8, .1), (0, -.2)], "plastic-black-satin", 16))
    port = box("port", (-.0953, .0290, (Z0 - 9.5) * MM), (-.0935, .0326, (Z0 - .5) * MM), "plastic-black-satin", .0008, role="dynamic"); P.append(port)
    for x in (30, 43): P.append(box("volume", ((x - 5) * MM, .0315, (Z0 - 51.6) * MM), ((x + 5) * MM, .0365, (Z0 - 49) * MM), "plastic-headset-white", .0009, role="dynamic"))
    # The arms, which turn on the visor and have dropped a little, and the strap: around the back in two bands, and one over the top
    side = (0, 0, 1)
    for s in (-1, 1):
        P.append(disc("hinge", (s * 93.8, 41, Z0 + 5), (s, .08, 0), [(11.5, -2), (11.5, 2.8), (10.6, 3.6), (0, 3.9)], "plastic-headset-white", 32))
        P.append(band("arm", [(s * 96.6, 36, Z0 + 5.5), (s * 97.6, 52, Z0 + 4), (s * 98.4, 74, Z0 - 1), (s * 96.8, 96, Z0 - 8), (s * 93.5, 112, Z0 - 13)], [side] * 5, [17, 18, 17, 17.5, 21], 4.2, "plastic-headset-white"))
        P.append(band("slot", [(s * 95.4, 104.5, Z0 - 10.6), (s * 93.6, 113.6, Z0 - 13.4)], [side] * 2, 24, 5.6, "plastic-headset-white"))
    low = lambda s: [(s * 94, 104, Z0 - 11), (s * 90, 126, Z0 - 18), (s * 80, 152, Z0 - 27), (s * 56, 182, Z0 - 35.5)]
    P.append(band("strap-low", low(1) + [(0, 200, Z0 - 39)] + low(-1)[::-1], [side, side, (-.05, 0, 1), (-.05, -.1, 1), (0, -.15, 1), (.05, -.1, 1), (.05, 0, 1), side, side], [22, 23, 24, 24, 24, 24, 24, 23, 22], 1.9))
    up = lambda s: [(s * 86.8, 137, Z0 - 17), (s * 74, 160, Z0 - 7), (s * 46, 183, Z0 + 5)]
    P.append(band("strap-high", up(1) + [(0, 195, Z0 + 10)] + up(-1)[::-1], [side, (-.1, -.1, 1), (-.05, -.25, 1), (0, -.35, 1), (.05, -.25, 1), (.1, -.1, 1), side], [17, 21, 23, 23, 23, 21, 17], 1.9))
    X = (1, 0, 0); P.append(band("strap-top", [(0, 27, Z0 + 51.4), (0, 36, Z0 + 52.8), (0, 62, Z0 + 61), (0, 100, Z0 + 65.5), (0, 140, Z0 + 57), (0, 172, Z0 + 36), (0, 191, Z0 + 17), (0, 196.5, Z0 + 4)], [X] * 8, 25, 1.9)); P.append(band("strap-fold", [(0, 98, Z0 + 67.6), (0, 125, Z0 + 63.4), (0, 150, Z0 + 53.6), (0, 170, Z0 + 40.2)], [X] * 4, [22, 25, 25, 25], 1.8))
    P.append(box("clip", (-.0165, .026, (Z0 + 48.8) * MM), (.0165, .0405, (Z0 + 54.2) * MM), "plastic-headset-white", .0018, role="dynamic")); P.append(band("buckle", [(0, 186, Z0 + 25.4), (0, 194.6, Z0 + 14.2)], [X] * 2, 31, 4.6, "plastic-headset-white"))
    for o in P:
        if "uv0" not in o.data.uv_layers: world_uv(o)
    o = join("vr-headset", P); o.data.transform(Matrix.Translation((0, -.108, -min(v.co.z for v in o.data.vertices)))); o.data.update()
