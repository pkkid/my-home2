"""Driveway, road, the walk of pavers, the porch slab, stepping stones, and gravel. They follow the measured ground."""
from outkit import *
from outwalls import CONCRETE, OUT
from mathutils.geometry import tessellate_polygon
from bl.house import LAYOUT, faces, mesh_of, split

ASPHALT, PAVER, GRAVEL = "asphalt-driveway", "paver-concrete-mixed", "gravel-crushed-gray"


class Ground:
    """How high the measured ground is."""
    def __init__(self, *kinds): self.t = np.concatenate([faces(k, "outside") for k in kinds]).astype(float)
    def __call__(self, x, y):
        a, b, c = self.t[:, 0], self.t[:, 1], self.t[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); d = np.where(np.abs(d) < 1e-12, 1e-12, d)
        u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d; w = 1 - u - v; i = np.argmax(np.minimum(np.minimum(u, v), w)); p = np.clip([u[i], v[i], w[i]], 0, 1); p /= p.sum()
        return float(p[0] * a[i, 2] + p[1] * b[i, 2] + p[2] * c[i, 2])


def area(P): return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) / 2
def ccw(P): return list(P) if area(P) > 0 else list(P)[::-1]


def clip(P, Q):
    """The part of polygon P inside the convex polygon Q."""
    Q = ccw(Q)
    for a, b in zip(Q, Q[1:] + Q[:1]):
        if not P: return []
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); out = []
        for p, q in zip(P, P[1:] + P[:1]):
            s, t = side(p), side(q)
            if s >= 0: out.append(p)
            if (s > 0 > t) or (s < 0 < t): k = s / (s - t); out.append((p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k))
        P = out
    clean = []
    for p in P:
        if not clean or math.dist(p, clean[-1]) > 5e-4: clean.append(p)
    while len(clean) > 1 and math.dist(clean[0], clean[-1]) <= 5e-4: clean.pop()
    return clean


def shrink(P, d):
    """Moves every side of a polygon inward."""
    P = ccw(P); n = len(P); out = []
    for i in range(n):
        a, b, c = Vector(P[i - 1]), Vector(P[i]), Vector(P[(i + 1) % n]); u, v = (b - a).normalized(), (c - b).normalized(); m = Vector((-u.y - v.y, u.x + v.x)); q = m.dot(Vector((-u.y, u.x)))
        out.append(tuple(b + m * (d / max(q, 0.25)))) if q > 1e-6 else out.append(tuple(b))
    return out


def flat(P):
    """Triangles that fill a polygon, also one with inner corners. Corner numbers, all seen from above."""
    out = tessellate_polygon([[Vector((*p, 0)) for p in P]]); return [t if area([P[k] for k in t]) > 0 else t[::-1] for t in out]


def tile(s, P, z, thick, cut_, uv):
    """A flat stone or board with softly cut upper edges. z(x, y): the height of its top."""
    P = ccw(P); I = shrink(P, cut_)
    if len(P) < 3 or area(I) < 1e-5 or area(I) > area(P): return
    top = [(*p, z(*p)) for p in I]; rim = [(*p, z(*p) - cut_) for p in P]; low = [(*p, z(*p) - thick) for p in P]
    wide = [(*p, low[i][2]) for i, p in enumerate(shrink(P, -0.0015))]                 # the sides lie next to the top in the light map, almost without width
    up = lambda q, i: (q[0], q[1], top[i][2])
    if any((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) < -1e-7 for a, b, c in zip(I[-1:] + I, I, I[1:] + I[:1])): [s.face([top[k] for k in t], [uv(*I[k]) for k in t]) for t in flat(I)]      # a board notched around a corner
    elif len(P) <= 4: s.face(top, [uv(*p) for p in I])
    else: m = tuple(sum(c) / len(I) for c in zip(*I)); [s.face([(*m, z(*m)), top[i], top[(i + 1) % len(I)]], [uv(*m), uv(*I[i]), uv(*I[(i + 1) % len(I)])]) for i in range(len(I))]
    for i in range(len(P)): j = (i + 1) % len(P); s.face([rim[i], rim[j], top[j], top[i]], [uv(*P[i]), uv(*P[j]), uv(*I[j]), uv(*I[i])], [up(rim[i], i), up(rim[j], j), top[j], top[i]]); s.face([low[i], low[j], rim[j], rim[i]], [uv(*I[i]), uv(*I[j]), uv(*P[j]), uv(*P[i])], [(*wide[i][:2], top[i][2]), (*wide[j][:2], top[j][2]), up(rim[j], j), up(rim[i], i)])


def curve(P, step=0.03):
    """A smooth line through points."""
    P = [Vector(p) for p in P]; out = []
    for k in range(len(P) - 1):
        a, b, c, d = P[max(k - 1, 0)], P[k], P[k + 1], P[min(k + 2, len(P) - 1)]; n = max(2, int((c - b).length / step))
        for i in range(n): t = i / n; out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]


def walk():
    rnd = random.Random(5); s = Sheet(); g = Ground("stone", "mulch", "asphalt"); z = lambda x, y: g(x, y) + 0.012
    L = curve([(-0.85, -1.9), (-0.95, -2.75), (-1.65, -3.55), (-2.4, -4.2)]); R = curve([(0.55, -1.9), (0.45, -2.3), (-0.2, -3.6), (-1.2, -4.9), (-2.45, -5.45)]); E = [Vector((-2.4, -4.2)), Vector((-2.45, -5.45))]; W, G = 0.198, 0.0055
    def uv(p0, a, red):                                             # its own spot in the picture, red ones from the left half
        c, q = math.cos(a), math.sin(a); u0, v0 = rnd.uniform(0.16, 0.84) + (0 if red else 1), rnd.uniform(0, 1); return lambda x, y: ((u0 + (x - p0[0]) * c + (y - p0[1]) * q) / 2, v0 - (x - p0[0]) * q + (y - p0[1]) * c)
    a, b = Vector((-2.40, -4.10)), Vector((-2.45, -5.60)); d = (b - a).normalized(); m = Vector((-d.y, d.x)); dry = [tuple(a - d * 9), tuple(b + d * 9), tuple(b + d * 9 + m * 9), tuple(a - d * 9 + m * 9)]      # the edge of the driveway, and everything on the walk's side of it
    def soldier(line, sign):                                        # one row across the edge, wedge shaped where the edge bends
        run = [0.0]; [run.append(run[-1] + (b - a).length) for a, b in zip(line, line[1:])]; n = round(run[-1] / 0.105); at = []
        for i in range(n + 1):
            t = run[-1] * i / n; k = min(max(np.searchsorted(run, t) - 1, 0), len(line) - 2); f = (t - run[k]) / max(run[k + 1] - run[k], 1e-9); p = line[k].lerp(line[k + 1], f); q0, q1 = line[max(k - 3, 0)], line[min(k + 4, len(line) - 1)]; d = (q1 - q0).normalized(); at.append((p, Vector((-d.y, d.x)) * sign, d))
        for (p, n0, d), (q, n1, e) in zip(at, at[1:]):
            P = [p + d * G / 2, q - e * G / 2, q - e * G / 2 + n1 * W, p + d * G / 2 + n0 * W]; j = rnd.uniform(-0.0012, 0.0012); P = clip([tuple(v) for v in P], dry)
            if len(P) > 2 and abs(area(P)) > 6e-4: tile(s, P, lambda x, y, j=j: z(x, y) + j, 0.03, 0.004, uv(p, math.atan2(n0.y, n0.x), False))
        return [p + m * (W + G) for p, m, _ in at]
    li, ri = soldier(L, 1), soldier(R, -1)
    # the row along the driveway, cut to fit between the ends of the two curves
    n = round((b - a).length / 0.105); st = (b - a).length / n
    def within(p, q): e = (q - p).normalized(); o = Vector((e.y, -e.x)); o = o if o.y > 0 else -o; return [tuple(p - e * 9), tuple(p + e * 9), tuple(p + e * 9 + o * 9), tuple(p - e * 9 + o * 9)]      # the side of the right row that the walk is on
    def beyond(line):                                         # everything past the end of a curve, as a very large rectangle
        e = (line[-1] - line[-4]).normalized(); p = line[-1] + e * G; q = Vector((-e.y, e.x)); return [tuple(p - q * 9), tuple(p + q * 9), tuple(p + q * 9 + e * 9), tuple(p - q * 9 + e * 9)]
    for i in range(n):
        p = a + d * (i * st + G / 2); q = a + d * ((i + 1) * st - G / 2); part = clip(clip([tuple(v) for v in (p, q, q + m * W, p + m * W)], beyond(L)), within(ri[-6], ri[-1]))
        if len(part) > 2 and abs(area(part)) > 6e-4: tile(s, part, z, 0.03, 0.004, uv(p, math.atan2(m.y, m.x), False))
    x = lambda y: a.x + (y - a.y) * d.x / d.y + W + G; li = [p for p in li if p.x > x(p.y)]; ri = [p for p in ri if p.x > x(p.y)]; field = [tuple(p) for p in li] + [(x(li[-1].y - 0.01), li[-1].y - 0.01), (x(ri[-1].y + 0.004), ri[-1].y + 0.004)] + [tuple(p) for p in ri[::-1]]
    field = [p for i, p in enumerate(field) if i % 2 == 0 or i in (0, len(field) - 1)]; w, l = 0.1, 0.2; c = math.cos(math.pi / 4)
    for i in range(-60, 60):
        for j in range(-60, 60):                                    # herringbone: a flat one and an upright one, shifted by one step in every row
            for flat in (True, False):
                x, y = (i + 4 * j) * w + (0 if flat else 0) , i * w; r = (x, y, x + l, y + w) if flat else (x + l, y - w, x + l + w, y + w); r = (r[0] + G / 2, r[1] + G / 2, r[2] - G / 2, r[3] - G / 2)
                Q = [(-0.9 + (u - v) * c, -3.5 + (u + v) * c) for u, v in ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))]; mx, my = sum(q[0] for q in Q) / 4, sum(q[1] for q in Q) / 4
                if not (-2.6 < mx < 0.8 and -5.7 < my < -1.7): continue
                P = clip(field, Q)
                if len(P) < 3 or abs(area(P)) < 4e-4: continue
                h = rnd.uniform(-0.0012, 0.0012); tile(s, P, lambda x, y, h=h: z(x, y) + h, 0.03, 0.004, uv((mx, my), math.pi / 4 + (0 if flat else math.pi / 2), rnd.random() < 0.56))
    s.make("walk", PAVER, density=1.3, **OUT)
    bed = Sheet(); ring = [tuple(p) for p in L] + [tuple(E[1])] + [tuple(p) for p in R[::-1]]; mid = [((a.x + b.x) / 2, (a.y + b.y) / 2) for a, b in zip([L[int(i * (len(L) - 1) / 40)] for i in range(41)], [R[int(i * (len(R) - 1) / 40)] for i in range(41)])]      # sand in the joints
    LL, RR = [L[int(i * (len(L) - 1) / 40)] for i in range(41)], [R[int(i * (len(R) - 1) / 40)] for i in range(41)]; zz = lambda p: (*p, z(*p) - 0.007)
    for i in range(40):
        q = [tuple(LL[i]), tuple(LL[i + 1]), tuple(RR[i + 1]), tuple(RR[i])]; bed.face([zz(p) for p in q], [(p[0] / 2, p[1] / 2) for p in q])
    bed.make("walk-joints", ASPHALT, density=0.3, role="dynamic")


def build():
    OUTLINE, PAVED = LAYOUT["front"]["plan"]["driveway"]["outline"], LAYOUT["side-yard"]["plan"]["left"]["pavers"]["outline"]
    for k, near in (("asphalt", True),):
        t = faces("asphalt", "outside"); c = t.mean(1); drive = (np.abs(c[:, 0] + 5.6) < 5) & (c[:, 1] > -16.31); a = t[drive].copy(); a[..., 2] += 0.010; mesh_of("driveway", a, ASPHALT, atlas="outside")
    edge = Sheet(); g = Ground("asphalt"); P = [Vector(p) for p in OUTLINE]                 # the asphalt ends in a soft shoulder, not in a line
    rnd = random.Random(2)
    for a, b in zip(P, P[1:]):
        if a.y < -16 and b.y < -16 or a.y > -0.2 and b.y > -0.2: continue
        d = (b - a).normalized(); m = Vector((-d.y, d.x)); m = m if m.dot((a + b) / 2 - Vector((-5.4, (a.y + b.y) / 2))) > 0 else -m; n = max(1, int((b - a).length / 0.12)); last = None
        for i in range(n + 1):
            p = a.lerp(b, i / n); z = g(*p); w = 0.022 + rnd.uniform(-0.009, 0.012); now = [(*(p - m * 0.004), z + 0.0101), (*(p + m * w), z + 0.004), (*(p + m * (w + 0.018)), z - 0.03)]
            if last:
                for (p0, p1), (q0, q1) in zip(zip(last, last[1:]), zip(now, now[1:])): q = [Vector(v) for v in (p0, q0, q1, p1)]; q = q if (q[1] - q[0]).cross(q[2] - q[1]).z > 0 else q[::-1]; edge.face(q, [(v.x / 2, v.y / 2) for v in q])
            last = now
    edge.make("driveway-edge", ASPHALT, density=0.5, role="dynamic")          # half of it lies under the soil, which a light map would show as black dashes
    walk()
    # the porch slab, rounded at the edge, with a tooled joint across the middle
    s = Sheet(); x0, x1, y0, y1, t = -1.6, 1.55, -1.9, -0.085, -0.2
    for a, b in ((x0, -0.028), (-0.022, x1)): s.block((a, y0, -0.60), (b, y1, t), chamfer=0.006, skip="zY", size=(2, 2))
    s.block((-0.05, y0 + 0.01, -0.5), (0.0, y1, t - 0.006), skip="zY", size=(2, 2)); s.make("porch-slab", CONCRETE, density=1.3, **OUT)
    # behind the house: gravel along the living room, square stones behind the garage, both right up to the walls. In the narrow joints: soil
    x1, y0 = max(p[0] for p in PAVED), min(p[1] for p in PAVED); t = split(faces("stone", "outside"), [(0, x1)]); c = t.mean(1); back = c[:, 1] > 6; stones = back & (c[:, 0] < x1)
    mesh_of("gravel", t[back & ~stones], GRAVEL, atlas="outside"); mesh_of("stones-bed", t[stones], "soil-mulch", role="dynamic"); mesh_of("walk-bed", t[~back], "soil-mulch", role="dynamic")
    st = Sheet(); g = Ground("stone"); rnd = random.Random(9); w, pitch = 0.40, 0.41; nx, ny = round((x1 - min(p[0] for p in PAVED)) / pitch), round((max(p[1] for p in PAVED) - y0) / pitch)
    for row in range(ny):
        for k in range(nx):
            x, y = x1 - (k + 0.5) * pitch, y0 + (row + 0.5) * pitch; h = g(x, y) + 0.014 + rnd.uniform(-0.0015, 0.0015); tx, ty = (g(x + 0.2, y) - g(x - 0.2, y)) / 0.4 + rnd.uniform(-0.004, 0.004), (g(x, y + 0.2) - g(x, y - 0.2)) / 0.4 + rnd.uniform(-0.004, 0.004)
            u, v = rnd.uniform(1.0, 1.58), rnd.uniform(0, 1); jx, jy, turn = (rnd.uniform(-0.0015, 0.0015) for _ in range(3)); ca, sa = math.cos(turn * 2), math.sin(turn * 2); Q = [(x + jx + dx * ca - dy * sa, y + jy + dx * sa + dy * ca) for dx, dy in ((-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2))]
            tile(st, Q, lambda p, q, x=x, y=y, h=h, tx=tx, ty=ty: h + (p - x) * tx + (q - y) * ty, 0.05, 0.006, lambda p, q, x=x, y=y, u=u, v=v: ((u + p - x + w / 2) / 2, v + q - y))
    st.make("stepping-stones", PAVER, **OUT)
