"""Cloth box for the cube shelves: stiff panels under soft cloth, a folded band along the top edge, a round-ended handle hole in the front."""
from cubes import *


CLOTH = "fabric-canvas-white"


def build():
    w, d, h = 0.317, 0.348, 0.308; su = material_spec(CLOTH)["size_m"][0]; bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    soft = lambda a, b, s: (0.0026 * math.sin(math.pi * a) * math.sin(math.pi * min(1, b * 1.05)) + 0.0042 * noise.noise(Vector((a * 2.9, b * 2.4, s))) + 0.0018 * noise.noise(Vector((a * 7, b * 6, s))) * b) * min(1, 9 * min(a, 1 - a) + 0.15)
    # front: a grid with a slot for the hand
    slot = [(0.046 * (1 if math.cos(q) > 0 else -1) * 0.62 + 0.0165 * math.cos(q), 0.236 + 0.0125 * math.sin(q)) for q in (2 * math.pi * (k + 0.5) / 12 for k in range(12))]
    def P(x, z, y=0.0): return Vector((x, -d / 2 + 0.0040 - soft(x / w + 0.5, z / h, 1.0) + y, z))
    def face(pts, off=(0, 0)):
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.normal_update(); n = max(range(3), key=lambda i: abs(f.normal[i])); i, j = [(1, 2), (0, 2), (0, 1)][n]
        for l in f.loops: l[uv].uv = (l.vert.co[i] / su + off[0], l.vert.co[j] / su + off[1])
    X = [-w / 2 + w * i / 6 for i in range(7)]; Z = [0.0, 0.052, 0.110, 0.168, 0.205, 0.266]
    for i in range(6):
        for k in range(5):
            if k == 4 - 0 and 1 <= i <= 4: continue
            face([P(X[i], Z[k]), P(X[i + 1], Z[k]), P(X[i + 1], Z[k + 1]), P(X[i], Z[k + 1])])
    rim = [(X[i], Z[4]) for i in range(1, 6)] + [(X[i], Z[5]) for i in range(5, 0, -1)]; n = 12      # around the slot
    ring = sorted(rim, key=lambda p: math.atan2(p[1] - 0.236, p[0])); sl = sorted(slot, key=lambda p: math.atan2(p[1] - 0.236, p[0])); a = b = 0; ang = lambda p: math.atan2((p[1] - 0.236) * 1.0, p[0])
    while a < len(ring) or b < n:
        A, Bp = ring[a % len(ring)], sl[b % n]; na, nb = ring[(a + 1) % len(ring)], sl[(b + 1) % n]; ga = ang(na) + (2 * math.pi if a + 1 >= len(ring) else 0); gb = ang(nb) + (2 * math.pi if b + 1 >= n else 0)
        if (ga <= gb and a < len(ring)) or b >= n: face([P(*A), P(*na), P(*Bp)]); a += 1
        else: face([P(*A), P(*nb), P(*Bp)][::1]); b += 1
    for k in range(n): p, q = sl[k], sl[(k + 1) % n]; face([P(*p), P(*q), P(*q, 0.0035), P(*p, 0.0035)])
    # band along the top edge, doubled cloth
    T = 0.0016; zb = 0.262
    for i in range(6):
        a, b = X[i], X[i + 1]; face([P(a, zb, -T), P(b, zb, -T), P(b, h - 0.0015, -T), P(a, h - 0.0015, -T)], (0.3, 0.4)); face([P(a, zb), P(b, zb), P(b, zb, -T), P(a, zb, -T)]); face([P(a, h - 0.0015, -T), P(b, h - 0.0015, -T), P(b, h, 0.001), P(a, h, 0.001)], (0.3, 0.4)); face([P(a, h, 0.001), P(b, h, 0.001), P(b, h - 0.002, 0.0042), P(a, h - 0.002, 0.0042)], (0.3, 0.4)); face([P(b, h - 0.002, 0.0042), P(b, 0.004, 0.0042), P(a, 0.004, 0.0042), P(a, h - 0.002, 0.0042)])
    # sides and back, a little hollow or full, outside and inside
    def wall(a, b, seed):
        a, b = Vector(a), Vector(b); u = (b - a); nrm = Vector((u.y, -u.x, 0)).normalized(); m = 3; L = [0.0, 0.10, 0.21, h - 0.0015]
        q = lambda i, z, t=0.0: a + u * (i / m) + nrm * (soft(i / m, z / h, seed) - t) + Vector((0, 0, z))
        for i in range(m):
            for z0, z1 in zip(L, L[1:]): face([q(i, z0), q(i + 1, z0), q(i + 1, z1), q(i, z1)])
            face([q(i, L[-1]), q(i + 1, L[-1]), q(i + 1, L[-1], 0.0040), q(i, L[-1], 0.0040)]); face([q(i + 1, L[-1], 0.0040), q(i + 1, 0.004, 0.0040), q(i, 0.004, 0.0040), q(i, L[-1], 0.0040)])
    f = -d / 2 + 0.0040; g = d / 2 - 0.0040; wall((w / 2, f, 0), (w / 2, g, 0), 4.0); wall((w / 2, g, 0), (-w / 2, g, 0), 7.0); wall((-w / 2, g, 0), (-w / 2, f, 0), 11.0)
    face([(-w / 2 + 0.003, f + 0.003, 0.004), (w / 2 - 0.003, f + 0.003, 0.004), (w / 2 - 0.003, g - 0.003, 0.004), (-w / 2 + 0.003, g - 0.003, 0.004)])
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00005); me = bpy.data.meshes.new("box"); bm.to_mesh(me); bm.free(); o = add("box", me, CLOTH, role="dynamic"); smooth(o, 50); center([o])
