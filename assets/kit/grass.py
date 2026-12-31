"""Small artificial plants as sold for shelves: many thin sprigs with needle leaves, or broader pointed blades, in a square white pot that curves in at the foot."""
from bathkit import *
from greens import *
from greens import _open


def pot(top=0.076, foot=0.050, high=0.070):
    rows = [(foot - 0.006, 0, 0.004), (foot - 0.001, 0.0006, 0.005), (foot, 0.003, 0.005)] + [(foot + (top - foot) * t ** 0.62, 0.003 + (high - 0.0045) * t, 0.005) for t in (0.12, 0.28, 0.5, 0.75, 1.0)]; w = 0.0032
    rows += [(top - 0.0012, high, 0.005), (top - 2 * w + 0.0012, high, 0.004), (top - 2 * w, high - 0.0015, 0.004), (top - 2 * w - 0.003, high - 0.019, 0.004)]; from greens import _open; o = _open("pot", [(rrect(a, a, r, 3), z) for a, z, r in rows], "ceramic-white-satin"); soil(rrect(top - 2 * w - 0.0025, top - 2 * w - 0.0025, 0.004, 3), high - 0.0140); return o


def sprigs(seed, n, reach, leaves, length, width, material_, center, droop=0.35, spread=1.18, cells=(0, 1, 2, 3), up=1.0):
    rnd = random.Random(seed); G = Greens(4); gold = math.radians(137.508)
    for i in range(n):
        q = (i + 0.5) / n; a = i * gold + rnd.uniform(-0.2, 0.2); tilt = spread * q ** 0.62; e = Vector((math.cos(a), math.sin(a), 0)); L = reach * rnd.uniform(0.80, 1.08) * (1 - 0.10 * q); p = Vector((0, 0, center)) + e * 0.024 * q ** 0.5; cell = rnd.choice(cells); d = (e * math.sin(tilt) + Vector((0, 0, up * math.cos(tilt)))).normalized()
        for j in range(leaves):
            t = (j + 1.0) / leaves; at = p + d * L * (0.18 + 0.72 * t) + Vector((0, 0, 0.006 * t * t)) + e * 0.006 * t * t; b = j * 2.4 + i; side = d.orthogonal().normalized(); side.rotate(Matrix.Rotation(b, 3, d)); open_ = (0.95 - 0.55 * t) * rnd.uniform(0.75, 1.2); way = (d * math.cos(open_) + side * math.sin(open_)).normalized(); top = (d - way * d.dot(way)).normalized() if open_ > 0.08 else side
            G.blade(at, way, top, length * rnd.uniform(0.75, 1.15) * (1 - 0.15 * t), width * rnd.uniform(0.85, 1.1), cell if rnd.random() < 0.7 else rnd.choice(cells), droop=droop * rnd.uniform(0.3, 1.2), ny=2 if length < 0.026 else 3, fold=0.3, shape=lambda u: 0 if u >= 1 else math.sin(math.pi * min(1, 0.18 + 0.80 * u ** 0.8)) ** 0.8)
    G.done("leaves", material_, both=True)


def rounded(top, foot, high, belly=0.0):
    """Round pot, straight or with a belly."""
    k = lambda t: foot + (top - foot) * t + belly * math.sin(math.pi * t); c = lambda a: oval(a, a, 32); rows = [(c(foot - 0.003), 0), (c(foot - 0.0005), 0.0006)] + [(c(k(t)), 0.003 + (high - 0.0045) * t) for t in (0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0)]
    rows += [(c(top - 0.0008), high), (c(top - 0.0024), high), (c(top - 0.0032), high - 0.0015), (c(top - 0.0045), high - 0.012)]; o = _open("pot", rows, "ceramic-white-satin"); soil(oval(top - 0.0040, top - 0.0040, 24), high - 0.0095); return o


def flowers(seed, places, mat_, size=0.013, petals=9):
    """Small star-shaped cloth flowers: two rings of petals. places: (x, y, z, lean outward)."""
    rnd = random.Random(seed); G = Greens(4)
    for x, y, z, lean in places:
        e = Vector((x, y, 0)); e = e.normalized() if e.length > 1e-4 else Vector((1, 0, 0)); n = (Vector((0, 0, 1)) + e * lean).normalized(); a = n.orthogonal().normalized(); b = n.cross(a)
        for ring, (m, rise, L) in enumerate(((petals, 0.35, 1.0), (petals - 2, 0.95, 0.72))):
            for i in range(m): t = 2 * math.pi * (i + ring * 0.5) / m + rnd.uniform(-0.12, 0.12); d = a * math.cos(t) + b * math.sin(t); way = d * math.cos(rise) + n * math.sin(rise); G.blade(Vector((x, y, z)) + d * 0.0008, way, n * math.cos(rise) - d * math.sin(rise), size * L * rnd.uniform(0.9, 1.1), size * 0.42, rnd.randrange(4), droop=0.5, ny=3, fold=0.25)
    G.done("flowers", mat_, both=True)
