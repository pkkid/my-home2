"""The deck as it is today: composite boards with gaps, white edge boards and railing, and the black metal gazebo."""
from outkit import *
from outground import Ground, area, clip, flat, tile
from outwalls import OUT, TRIM
from bl.house import LAYOUT, ROOT, mesh_of

BOARDS, BLACK, STEEL = "decking-composite-gray", "metal-black-powder", "metal-aluminum-satin"; W, GAP, THICK = 0.14, 0.005, 0.025


def boards():
    s = Sheet(); rnd = random.Random(3); D = LAYOUT["deck"]["plan"]
    def lay(P, z, angle, start, along=None):
        """Fills a convex or bent area with boards that run at an angle. start: where the first board lies across them."""
        c, q = math.cos(angle), math.sin(angle); to = lambda p: (p[0] * c + p[1] * q, -p[0] * q + p[1] * c); fro = lambda u, v: (u * c - v * q, u * q + v * c); V = [to(p) for p in P]; k = math.floor((min(v for _, v in V) - start) / (W + GAP)); u0, u1 = min(u for u, _ in V) - 1, max(u for u, _ in V) + 1
        while start + k * (W + GAP) < max(v for _, v in V):
            v0 = start + k * (W + GAP); Q = [fro(u0, v0), fro(u1, v0), fro(u1, v0 + W), fro(u0, v0 + W)]; k += 1; part = clip(list(P), Q)
            if len(part) < 3 or abs(area(part)) < 0.0004: continue
            one(part, z, c, q, v0)
    def one(part, z, c, q, v0):
        row, ju, h = rnd.randrange(4), rnd.uniform(0, 2.3), rnd.uniform(-0.0007, 0.0007); f = rnd.choice((-1, 1)); tile(s, part, lambda x, y: z + h, THICK, 0.0035, lambda x, y: ((ju + f * (x * c + y * q)) / 2.389, (row * W + min(max(-x * q + y * c - v0, 0.001), W - 0.001)) / 0.56))
    rect = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]; x0, y0, x1, y1 = 1.23, 10.572, 5.9, 14.9; g = GAP
    lay(rect(x0 + W + g, y0 + 0.40 + g, x1 - W - g, y1 - W - g), 0.0, 0, y0 + 0.40 + g)      # boards from left to right
    lay(rect(x0 + W + g, y0, x1 - W - g, y0 + 0.40), 0.0, math.pi / 2, -(x1 - W - g))              # short ones along the house
    one([(x0, y0), (x0 + W, y0), (x0 + W, y1 - W), (x0, y1)], 0.0, 0, 1, -(x0 + W)); one([(x1 - W, y0), (x1, y0), (x1, y1), (x1 - W, y1 - W)], 0.0, 0, 1, -x1); one([(x0, y1), (x0 + W, y1 - W), (x1 - W, y1 - W), (x1, y1)], 0.0, 1, 0, y1 - W)
    # the lower part at the side: a border board along its outer edge, and inside it only boards that run front to back (owner)
    z = -0.035; e = [(9.427, 7.25), *[tuple(p) for p in D["side"]["outline"][3:8]], (5.905, 14.9)]
    def border(line):
        n = len(line); In, inside = [], []
        for i in range(n):
            a = Vector(line[i - 1]) if i else None; b = Vector(line[i]); c = Vector(line[i + 1]) if i < n - 1 else None; u = (b - a).normalized() if a else None; v = (c - b).normalized() if c else None; m = [Vector((-d.y, d.x)) for d in (u, v) if d]; t = sum(m, Vector((0, 0))); t = t / t.dot(m[0]); In.append(b + t * W); inside.append(tuple(b + t * (W + g)))
        for i in range(n - 1): d = (Vector(line[i + 1]) - Vector(line[i])).normalized(); a, b = Vector(line[i]), Vector(line[i + 1]); k0, k1 = (0 if i == 0 else g / 2), (0 if i == n - 2 else g / 2); v0 = min(-p.x * d.y + p.y * d.x for p in (a, In[i])); one([tuple(p) for p in (a + d * k0, b - d * k1, In[i + 1] - d * k1, In[i] + d * k0)], z, d.x, d.y, v0)
        return inside
    # The outer end is a whole number of boards wide, so whole ones lie there and along the end of the angle. Only the one at the main deck is ripped.
    lay([*border(e), (5.905, 10.565), (6.765, 10.565), (6.765, 7.232), (9.427, 7.232)], z, math.pi / 2, -(e[1][0] - W - g))
    s.make("deck-boards", BOARDS, density=1.2, **OUT)

    # white boards around the edge, with two screws at every 0.6 m
    f = Sheet(); tin = Sheet(); conc = Sheet(); ground = Ground("lawn", "mulch")
    def fascia(a, b, z):
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; n = Vector((d.y, -d.x)); place = lambda p: (a.x + d.x * p.x + n.x * p.y, a.y + d.y * p.x + n.y * p.y, p.z); f.block((0.0, -0.036, z - THICK - 0.19), (L, -0.014, z - THICK - 0.001), place, chamfer=0.003, size=(0.512, 0.512)); f.block((0.0, -0.075, z - THICK - 0.18), (L, -0.037, z - THICK - 0.002), place, size=(0.512, 0.512), skip="xXY")
        x = 0.05
        while x < L:
            for u in (0.045, 0.145): tin.block((x - 0.004, -0.0142, z - THICK - u - 0.004), (x + 0.004, -0.0125, z - THICK - u + 0.004), place, chamfer=0.0012, skip="y")
            x += (L - 0.1) / max(1, round((L - 0.1) / 0.6))
        for i in range(max(2, round(L / 1.9) + 1)):                 # concrete piers, set back a little
            t = 0.35 + (L - 0.7) * i / max(1, round(L / 1.9)); p = a + d * t - n * 0.19; h = ground(p.x, p.y); conc.block((p.x - 0.13, p.y - 0.13, h - 0.1), (p.x + 0.13, p.y + 0.13, z - THICK - 0.19), chamfer=0.008, skip="z", size=(2, 2))
    fascia((x0, y1), (x0, y0), 0.0); fascia((x1, y1), (x0, y1), 0.0)
    for a, b in zip(e, e[1:]): fascia(a, b, z)
    # the lip between the two parts, and joists below so that gaps are dark and not open
    f.block((x1 - 0.03, y0, z), (x1 - 0.004, y1 - 0.02, -THICK - 0.0005), size=(0.512, 0.512), skip="zZx")
    dark = Sheet()
    def under(P, h): [dark.face([(*P[k], h) for k in t], [P[k] for k in t]) for t in flat(P)]
    under(rect(x0 + 0.04, y0 - 0.02, x1 - 0.03, y1 - 0.04), -THICK - 0.012); under([(5.88, 14.86), (5.88, 10.55), (6.75, 10.55), (6.75, 7.22), (9.41, 7.22), (9.41, 7.29), (10.425, 7.29), (10.425, 10.61), (8.72, 10.61), (7.96, 12.19), (7.96, 14.86)], z - THICK - 0.012)
    dark.make("deck-under", "rubber-black", role="dynamic"); mesh_of("deck-soil", np.load(ROOT / "build/blockout/yard.npz")["under"], "soil-mulch", role="dynamic"); f.make("deck-edge", TRIM, **OUT); tin.make("deck-screws", STEEL, role="dynamic"); conc.make("deck-piers", "concrete-slab-gray", role="dynamic")


def railing():
    s = Sheet(); S = (0.512, 0.512); posts = {}; joint = Sheet()
    def post(x, y):
        k = (round(x, 2), round(y, 2))
        if k in posts: return
        posts[k] = 1; h = 0.065; s.block((x - h, y - h, 0.0), (x + h, y + h, 1.045), chamfer=0.004, skip="zZ", size=S)
        for a, b, c, d in ((h + 0.017, 0.0, 0.022, 0.004), (h + 0.010, 0.022, 0.034, 0.005), (h + 0.010, 1.030, 1.045, 0.003), (h + 0.020, 1.045, 1.063, 0.005)): s.block((x - a, y - a, b), (x + a, y + a, c), chamfer=d, skip="", size=S)
        b, t = h + 0.014, 1.080; q = [(-b, -b), (b, -b), (b, b), (-b, b)]; i_ = [(-0.02, -0.02), (0.02, -0.02), (0.02, 0.02), (-0.02, 0.02)]                      # a very flat pyramid on top
        for i in range(4): j = (i + 1) % 4; s.face([(x + q[i][0], y + q[i][1], 1.0625), (x + q[j][0], y + q[j][1], 1.0625), (x + i_[j][0], y + i_[j][1], t), (x + i_[i][0], y + i_[i][1], t)], [(0, 0), (0.3, 0), (0.2, 0.15), (0.1, 0.15)])
        s.face([(x + a, y + b_, t) for a, b_ in i_], [(0, 0), (0.1, 0), (0.1, 0.1), (0, 0.1)])
    for r in LAYOUT["deck"]["railing"]["runs"]:
        a, b = Vector(r["from"]), Vector(r["to"]); L = (b - a).length; n = max(1, round(L / 1.8)); d = (b - a) / L; m = Vector((-d.y, d.x))
        for i in range(n + 1): post(*(a + d * L * i / n))
        for i in range(n):
            p = a + d * (L * i / n + 0.065); w = L / n - 0.13; place = lambda q: (p.x + d.x * q.x + m.x * q.y, p.y + d.y * q.x + m.y * q.y, q.z)
            s.block((0, -0.045, 0.972), (w, 0.045, 1.0), place, chamfer=0.009, skip="xX", size=S); s.block((0, -0.028, 0.915), (w, 0.028, 0.973), place, chamfer=0.003, skip="xXZ", size=S); s.block((0, -0.026, 0.09), (w, 0.026, 0.15), place, chamfer=0.006, skip="xX", size=S); s.block((w / 2 - 0.02, -0.02, 0.0), (w / 2 + 0.02, 0.02, 0.092), place, chamfer=0.003, skip="zZ", size=S)
            c = round((w + 0.035) / 0.135); g = (w - (c - 1) * 0.035) / c
            for k in range(c - 1): x = g + k * (0.035 + g); s.block((x, -0.0175, 0.148), (x + 0.035, 0.0175, 0.917), place, chamfer=0.003, skip="zZ", size=S)
    s.make("railing", TRIM, role="dynamic")


def gazebo():
    G = LAYOUT["deck"]["gazebo"]; s, tin = Sheet(), Sheet(); S = (0.25, 0.25); posts = [Vector(p) for p in G["posts"]]; ez, pz = G["roof"]["eave_z"], G["roof"]["peak_z"]; c0 = sum(posts, Vector((0, 0))) / 4
    def bar(a, b, w, h, up=(0, 0, 1), sheet=s, c=0.003, lift=0.0, skip=""):
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; m = Vector(up).cross(d).normalized(); u = d.cross(m); sheet.block((0, -w / 2, -h / 2 + lift), (L, w / 2, h / 2 + lift), lambda p: a + d * p.x + m * p.y + u * p.z, chamfer=c, size=S, skip=skip)
    top = ez + 0.01; beam = top - 0.07
    for p in posts:
        h = 0.045; s.block((p.x - h + 0.004, p.y - h + 0.004, 0.0), (p.x + h - 0.004, p.y + h - 0.004, top - 0.13), size=S, skip="zZ")
        for i in (-1, 1):                                            # pressed ribs on every side, thicker at the corners
            for a, w in ((-1, 0.018), (0, 0.022), (1, 0.018)):
                x = a * (h - w / 2) if a else 0
                s.block((p.x + x - w / 2, min(p.y + i * h, p.y + i * (h - 0.005)), 0.0), (p.x + x + w / 2, max(p.y + i * h, p.y + i * (h - 0.005)), top - 0.13), chamfer=0.0018, skip="zZ" + ("y" if i > 0 else "Y"), size=S); s.block((min(p.x + i * h, p.x + i * (h - 0.005)), p.y + x - w / 2, 0.0), (max(p.x + i * h, p.x + i * (h - 0.005)), p.y + x + w / 2, top - 0.13), chamfer=0.0018, skip="zZ" + ("x" if i > 0 else "X"), size=S)
        s.block((p.x - 0.09, p.y - 0.09, 0.0), (p.x + 0.09, p.y + 0.09, 0.007), chamfer=0.003, skip="z", size=S); s.block((p.x - 0.054, p.y - 0.054, 0.007), (p.x + 0.054, p.y + 0.054, 0.05), chamfer=0.003, skip="z", size=S)
        for a in (-1, 1):
            for b in (-1, 1): x, y = p.x + a * 0.072, p.y + b * 0.072; tin.block((x - 0.009, y - 0.009, 0.007), (x + 0.009, y + 0.009, 0.0095), chamfer=0.001, skip="z"); tin.block((x - 0.0055, y - 0.0055, 0.0095), (x + 0.0055, y + 0.0055, 0.016), chamfer=0.002, skip="z")
        for q in posts:                                              # two braces on every post
            d = q - p
            if d.length < 0.1 or d.length > 3.6 or min(abs(d.x), abs(d.y)) > 1.0: continue
            d.normalize(); a = p + d * 0.045; b = p + d * 0.60; bar((*a, 1.42), (*b, beam - 0.055), 0.036, 0.055); n = Vector((-d.y, d.x))
            for e, z in ((a + d * 0.018, 1.445), (b - d * 0.035, beam - 0.095)):
                for i in (-1, 1): o = e + n * i * 0.019; bar((*(e + n * i * 0.017), z), (*(e + n * i * 0.024), z), 0.012, 0.012, up=(0, 0, 1), sheet=tin, c=0.002)
    order = [posts[0], posts[2], posts[3], posts[1]]
    for a, b in zip(order, order[1:] + order[:1]): d = (b - a).normalized(); bar((*(a - d * 0.05), beam), (*(b + d * 0.05), beam), 0.05, 0.12)
    # the roof: long ribs along the eaves on four slopes, a cover on every corner line, bright strips where the panels meet
    out = [Vector(p) for p in G["roof"]["outline"]]; c = sum(out, Vector((0, 0))) / 4
    def hip(ring, z0, k, z1, ribs, eave, close=False):
        inner = [c + (p - c) * k for p in ring]
        for i in range(4):
            j = (i + 1) % 4; a, b, e, f = (Vector((*ring[i], z0)), Vector((*ring[j], z0)), Vector((*inner[j], z1)), Vector((*inner[i], z1))); n = (b - a).cross(e - b).normalized(); L = ((a + b) / 2 - (e + f) / 2).length; m = max(2, round(L / ribs)); r = 0.007; prof = []
            for q in range(m): t = q / m; w = ribs / L; prof += [(t, r), (t + 0.30 * w, r), (t + 0.36 * w, 0.0), (min(t + 0.94 * w, 1), 0.0)]
            prof.append((1.0, 0.0 if not close else r)); at = lambda t, side, o: ((a.lerp(f, t) if side == 0 else b.lerp(e, t)) + n * o); half = (b - a).length
            for (t0, o0), (t1, o1) in zip(prof, prof[1:]):
                if t1 - t0 < 1e-6: continue
                q = [at(t0, 0, o0), at(t0, 1, o0), at(t1, 1, o1), at(t1, 0, o1)]; uv = [(0, t0 * L * 4), (half * 4, t0 * L * 4), (half * 4, t1 * L * 4), (0, t1 * L * 4)]; s.face(q, uv); s.face([v - n * 0.0015 for v in q[::-1]], uv[::-1])
            bar(at(0.0, 0, 0.012), at(1.0, 0, 0.012), 0.055, 0.012, up=n); bar(at(0.02, 0, -0.030), at(1.0, 0, -0.030), 0.040, 0.045, up=n, skip="xX")
            P = 2 if half > 3.5 and eave else 1
            for g in range(1, P + 1):
                t = g / (P + 1); u0, u1 = a.lerp(b, t), f.lerp(e, t)
                if eave: bar(u0 + n * 0.0105, u1 + n * 0.0105, 0.045, 0.004, up=n, sheet=tin, c=0.001); bar(u0 - n * 0.028 + (u1 - u0) * 0.03, u1 - n * 0.028, 0.030, 0.040, up=n)
            h = 0.075 if eave else 0.045; bar(a + Vector((0, 0, 0.012 - h / 2)), b + Vector((0, 0, 0.012 - h / 2)), 0.030, h, up=(0, 0, 1))
        return inner
    inner = hip(out, ez, 0.30, 2.545, 0.118, True)
    ring = [Vector((*p, 2.53)) for p in inner]
    for a, b in zip(ring, ring[1:] + ring[:1]): bar(a, b, 0.035, 0.05)
    up = [Vector((c.x + sx * 0.80, c.y + sy * 0.62)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; hip(up, 2.60, 0.10, pz, 0.11, False, True)
    for a, b in zip(inner, [Vector((c.x + sx * 0.52, c.y + sy * 0.42)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]): bar((*a, 2.54), (*b, 2.69), 0.025, 0.025)
    k = [c + (p - c) * 0.13 for p in up]; s.block((k[0].x, k[0].y, pz - 0.012), (k[2].x, k[2].y, pz + 0.012), chamfer=0.004, skip="", size=S)
    s.make("gazebo", BLACK, role="dynamic"); tin.make("gazebo-strips", STEEL, role="dynamic")


def build(): boards(); railing(); gazebo()
