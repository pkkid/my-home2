"""Everything hard on the ground: driveway, road, front walk, patio, pool deck, and the pool. The outlines come from house/yard.json."""
import math, random
import bpy, numpy as np
from mathutils import Vector
from bl.common import add, unroll
from bl.house import mesh_of
from outkit import Sheet
from outplan import *

ASPHALT, PAVER, CONCRETE, LINER = "asphalt-driveway", "paver-tan-rust-gray", "concrete-brushed-warm", "pool-liner-blue"
POOL = loop(PLAN["pool"]["outline"]); WATER = PLAN["pool"]["water_z"]; RIM = PLAN["pool"]["rim"]; DECK = PLAN["pool_deck"]["outline"]


def coarse(o, k):
    """Fewer texels in the light map for a large plain surface."""
    if o: unroll(o.data, [tuple(v.co * k) for v in o.data.vertices])
    return o


def asphalt():
    D = PLAN["driveway"]["outline"]; keep = [D[i] for i in (0, 1, 2, 3, 4, 5, 6, 7)] + [p for p in D if p[1] < -59]; drive = soften(D, keep); lift = lambda x, y: ground(x, y) + 0.012
    t = fill(drive, 0.8, lift); near = t[:, :, 1].mean(1) > -24; coarse(mesh_of("driveway", t[near], ASPHALT, **OUT), 0.6); mesh_of("driveway-far", t[~near], ASPHALT, role="dynamic")
    mesh_of("driveway-under", fill(D, 2.0, lambda x, y: ground(x, y) - 0.004), "ground-lawn", role="dynamic")      # grass under the curves, where they cut a corner of the measured outline
    shoulder("driveway-edge", drive, lift, lambda p: p[1] < -5.3 and p[1] > -58.5 and not (-1.75 < p[0] < 1.6 and p[1] > -6.2))
    for name, P, step in (("road", road(), 1.6), ("neighbor-drive", soften(PLAN["neighbor_drive"]["outline"], [p for p in PLAN["neighbor_drive"]["outline"] if p[1] < -59]), 1.6)):
        mesh_of(name, fill(P, step, lambda x, y: ground(x, y) + (0.010 if name == "road" else 0.006)), ASPHALT, role="dynamic")
        shoulder(f"{name}-edge", P, lambda x, y: ground(x, y) + (0.010 if name == "road" else 0.006), lambda p: abs(p[0]) < 60 and not (name == "road" and p[1] > -62 and (-1.9 < p[0] < 6.4 or 11 < p[0] < 20)) and not (name != "road" and p[1] < -59))


def road():
    """The road, and how it goes on past the drawn land on both sides."""
    P = PLAN["road"]["outline"]; low, high = [p for p in P if p[1] < -63], [p for p in P if p[1] > -63]; low.sort(); high.sort()
    return ccw([(-130, -69.5), (-80, -66.6), *low, (80, -70.5), (130, -77), (130, -70.8), (80, -64.3), *high[::-1], (-80, -60.6), (-130, -63.5)])


def shoulder(name, P, z, want, mat=ASPHALT):
    """Asphalt ends in a soft crumbled slope, not in a line."""
    P = ccw(P); s = Sheet(); rnd = random.Random(2)
    for a, b in zip(P, P[1:] + P[:1]):
        a, b = Vector(a), Vector(b)
        if not want((a + b) / 2): continue
        d = (b - a).normalized(); m = Vector((d.y, -d.x)); n = max(1, int((b - a).length / 0.3)); last = None
        for i in range(n + 1):
            p = a.lerp(b, i / n); h = z(*p); w = 0.028 + (rnd.uniform(-0.010, 0.014) if 0 < i < n else 0); now = [(*(p - m * 0.004), h + 0.0002), (*(p + m * w), h - 0.007), (*(p + m * (w + 0.02)), h - 0.045)]
            if last:
                for (p0, p1), (q0, q1) in zip(zip(last, last[1:]), zip(now, now[1:])): q = [Vector(v) for v in (p0, p1, q1, q0)]; q = q if (q[1] - q[0]).cross(q[2] - q[1]).z > 0 else q[::-1]; s.face(q, [(v.x / 2, v.y / 2) for v in q])
            last = now
    s.make(name, mat, flat=False, role="dynamic")


def pavers(name, outline, mix, seed, turn=0.0, course=(), z=lambda x, y: ground(x, y) + 0.012, unit=0.083):
    """Tumbled pavers of several sizes in no pattern. mix: shares of tan, rust, and gray. course: sides of the outline (by number) with a row laid across them. turn: degrees."""
    rnd = random.Random(seed); s = Sheet(); P = ccw(outline); G = 0.008; field = P; W = 0.21
    def uv(p0, a, kind): c, q = math.cos(a), math.sin(a); u0, v0 = rnd.uniform(0.22, 0.78) + kind, rnd.random(); return lambda x, y: ((u0 + (x - p0[0]) * c + (y - p0[1]) * q) / 3, v0 - (x - p0[0]) * q + (y - p0[1]) * c)
    kind = lambda: rnd.choices((0, 1, 2), mix)[0]; hue = lambda: kind()
    def worn(Q):                                                    # the corners of tumbled stones are knocked off
        out = []; n = len(Q)
        for i in range(n):
            a, b, c = Vector(Q[i - 1]), Vector(Q[i]), Vector(Q[(i + 1) % n]); r0, r1 = min(rnd.uniform(0.008, 0.020), (a - b).length * 0.3), min(rnd.uniform(0.008, 0.020), (c - b).length * 0.3); out += [tuple(b + (a - b).normalized() * r0), tuple(b + (c - b).normalized() * r1)]
        return out
    def lay(Q, a):
        if len(Q) < 3 or abs(area(Q)) < 9e-4: return
        m = (sum(p[0] for p in Q) / len(Q), sum(p[1] for p in Q) / len(Q)); h, tx, ty = rnd.uniform(-0.0022, 0.0022), rnd.gauss(0, 0.006), rnd.gauss(0, 0.006); Q = worn(Q) if len(Q) < 6 else Q; tile(s, Q, lambda x, y: z(x, y) + h + (x - m[0]) * tx + (y - m[1]) * ty, 0.03, 0.006, uv(m, a, hue()))
    if course:
        I = shrink(P, W); n = len(P)
        for i in course:
            a, b, c, d = Vector(P[i]), Vector(P[(i + 1) % n]), Vector(I[(i + 1) % n]), Vector(I[i]); m = max(1, round((b - a).length / 0.125))
            for k in range(m): t0, t1 = k / m, (k + 1) / m; e = G / 2 / max((b - a).length, 0.1); lay([tuple(a.lerp(b, t0 + e)), tuple(a.lerp(b, t1 - e)), tuple(d.lerp(c, t1 - e)), tuple(d.lerp(c, t0 + e))], math.atan2(b.y - a.y, b.x - a.x) + math.pi / 2)
        field = [];
        for i in range(n):                                          # only the sides with a row move inward
            a, b, c = P[i - 1], P[i], P[(i + 1) % n]; before, after = (i - 1) % n in course, i in course; e0, e1 = Vector(b) - Vector(a), Vector(c) - Vector(b); n0, n1 = Vector((-e0.y, e0.x)).normalized() * (W + G if before else 0), Vector((-e1.y, e1.x)).normalized() * (W + G if after else 0); det = e0.x * e1.y - e0.y * e1.x
            if abs(det) < 1e-3 * e0.length * e1.length: field.append(tuple(Vector(b) + (n0 if n0.length > n1.length else n1))); continue
            p, q = Vector(a) + n0, Vector(b) + n1; t = ((q.x - p.x) * e1.y - (q.y - p.y) * e1.x) / det; field.append(tuple(p + e0 * t))
    ca, sa = math.cos(math.radians(turn)), math.sin(math.radians(turn)); o = Vector(P[0]); back = [((p[0] - o.x) * ca + (p[1] - o.y) * sa, -(p[0] - o.x) * sa + (p[1] - o.y) * ca) for p in field]; x0, y0 = (min(p[k] for p in back) for k in (0, 1)); nx, ny = (int((max(p[k] for p in back) - (x0, y0)[k]) / unit) + 2 for k in (0, 1)); full = np.zeros((ny, nx), bool)
    for j in range(ny):
        for i in range(nx):
            if full[j, i]: continue
            sizes = [(2, 2), (3, 2), (2, 3), (2, 2), (3, 2), (2, 1), (1, 2), (1, 1)]; pick = sizes[:5]; rnd.shuffle(pick)
            for w, h in pick + sizes[5:]:
                if i + w <= nx + 2 and j + h <= ny + 2 and not full[j:j + h, i:i + w].any(): break
            full[j:j + h, i:i + w] = True; r = [x0 + i * unit + G / 2, y0 + j * unit + G / 2, x0 + (i + w) * unit - G / 2, y0 + (j + h) * unit - G / 2]; r = [v + rnd.uniform(-0.002, 0.002) for v in r]
            Q = [(o.x + u * ca - v * sa, o.y + u * sa + v * ca) for u, v in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))]; lay(clip(field, Q), math.radians(turn) + (math.pi / 2 if h > w else 0))
    s.make(name, PAVER, density=1.1, **OUT); mesh_of(f"{name}-joints", fill(P, 0.4, lambda x, y: z(x, y) - 0.007), "sand-joint-tan", role="dynamic")


def terrace():
    """The pool deck: slabs of brushed concrete between tooled joints, and a band that follows the pool."""
    s = Sheet(); z = lambda x, y: ground(x, y) + 0.012; gap = 0.0045; uv = lambda turn: (lambda x, y: (x / 2, y / 2) if not turn else (y / 2, x / 2)); D = ccw(soften(DECK, [p for p in DECK if p[1] < 11.8 and (p[0] < -2.2 or p[1] < 8)] + [[3.7, 11.7]], reach=0.6, step=0.12))
    A, B = offset(POOL, RIM + gap), offset(POOL, 0.86); n = len(POOL); cuts = [round(n * k / 14) for k in range(15)]
    for i, j in zip(cuts, cuts[1:]):                                # the band, cut into 14 pieces
        ring = [A[k % n] for k in range(i, j + 1)]; outer = [B[k % n] for k in range(i, j + 1)]
        for q in (ring, outer): a, b = Vector(q[0]), Vector(q[-1]); q[0], q[-1] = tuple(a.lerp(Vector(q[1]), min(1, gap / max((Vector(q[1]) - a).length, 1e-3)))), tuple(b.lerp(Vector(q[-2]), min(1, gap / max((Vector(q[-2]) - b).length, 1e-3))))
        for k in range(len(ring) - 1):                              # as small steps, so that each is convex and can be cut at the border of the deck
            q = clip(D, [ring[k], ring[k + 1], outer[k + 1], outer[k]])
            if len(q) > 2 and abs(area(q)) > 1e-5: q = ccw(q); f = flat(q); [s.face([(*q[a], z(*q[a])) for a in t], [uv(False)(*q[a]) for a in t]) for t in f]
        for line, sign in ((outer, 1), (ring, -1)):
            for a, b in zip(line, line[1:]):
                if inside(D, *a) and inside(D, *b): e = [a, b] if sign > 0 else [b, a]; s.face([(*e[0], z(*e[0]) - 0.05), (*e[1], z(*e[1]) - 0.05), (*e[1], z(*e[1])), (*e[0], z(*e[0]))], [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)])
    far = offset(POOL, 0.86 + 2 * gap); far = far if area(far) > 0 else far[::-1]                 # everything else: a grid of slabs with the pool cut out
    for x0, x1 in zip(GX, GX[1:]):
        for y0, y1 in zip(GY, GY[1:]):
            q = clip(D, [(x0 + gap, y0 + gap), (x1 - gap, y0 + gap), (x1 - gap, y1 - gap), (x0 + gap, y1 - gap)])
            if len(q) < 3 or abs(area(q)) < 0.01: continue
            hit = any(inside(far, *p) for p in q) or any(inside(q, *p) for p in far)
            if not hit: tile(s, q, z, 0.05, 0.005, uv(False)); continue
            for t in less(q, far): s.face([(*p, z(*p)) for p in t], [uv(False)(*p) for p in t])
    for a, b in zip(far, far[1:] + far[:1]):
        if inside(D, *a) and inside(D, *b): s.face([(*b, z(*b) - 0.05), (*a, z(*a) - 0.05), (*a, z(*a)), (*b, z(*b))], [(0, 0), (0.1, 0), (0.1, 0.02), (0, 0.02)])
    for a, b in zip(D, D[1:] + D[:1]): s.face([(*a, z(*a) - 0.12), (*b, z(*b) - 0.12), (*b, z(*b) - 0.001), (*a, z(*a) - 0.001)], [(0, 0), (0.2, 0), (0.2, 0.05), (0, 0.05)])
    s.make("pool-deck", CONCRETE, density=0.8, **OUT)
    hole = offset(POOL, 0.02); mesh_of("pool-deck-joints", fill(D, 0.8, lambda x, y: z(x, y) - 0.02, [hole]), "sand-joint-dark", role="dynamic"); mesh_of("pool-deck-under", fill(DECK, 0.8, lambda x, y: z(x, y) - 0.05, [hole]), "stone-river-rust", role="dynamic")


GX, GY = (-8.2, -6.1, -4.2, -2.3, -0.3, 1.7, 3.7, 5.9, 8.8), (7.9, 9.9, 11.7, 13.2, 15.4, 17.6, 19.8, 22.2)


def less(P, H):
    """Triangles of polygon P without the part inside H."""
    V = [Vector(p) for p in P] + [Vector(p) for p in H]; n, m = len(P), len(H); E = [(i, (i + 1) % n) for i in range(n)] + [(n + i, n + (i + 1) % m) for i in range(m)]; v, _, f, *_ = delaunay_2d_cdt(V, E, [], 0, 1e-6); out = []
    for t in f:
        for i in range(1, len(t) - 1):
            q = [tuple(v[t[0]]), tuple(v[t[i]]), tuple(v[t[i + 1]])]; c = tuple(sum(p[k] for p in q) / 3 for k in (0, 1))
            if abs(area(q)) > 1e-7 and inside(P, *c) and not inside(H, *c): out.append(ccw(q))
    return out


def depth(x, y):
    """How deep the water is: a level shallow end, a slope, and a level deep end."""
    d = PLAN["pool"]["deep"]; a, b = Vector(d["shallow"][:2]), Vector(d["deep"][:2]); t = (Vector((x, y)) - a).dot(b - a) / (b - a).length_squared; t = min(max((t - 0.30) / 0.52, 0), 1); return d["shallow"][2] + (d["deep"][2] - d["shallow"][2]) * t * t * (3 - 2 * t)


def pool():
    n = len(POOL); top = ground(0, 15.8) + 0.012; s = Sheet(); P = POOL if area(POOL) > 0 else POOL[::-1]; run = [0.0]
    for a, b in zip(P, P[1:] + P[:1]): run.append(run[-1] + math.dist(a, b))
    # coping: cast stones of about 0.6 m with a round nose that hangs a little over the water
    profile = [(RIM, -0.05), (RIM, -0.004), (RIM - 0.004, 0.0), (0.004, 0.004), (-0.016, 0.000), (-0.030, -0.010), (-0.036, -0.026), (-0.030, -0.042), (-0.016, -0.052), (0.02, -0.054)]; lines = [offset(P, d) for d, _ in profile]; along = [0.0]
    for (a, b), (c, d) in zip(profile, profile[1:]): along.append(along[-1] + math.hypot(c - a, d - b))
    stones = round(run[-1] / 0.61); size = n / stones; rnd = random.Random(4)
    for k in range(stones):
        i0, i1 = k * size, (k + 1) * size; at = [i0 + 0.03, *range(math.ceil(i0 + 0.2), math.floor(i1 - 0.2) + 1), i1 - 0.03]; du, dv, dz = rnd.random(), rnd.random(), rnd.uniform(-0.001, 0.001)
        def spot(j, i): a = int(math.floor(i)); f = i - a; p, q = lines[j][a % n], lines[j][(a + 1) % n]; return (p[0] + (q[0] - p[0]) * f, p[1] + (q[1] - p[1]) * f, top + profile[j][1] + dz)
        for i, i2 in zip(at, at[1:]):
            for j in range(len(profile) - 1): q = [spot(j, i2), spot(j, i), spot(j + 1, i), spot(j + 1, i2)]; r0, r1 = i * 0.12, i2 * 0.12; s.face(q, [(du + r1 / 2, dv + along[j] / 2), (du + r0 / 2, dv + along[j] / 2), (du + r0 / 2, dv + along[j + 1] / 2), (du + r1 / 2, dv + along[j + 1] / 2)], [(r1, along[j] + 300, 0), (r0, along[j] + 300, 0), (r0, along[j + 1] + 300, 0), (r1, along[j + 1] + 300, 0)] )
        for i, side in ((at[0], 1), (at[-1], -1)): q = [spot(j, i) for j in range(len(profile))]; q = q if side > 0 else q[::-1]; s.face(q, [(0.1 * p[0], 0.1 * p[2]) for p in q])
    o = s.make("pool-coping", "coping-stone-gray", flat=False, role="dynamic"); from_smooth(o, 40)
    # the shell: a white track, a printed border, and the liner down to the floor with a rounded foot
    cove = [(0.0, 0.17), (0.02, 0.09), (0.06, 0.035), (0.13, 0.008), (0.22, 0.0)]; walls = [("vinyl-white", top - 0.05, top - 0.085), ("pool-liner-border", top - 0.085, top - 0.085 - 0.23)]
    for mat, z0, z1 in walls:
        w = Sheet()
        for i in range(n): j = (i + 1) % n; w.face([(*P[i], z0), (*P[j], z0), (*P[j], z1), (*P[i], z1)], [(run[i], 1), (run[i + 1], 1), (run[i + 1], 0), (run[i], 0)])
        from_smooth(w.make(f"pool-{mat}", mat, flat=False, role="dynamic"), 60)
    w = Sheet(); rows = [offset(P, -a) for a, _ in cove]; high = top - 0.085 - 0.23; down = [0, 0.4, *[None] * len(cove)]
    def row(k, i):
        if k == 0: return (*P[i], high)
        p = rows[k - 1][i]; return (*p, WATER - depth(*P[i]) + cove[k - 1][1])
    for i in range(n):
        j = (i + 1) % n
        for k in range(len(cove)): q = [row(k, i), row(k, j), row(k + 1, j), row(k + 1, i)]; v = [q_[2] for q_ in q]; w.face(q, [(run[i] / 2, v[0] / 2), (run[i + 1] / 2, v[1] / 2), (run[i + 1] / 2, v[2] / 2 - 0.05 * k), (run[i] / 2, v[3] / 2 - 0.05 * k)])
    from_smooth(w.make("pool-wall", LINER, flat=False, role="dynamic"), 60); o = mesh_of("pool-floor", fill(rows[-1], 0.35, lambda x, y: WATER - depth(x, y)), LINER, role="dynamic"); from_smooth(o, 60)
    steps(P); fittings(P, top)
    t = fill(offset(P, -0.002), 0.16, lambda x, y: WATER); o = mesh_of("pool-water", t, "water-pool", role="glass"); o.visible_shadow = False; me = o.data; me.uv_layers.new(name="UVMap").data.foreach_set("uv", [c / 4 for l in me.loops for c in me.vertices[l.vertex_index].co[:2]]); o["both"] = False
    rip = np.random.default_rng(8); waves = [(rip.uniform(0, 6.283), 6.283 / rip.uniform(0.35, 1.5), rip.uniform(0, 6.283)) for _ in range(14)]; N = []
    for v in me.vertices: gx = sum(math.cos(a) * math.cos((v.co.x * math.cos(a) + v.co.y * math.sin(a)) * k + p) for a, k, p in waves); gy = sum(math.sin(a) * math.cos((v.co.x * math.cos(a) + v.co.y * math.sin(a)) * k + p) for a, k, p in waves); N.append(Vector((-gx * 0.011, -gy * 0.011, 1)).normalized())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.normals_split_custom_set_from_vertices(N)


def from_smooth(o, angle): o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons)); weld(o); o.data.set_sharp_from_angle(angle=math.radians(angle))


def weld(o):
    import bmesh
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4); bm.to_mesh(o.data); bm.free(); o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))


def steps(P):
    """White steps in the corner of the shallow end, each a slice of a circle."""
    c = PLAN["pool"]["steps"]["at"]; k = min(range(len(P)), key=lambda i: math.dist(P[i], c)); cx, cy = P[k]; floor = WATER - depth(cx, cy); s = Sheet(); body = offset(P, -0.012); rows = 4; high = -0.20
    for i in range(rows):
        r = 1.75 - 0.38 * i; z = floor + (WATER + high - floor) * (i + 1) / rows; ring = [(cx + r * math.cos(a), cy + r * math.sin(a)) for a in (q * math.tau / 56 for q in range(56))]; Q = clip(body, ring); tile(s, Q, lambda x, y, z=z: z, z - floor + 0.02 - (0 if i == 0 else (WATER + high - floor) * i / rows), 0.02, lambda x, y: (x, y))
    from_smooth(s.make("pool-steps", "plastic-pool-step", flat=False, role="dynamic"), 50)


def fittings(P, top):
    """Skimmer mouth and lid, returns, and drain."""
    white = []; n = len(P)
    def near(q): return min(range(n), key=lambda i: math.dist(P[i], q))
    def frame(k): a, b = Vector(P[k - 2]), Vector(P[(k + 2) % n]); t = (b - a).normalized(); return Vector(P[k]), t, Vector((-t.y, t.x))      # inward
    p, t, m = frame(near((-1.0, 14.5))); s, d = Sheet(), Sheet()
    def box(sh, u0, u1, z0, z1, o0, o1):
        q = lambda u, z, o: (*(p + t * u + m * o), z); F = [[q(u0, z0, o1), q(u1, z0, o1), q(u1, z1, o1), q(u0, z1, o1)], [q(u0, z1, o1), q(u1, z1, o1), q(u1, z1, o0), q(u0, z1, o0)], [q(u0, z0, o0), q(u1, z0, o0), q(u1, z0, o1), q(u0, z0, o1)], [q(u0, z0, o0), q(u0, z0, o1), q(u0, z1, o1), q(u0, z1, o0)], [q(u1, z0, o1), q(u1, z0, o0), q(u1, z1, o0), q(u1, z1, o1)]]
        for f in F: a, b, c = (Vector(v) for v in f[:3]); want = sum((Vector(v) for v in f), Vector()) / 4 - Vector((*(p + t * (u0 + u1) / 2 + m * (o0 + o1) / 2), (z0 + z1) / 2)); f = f if (b - a).cross(c - b).dot(want) > 0 else f[::-1]; sh.face(f, [(0, 0), (1, 0), (1, 1), (0, 1)])
    a, b = WATER - 0.09, WATER + 0.075
    for u0, u1, z0, z1 in ((-0.23, 0.23, b, b + 0.035), (-0.23, 0.23, a - 0.035, a), (-0.23, -0.195, a, b), (0.195, 0.23, a, b)): box(s, u0, u1, z0, z1, -0.01, 0.012)
    box(d, -0.195, 0.195, a, b, -0.02, 0.003)
    def disc(sh, at, up, r, h, sides=20):
        at, up = Vector(at), Vector(up).normalized(); x = up.cross(Vector((0, 0, 1)) if abs(up.z) < 0.9 else Vector((1, 0, 0))).normalized(); y = up.cross(x); R = [x * math.cos(k * math.tau / sides) + y * math.sin(k * math.tau / sides) for k in range(sides)]; sh.face([at + v * (r - 0.004) + up * h for v in R], [(0, 0)] * sides); [sh.face([at + R[i - 1] * r, at + R[i] * r, at + R[i] * (r - 0.004) + up * h, at + R[i - 1] * (r - 0.004) + up * h], [(0, 0)] * 4) for i in range(sides)]
    q = p - m * 0.62; disc(s, (*q, ground(*q) + 0.012), (0, 0, 1), 0.125, 0.006, 32)
    for at in ((3.0, 19.5), (-4.5, 17.0), (5.3, 16.4)): k = near(at); a, _, b = frame(k); disc(s, (*(a + b * 0.001), WATER - 0.32), (*b, 0), 0.045, 0.012)
    e = PLAN["pool"]["deep"]["deep"]
    for dx in (-0.35, 0.35): disc(s, (e[0] + dx, e[1], WATER - depth(e[0] + dx, e[1])), (0, 0, 1), 0.12, 0.02)
    s.make("pool-fittings", "plastic-white", flat=False, role="dynamic"); d.make("pool-skimmer-mouth", "plastic-black-dull", flat=False, role="dynamic")


def build(C):
    asphalt(); W = PLAN["walkway"]["outline"]; P = ccw(W); long = [i for i in range(len(P)) if abs(P[i][1] - P[(i + 1) % len(P)][1]) > 0.8 or P[i][1] < -5 and P[(i + 1) % len(P)][1] < -5]
    pavers("front-walk", P, (0.52, 0.40, 0.08), 5, turn=3, course=long); Q = ccw(PLAN["patio"]["outline"]); Q = [Q[0]] + Q[1:]; outer = [i for i in range(len(Q)) if min(Q[i][0], Q[(i + 1) % len(Q)][0]) > 3 and Q[i][1] + Q[(i + 1) % len(Q)][1] > 16]
    pavers("patio", Q, (0.60, 0.12, 0.28), 9, course=outer); terrace(); pool()
