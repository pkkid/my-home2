"""Bar top: one dark, thickly varnished slab. The side toward the stools (-X) keeps the tree's own edge, the other sides are sawn straight. The far end is
notched so that it passes the post at the wall: the wall face is at y = 0.766 and the side of the post at x = -0.231."""
from bl.common import *
from tablekit import *

MAT, T = "wood-slab-dark-gloss", 0.055
L, R, F, B, NX, NY = -0.28, 0.28, -0.895, 0.895, -0.2295, 0.7645


def live(y, seed, size=1.0):                               # how far the natural edge wanders
    n = lambda f, k: noise.noise(Vector((y * f, seed, k)))
    return size * (0.0075 * n(3.1, 0) + 0.0045 * n(9, 1) + 0.0022 * n(27, 2))


def build():
    ys = list(np.linspace(F, NY, 96)); r = 0.0025
    # rows of the live edge from the top down: it slopes outward, then turns under, rough like the wood below the bark
    def edge(y):
        a = live(y, 1.3); b = live(y, 7.7) * 0.7; c = 0.0025 * noise.noise(Vector((y * 60, 3, 0))); g = lambda z: 0.0016 * noise.noise(Vector((y * 22, z * 160, 5))); out = L + 0.0135
        return [(out + 0.011 + a, T), (out + 0.0085 + a, T - 0.0012), (out + 0.006 + a, T - 0.004), (out + 0.0025 + a * 0.9 + g(1), T - 0.012), (out + b * 0.8 + c + g(2), T - 0.021), (out - 0.0015 + b + c + g(3), T - 0.031), (out + 0.002 + b + g(4), T - 0.041), (out + 0.0075 + b * 1.2 + c, T - 0.049), (out + 0.014 + b, 0.0)]
    rows = [[Vector((x, y, z)) for x, z in edge(y)] for y in ys]; hi = max(-min(p.x for q in rows for p in q) + L, -1)
    for q in rows:
        for p in q: p.x = max(p.x + hi * 0 , L)
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in q] for q in rows]; m = len(V[0])
    for a, b in zip(V, V[1:]):
        for i in range(m - 1): bm.faces.new((a[i], b[i], b[i + 1], a[i + 1]))
    # sawn sides: the outline from the end of the live edge around the notch, the wall end, the kitchen side, and the window end, with eased edges
    path = [(None, NY), (NX, NY), (NX, B), (R, B), (R, F), (None, F)]
    def ring(d, z): return [(NX + d if NX else 0, NY - d, z), (NX + d, B - d, z), (R - d, B - d, z), (R - d, F + d, z)]
    lev = [(r, T), (r * 0.3, T - r * 0.3), (0, T - r), (0, r), (r * 0.3, r * 0.3), (r, 0)]
    C = []
    for d, z in lev: c = ring(d, z); C.append([bm.verts.new((c[0][0], NY - d if False else NY, z)), bm.verts.new(c[1]), bm.verts.new(c[2]), bm.verts.new(c[3])])
    for a, b in zip(C, C[1:]):
        for i in range(3): bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
    # the two short ends beside the live edge: at the notch (last row) and at the window (first row)
    n1 = [c[0] for c in C]; e1 = V[-1]; e0 = V[0]; f1 = [c[3] for c in C]
    bm.faces.new(n1 + e1[::-1]); bm.faces.new(f1[::-1] + e0)
    bm.faces.new([v[0] for v in V][::-1] + C[0][::1][::1] if False else [q[0] for q in V] + [C[0][0], C[0][1], C[0][2], C[0][3]])
    bm.faces.new([q[-1] for q in V][::-1] + [C[-1][3], C[-1][2], C[-1][1], C[-1][0]])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    uv = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            p = l.vert.co; l[uv].uv = (p.y + 0.31, p.x + 0.12) if abs(n.z) > 0.75 else ((p.y + 0.31, p.x * 0.4 + 0.12 - (T - p.z)) if abs(n.x) > 0.5 else (p.z * 0.5 + 0.2, p.x + 0.12))
    me = bpy.data.meshes.new("bar-top"); bm.to_mesh(me); bm.free(); o = add("bar-top", me, MAT); harden(o, 38)
