"""Task chair: a shield-shaped back of fine see-through mesh in a black plastic frame, two ribbed supports, a molded lower shell, flip-up arms, star base."""
from bl.common import *
from chairkit import *

Z0, Z1 = 0.470, 0.965


def lerp(t, pts):
    for (a, x), (b, y) in zip(pts, pts[1:]):
        if t <= b: k = (t - a) / (b - a); k = k * k * (3 - 2 * k); return x + (y - x) * k
    return pts[-1][1]


def half(v): return lerp(v, [(0, 0.176), (0.16, 0.214), (0.46, 0.192), (0.80, 0.224), (1.0, 0.212)])
def S(u, v):
    y = 0.150 + 0.030 * max(0, 0.28 - v) / 0.28 + 0.112 * max(0, v - 0.24) ** 1.3 / 0.76 ** 1.3; return u * half(min(1, max(0, v))), y - 0.056 * u * u * (1 - 0.15 * v), Z0 + (Z1 - Z0) * v


def rim():
    """The outline of the back, with round corners at the top."""
    pts = [(1, v / 20) for v in range(1, 18)] + [(math.cos(a) * 0.14 + 0.86, 0.87 + 0.12 * math.sin(a)) for a in (math.radians(x) for x in (15, 35, 55, 75))]; pts += [(u, 0.99 + 0.012 * (1 - u * u)) for u in (0.78, 0.6, 0.4, 0.2, 0)]; return [(u, v) for u, v in pts] + [(-u, v) for u, v in pts[-2::-1]]


def build():
    p = star(R=0.302, start=54, tread=None, high=0.112, turns=(35, 110, 200, 285, 350)); R = rim()
    edge = [S(u, v) for u, v in R]; n = len(edge); mid = lambda i: 1 - abs(i - n / 2) / (n / 2)
    p.append(bar("frame", edge, [0.030 - 0.008 * mid(i) for i in range(n)], [0.020 - 0.004 * mid(i) for i in range(n)], SATIN, across=[tuple((Vector(S(u * 0.8, 0.5 + (v - 0.5) * 0.8)) - Vector(S(u, v))).normalized()) for u, v in R], r=0.008, corner=3, ease=0.003, hard=False, angle=60))
    # mesh: thin upright and level strands, close enough to look like cloth from afar
    def top(u): return 1.0 if abs(u) < 0.80 else 0.985 - 0.13 * ((abs(u) - 0.80) / 0.20) ** 2
    U = [-0.985 + 1.97 * i / 72 for i in range(73)]; V = [0.15 + 0.85 * i / 80 for i in range(81)]
    def reach(v): return 0.99 if v < 0.87 else 0.86 + 0.14 * math.sqrt(max(0, 1 - ((v - 0.87) / 0.135) ** 2))
    p.append(strands("mesh", S, [((u, 0.10), (u, top(u))) for u in U], lambda u, v: 0.0029, -0.0003, "fabric-speaker-black", 8, depth=0.0005)); p.append(strands("mesh", S, [((-reach(v), v), (reach(v), v)) for v in V], lambda u, v: 0.0029, 0.0003, "fabric-speaker-black", 8, depth=0.0005))
    # ribbed supports left and right
    for s in (-1, 1):
        cx, cv, a, b = 0.60, 0.50, 0.24, 0.185; ring = [(s * (cx + a * math.cos(q) * (1 + 0.15 * math.sin(q))), cv + b * math.sin(q)) for q in (2 * math.pi * i / 28 for i in range(28))]; pts = [Vector(S(u, v)) + Vector((0, 0.010, 0)) for u, v in ring]; p.append(rod("support-rim", pts, 0.0036, SATIN, segments=6, closed=True, caps=False))
        for i in range(1, 17):
            v = cv - b + 2 * b * i / 17; k = math.sqrt(max(0, 1 - ((v - cv) / b) ** 2)); w = a * k * (1 + 0.15 * (v - cv) / b); path = [Vector(S(s * (cx - w + 2 * w * t / 4), v + 0.012 * (t / 4 - 0.5))) + Vector((0, 0.011 + 0.003 * math.sin(math.pi * t / 4), 0)) for t in range(5)]; p.append(bar("rib", path, 0.0062, 0.0032, SATIN, across=(0, 0, 1), r=0.0012, corner=1, ease=0, hard=False, angle=60))
    # molded lower shell: high at the sides, dipping in the middle, drawn in under the seat
    rows = []
    for i in range(12):
        t = i / 11; row = []
        for j in range(33):
            u = -1 + 2 * j / 32; hi = 0.13 + 0.27 * abs(u) ** 3.2; lo = -0.12 + 0.10 * abs(u) ** 2.5; v = lo + (hi - lo) * t; k = max(0, -v); x, y, z = S(u, max(v, 0)); row.append((x * (1.035 - 0.9 * k), y + 0.014 - 0.55 * k - 0.006 * (1 - u * u) * (t < 1), Z0 + (Z1 - Z0) * v))
        rows.append(row)
    p.append(shell("lower-shell", rows, SATIN, thick=0.0075, angle=60)); p.append(bar("spine", [(0, 0.140, 0.425), (0, 0.110, 0.392), (0, 0.060, 0.378), (0, -0.02, 0.374)], [0.11, 0.10, 0.09, 0.09], 0.020, BLACK, r=0.007, corner=3, hard=False, angle=60)); p.append(box("mechanism", (-0.075, -0.105, 0.345), (0.075, 0.105, 0.388), BLACK, bevel=0.010))
    out = rounded([(-0.225, -0.270), (0.225, -0.270), (0.240, 0.02), (0.195, 0.168), (-0.195, 0.168), (-0.240, 0.02)], [0.10, 0.10, 0.10, 0.08, 0.08, 0.10], 6); fine = []
    for a, b in zip(out, out[1:] + out[:1]): m = max(1, round(math.dist(a, b) / 0.03)); fine += [(a[0] + (b[0] - a[0]) * i / m, a[1] + (b[1] - a[1]) * i / m) for i in range(m)]
    c = cushion("seat", fine, 0.405, 0.478, "fabric-mesh-black", edge=0.028, crown=0.013, bulge=0.005, rings=6, seed=5); pan = slab("pan", [(x * 0.97, y * 0.97) for x, y in fine], 0.386, 0.407, BLACK, edge=0.008, seed=1, steps=3, angle=60)
    for o in (c, pan):
        for v in o.data.vertices: f = max(0, -v.co.y - 0.14) / 0.13; v.co.z -= 0.024 * f * f
        o.data.update(); p.append(o)
    for s in (-1, 1):                                      # arms on a pivot at the frame
        q = Vector(S(s, 0.34)); p.append(place(turned("pivot", [(0, 0.036), (0.012, 0.0358), (0.0205, 0.033), (0.0225, 0.028), (0.0225, 0.004), (0.017, 0)], SATIN, segments=22), (q.x - s * 0.002, q.y + 0.004, q.z), (s, 0, 0)))
        x = q.x + s * 0.030; p.append(bar("arm", [(x, q.y + 0.014, q.z - 0.002), (x + s * 0.004, q.y - 0.05, q.z + 0.010), (x + s * 0.012, q.y - 0.13, q.z + 0.020), (x + s * 0.016, q.y - 0.24, q.z + 0.026), (x + s * 0.016, q.y - 0.315, q.z + 0.024)], [0.032, 0.036, 0.046, 0.050, 0.044], [0.026, 0.024, 0.024, 0.024, 0.020], SATIN, across=(1, 0, 0), r=0.009, corner=3, ease=0.005, hard=False, angle=60))
    p.append(rod("lever", [(0.06, -0.05, 0.366), (0.19, -0.055, 0.366), (0.245, -0.058, 0.360)], 0.0055, SATIN, segments=8)); p.append(slab("paddle", [(0.255 + 0.028 * math.cos(a), -0.058 + 0.012 * math.sin(a)) for a in (2 * math.pi * i / 16 for i in range(16))], 0.355, 0.363, SATIN, edge=0.002, seed=1))
    fuse("chair", p)
