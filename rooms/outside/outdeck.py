"""The deck behind the kitchen: composite boards, white rails with black metal balusters, the stairs down to the terrace, and the lumber that carries it all."""
from outkit import *
from outwalls import OUT, S, TRIM
from bl.house import HOUSE, ROOT, faces

BOARDS, LUMBER, IRON, STEEL = "outside-decking-brown", "lumber-treated-tan", "metal-black-powder", "metal-aluminum-satin"; W, GAP, THICK = 0.14, 0.005, 0.025
D = json.loads((ROOT / "house/yard.json").read_text())["deck"]; Z0 = D["top_z"]; RIM = 0.225                # how tall the white edge boards are
box_ = lambda P: (min(p[0] for p in P), max(p[0] for p in P), min(p[1] for p in P), max(p[1] for p in P))
X0, X1, Y0, Y1 = box_(D["main"]); L0, _, _, LY = box_(D["landing"]); (SX0, SX1), (SY0, SY1), RISERS = D["stairs"]["x"], D["stairs"]["y"], D["stairs"]["risers"]
WALL = 7.905                                                             # where boards begin, past the siding


class Level:
    """How high the paving under the deck is."""
    def __init__(self): self.t = np.concatenate([t for k in ("pavers", "concrete", "gravel") if len(t := faces(k, "outside"))]).astype(float); n = np.cross(self.t[:, 1] - self.t[:, 0], self.t[:, 2] - self.t[:, 0]); self.t = self.t[n[:, 2] > 1e-7]
    def __call__(self, x, y):
        a, b, c = self.t[:, 0], self.t[:, 1], self.t[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); u = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; v = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d; w = 1 - u - v
        ok = np.nonzero(np.minimum(np.minimum(u, v), w) > -1e-6)[0]; return max([float(u[i] * a[i, 2] + v[i] * b[i, 2] + w[i] * c[i, 2]) for i in ok] or [-2.70])


def beam(s, a, b, w, h, seed=0.0, size=(2.048, 1.022), skip="", c=0.004):
    """A piece of lumber from a to b, w wide and h tall, the grain along it. a and b are in the middle of its top edge."""
    a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; m = Vector((-d.y, d.x, 0)) if abs(d.z) < 0.9 else Vector((0, 1, 0)); m.normalize(); u = d.cross(m); u = u if abs(d.z) > 0.9 or u.z > 0 else -u
    s.block((0, -w / 2, -h), (L, w / 2, 0), lambda p: a + d * p.x + m * p.y + u * p.z, chamfer=c, size=size, at=(seed * 1.37 % 2.0, seed * 0.77 % 1.0), skip=skip)


def nook(y):
    """Left and right end of the small bay of the kitchen at a depth, with a finger of air."""
    p = HOUSE["nook"]["plan"]; r0, r1 = p[1], p[2]; l1, l0 = p[3], p[4]; t = min(max((y - r0[1]) / (r1[1] - r0[1]), 0), 1); e = 0.03; return l0[0] + (l1[0] - l0[0]) * t - e, r0[0] + (r1[0] - r0[0]) * t + e


def boards(s, dark):
    rnd = random.Random(3); end = HOUSE["nook"]["plan"][2][1] + 0.03; y = WALL; row = 0; xa, xb = X0 + W + GAP, X1 - W - GAP
    def lay(l, r, y0, y1, l1=None, r1=None, turn=False, z=Z0):
        """One board. l, r: its ends at y0, l1, r1: at y1, where it is cut at an angle."""
        l1, r1 = l if l1 is None else l1, r if r1 is None else r1; k, ju, h = rnd.randrange(4), rnd.uniform(0, 2.3), rnd.uniform(-0.0006, 0.0006)
        if turn: s.block((y0, l, z - THICK + h), (y1, r, z + h), lambda p: (p.y, p.x, p.z), chamfer=0.0035, size=(2.3893, 0.56), at=(ju, k * W - l)); return
        s.block((0, 0, z - THICK + h), (1, y1 - y0, z + h), lambda p: ((l + (l1 - l) * p.y / (y1 - y0)) * (1 - p.x) + (r + (r1 - r) * p.y / (y1 - y0)) * p.x, y0 + p.y, p.z), chamfer=0.0035, size=(2.3893 / max(r - l, 0.05), 0.56), at=(ju / max(r - l, 0.05), k * W))
    while y + W < Y1 - W - GAP + 0.01:
        l = L0 + W + GAP if y + W <= LY - W else xa; runs = [(l, xb, l, xb)] if y > end else [(l, nook(y)[0], l, nook(y + W)[0]), (nook(y)[1], xb, nook(y + W)[1], xb)]; row += 1
        for a, b, a1, b1 in runs:
            cut = (0.61, 1.83, 1.22)[row % 3]
            if a < cut - 0.3 and b > cut + 0.3 and b - a > 4.9: lay(a, cut - 0.002, y, y + W, a1); lay(cut + 0.002, b, y, y + W, None, b1)
            else: lay(a, b, y, y + W, a1, b1)
        y += W + GAP
    last = Y1 - W - GAP
    if last - y > 0.03: lay(xa, xb, y, last)                          # one narrow board before the edge
    lay(X0, X1, Y1 - W, Y1); lay(X1 - W, X1, WALL, Y1 - W - GAP, turn=True); lay(X0, X0 + W, LY + 0.0, Y1 - W - GAP, turn=True); lay(L0, L0 + W, WALL, LY - W - GAP, turn=True); lay(L0, X0 + W, LY - W, LY)
    e = 0.04; z = Z0 - THICK - 0.012; a, b = nook(9.0); A = [(X0 + e, end, X1 - e, Y1 - e), (L0 + e, WALL - 0.02, -1.001 - 0.03, end), (1.529 + 0.03, WALL - 0.02, X1 - e, end)]
    for x0, y0, x1, y1 in A: dark.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], [(0, 0), (1, 0), (1, 1), (0, 1)])      # gaps between the boards are dark and not open


def frame(wood, white, tin):
    """Joists, beams, and posts. White boards around the edge."""
    ground = Level(); top = Z0 - THICK - 0.001; deep = 0.185; end = HOUSE["nook"]["plan"][2][1] + 0.03; k = 0
    for x in np.arange(X0 + 0.06, X1 - 0.02, 0.406):
        y0 = WALL + 0.045; l, r = nook(7.0)
        if l - 0.05 < x < r + 0.05: y0 = end + 0.045
        k += 1; beam(wood, (x, y0, top), (x, Y1 - 0.04, top), 0.038, deep, k, skip="zZ" if False else "", c=0.003)
    for x in np.arange(L0 + 0.05, X0, 0.36): k += 1; beam(wood, (x, WALL + 0.045, top), (x, LY - 0.04, top), 0.038, deep, k, c=0.003)
    for a, b in (((L0 + 0.03, WALL + 0.02), (-1.05, WALL + 0.02)), ((1.58, WALL + 0.02), (X1 - 0.03, WALL + 0.02)), ((-0.33, end + 0.02), (0.86, end + 0.02))): k += 1; beam(wood, (*a, top), (*b, top), 0.038, deep + 0.03, k)      # the board on the wall
    low = top - deep; bz = 0.235
    for y, a, b in ((11.35, X0 + 0.02, X1 - 0.02), (9.4, X0 + 0.02, X1 - 0.02)):
        for o in (-0.022, 0.022): k += 1; beam(wood, (a, y + o, low), (b, y + o, low), 0.040, bz, k)
    k += 1; beam(wood, (L0 + 0.02, 8.85, low), (X0 + 0.02, 8.85, low), 0.045, 0.18, k)
    for x, y in D["posts"]:
        k += 1; g = ground(x, y); t = low - (bz if y > 9 else 0.18) + 0.001; h = 0.07; wood.block((0, -h, -h), (t - g, h, h), lambda p: (x + p.z, y + p.y, g + p.x), chamfer=0.008, size=(2.048, 1.022), at=(k * 0.61 % 2, k * 0.29 % 1), skip="xX")
        tin.block((x - h - 0.004, y - h - 0.004, g), (x + h + 0.004, y + h + 0.004, g + 0.045), chamfer=0.002, skip="z")
        for s_ in (-1, 1): tin.block((x - 0.012, y + s_ * h - (0.007 if s_ < 0 else 0), t - 0.10), (x + 0.012, y + s_ * h + (0.007 if s_ > 0 else 0), t - 0.076), chamfer=0.003)
    # braces from the outer posts to the beam
    def fascia(a, b, h=RIM):
        a, b = Vector(a), Vector(b); L = (b - a).length; d = (b - a) / L; n = Vector((d.y, -d.x)); place = lambda p: (a.x + d.x * p.x + n.x * p.y, a.y + d.y * p.x + n.y * p.y, p.z); white.block((-0.0, -0.034, top - h), (L, -0.012, top), place, chamfer=0.003, size=S)
        x = 0.06
        while x < L:
            for u in (0.045, h - 0.045): tin.block((x - 0.004, -0.0125, top - u - 0.004), (x + 0.004, -0.011, top - u + 0.004), place, chamfer=0.001, skip="y")
            x += (L - 0.12) / max(1, round((L - 0.12) / 0.8))
    for a, b in (((X1, WALL), (X1, Y1)), ((X1, Y1), (X0, Y1)), ((X0, Y1), (X0, LY)), ((X0, LY), (L0, LY)), ((L0, LY), (L0, WALL))): b = tuple(b); fascia(b, a) if False else fascia(a, b)


def stairs(s, white, wood):
    """Notched white stringers, white risers, and treads of two composite boards."""
    foot = Level()(sum((SX0, SX1)) / 2, SY1 + 0.1); rise = (Z0 - foot) / RISERS; run = (SY1 - SY0) / (RISERS - 1); rnd = random.Random(8); t = THICK
    for x0, x1 in ((SX0 - 0.002, SX0 + 0.036), ((SX0 + SX1) / 2 - 0.019, (SX0 + SX1) / 2 + 0.019), (SX1 - 0.036, SX1 + 0.002)):
        side = [];                                                    # the outline, seen from the left: steps above, a straight line below
        for i in range(1, RISERS): z = Z0 - rise * i - t; y = SY0 + run * (i - 1); side += [(y, z), (y + run, z)]
        drop = 0.30; start = (SY0, Z0 - t - 0.02); low0, low1 = (SY0, Z0 - rise - t - drop), (SY1 - drop * run / rise * 0.62, foot)
        for i in range(RISERS - 1):                                   # one tooth after the other, on one long board
            y = SY0 + run * i; z = Z0 - rise * (i + 1) - t; under = lambda q: max(foot, low0[1] + (foot - low0[1]) * (q - SY0) / (low1[0] - SY0)); P = [(y, under(y)), (y + run, under(y + run)), (y + run, z), (y, z)]
            for x, f in ((x0, 1), (x1, -1)): q = [(x, a, b) for a, b in P][::-f]; white.face(q, [(p[1] / S[0], p[2] / S[1]) for p in q], [(p[1], p[2], x * 50) for p in q])
            for (a, b), (c, d) in ((P[0], P[1]), (P[1], P[2]) if i == RISERS - 2 else (P[0], P[0])):
                if (a, b) == (c, d): continue
                q = [(x0, a, b), (x1, a, b), (x1, c, d), (x0, c, d)]; e = Vector(q[1]) - Vector(q[0]); n = e.cross(Vector(q[2]) - Vector(q[1])); want = Vector((0, 0.3, -1)) if d < z - 0.01 or i < RISERS - 2 else Vector((0, 1, 0)); q = q if n.dot(want) > 0 else q[::-1]; white.face(q, [(p[0] * 2, p[1] * 2) for p in q])
    for i in range(RISERS):
        y = SY0 + run * i; z = Z0 - rise * i
        white.block((SX0 + 0.036, y - 0.002, z - rise + 0.001), (SX1 - 0.036, y + 0.014, z - t), chamfer=0.002, size=S)
        if i == 0: continue
        for k in range(2): w = (run + 0.028 - GAP) / 2; a = y - run + 0.014 + k * (w + GAP) ; s.block((SX0 - 0.022, a, z - t), (SX1 + 0.022, a + w, z), chamfer=0.004, size=(2.3893, 0.56), at=(rnd.uniform(0, 2.3), rnd.randrange(4) * W - a))
    return foot, rise, run


def railing(white, iron, foot, rise, run):
    posts = {}
    def post(x, y, z0, z1):
        k = (round(x, 2), round(y, 2))
        if k in posts: return
        posts[k] = 1; h = 0.0525; white.block((x - h, y - h, z0), (x + h, y + h, z1), chamfer=0.004, skip="zZ", size=S)
        for a, b, c, d in ((h + 0.014, z0, z0 + 0.03, 0.005), (h + 0.012, z1, z1 + 0.018, 0.005)): white.block((x - a, y - a, b), (x + a, y + a, c), chamfer=d, size=S)
        b, t = h + 0.004, z1 + 0.018; q = [(-b, -b), (b, -b), (b, b), (-b, b)]; top = (x, y, t + 0.028)                                                                       # a flat pyramid
        for i in range(4): j = (i + 1) % 4; white.face([(x + q[i][0], y + q[i][1], t - 0.0005), (x + q[j][0], y + q[j][1], t - 0.0005), top], [(0, 0), (0.2, 0), (0.1, 0.1)])
    def rail(a, b, z0, z1, e=0.0525):
        """Between two posts. z0, z1: the height of the floor at both ends."""
        a, b = Vector(a), Vector(b); d = (b - a).normalized(); a, b = a + d * e, b - d * e; full = (b - a).length; m = Vector((-d.y, d.x)); at = lambda p: (a.x + d.x * p.x + m.x * p.y, a.y + d.y * p.x + m.y * p.y, z0 + (z1 - z0) * p.x / full + p.z)
        white.block((0, -0.034, 0.925), (full, 0.034, 0.962), at, chamfer=0.007, skip="xX", size=S); white.block((0, -0.022, 0.880), (full, 0.022, 0.926), at, chamfer=0.004, skip="xXZ", size=S); white.block((0, -0.024, 0.075), (full, 0.024, 0.125), at, chamfer=0.006, skip="xX", size=S)
        n = math.ceil(full / 0.118); w = full / n; t = 0.0095
        for i in range(1, n): x = i * w; iron.block((x - t, -t, 0.12), (x + t, t, 0.885), at, chamfer=0.0015, skip="zZ")
    H = 1.02
    for a, b in D["rails"]:
        a, b = Vector(a), Vector(b); L = (b - a).length; n = max(1, math.ceil(L / 2.0 - 0.05)); at = [a.lerp(b, i / n) for i in range(n + 1)]
        for p in at: post(p.x, p.y, Z0, Z0 + H)
        for p, q in zip(at, at[1:]): rail(p, q, Z0, Z0)
    for x in (SX0 + 0.045, SX1 - 0.045):                               # down the stairs, with a post in the middle. They stand on the treads
        y0, y1 = SY0 - 0.02, SY1 - run * 0.45; mid = SY0 + run * 5.5; z = lambda y: Z0 - rise * (1 + math.floor(max(y - SY0, 0) / run + 1e-6)) if y > SY0 else Z0; line = lambda y: Z0 + 0.06 - (y - SY0) * rise / run
        if x > SX0 + 0.1: post(x + 0.0, y0 - 0.03, Z0, Z0 + H + 0.03)
        post(x, mid, z(mid), line(mid) + H + 0.02); post(x, y1, z(y1), line(y1) + H + 0.02)
        rail((x, y0 - 0.03), (x, mid), line(y0 - 0.03), line(mid)); rail((x, mid), (x, y1), line(mid), line(y1))


def build(C):
    s, dark, wood, white, tin, iron = (Sheet() for _ in range(6)); boards(s, dark); frame(wood, white, tin); foot, rise, run = stairs(s, white, wood); rails = Sheet(); railing(rails, iron, foot, rise, run)
    s.make("deck-boards", BOARDS, density=1.2, **OUT); dark.make("deck-under", "rubber-black", role="dynamic"); wood.make("deck-lumber", LUMBER, density=0.8, **OUT); white.make("deck-edge", TRIM, **OUT); rails.make("deck-rails", TRIM, role="dynamic"); iron.make("deck-balusters", IRON, role="dynamic"); tin.make("deck-screws", STEEL, role="dynamic")
