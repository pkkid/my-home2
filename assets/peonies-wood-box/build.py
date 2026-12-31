"""Fresh peonies in a whitewashed wooden box, after the owner's arrangement: cream, coral, and magenta double flowers, a few buds, and their own leaves."""
import math, random
import bmesh, bpy
from mathutils import Matrix, Vector, noise
from bl.common import *
from leafkit import Leaves, Stalks

CREAM, CORAL, PINK, HEART = range(4); W, D, H = 0.200, 0.165, 0.080      # HEART: the warmer cream in the middle of the white ones
rnd = random.Random(4); GOLD = math.radians(137.508)


class Petals:
    def __init__(self): self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")

    def petal(self, M, turn, open_, length, width, cell, cup, wrap, ruffle, start, nx, ny, seed, base=0.0, notch=0.02, skip=0):
        """A spoon-shaped petal of a flower whose axis is +Z of M. open_: how far it leans away from the axis halfway up. cup bends it back in toward the tip,
        wrap curls its sides in, ruffle waves the rim. skip: rows left out at the foot, where the petals around it hide it."""
        ca, sa = math.cos(turn), math.sin(turn); r, z, prev = start, base, 0.0; rows = []; off = Vector((seed * 1.31, seed * 0.77, seed * 2.1)); N = lambda x, y, k: noise.noise(Vector((x, y, k)) + off)
        lean = 0.12 * N(0.3, 0.7, 2) * 2
        for j in range(ny + 1):
            t = math.sin(j / ny * math.pi / 2) ** 1.15 if j else 0.0; an = open_ + cup * (0.5 - t); r += math.sin(an) * (t - prev) * length; z += math.cos(an) * (t - prev) * length; prev = t
            w = width / 2 * (0.30 + 0.70 * math.sin(min(1, (t / 0.72)) * math.pi / 2) ** 1.2) * math.sqrt(1 - 0.55 * max(0, (t - 0.66) / 0.34) ** 2); nr, nz = -math.cos(an), math.sin(an); row = []
            for i in range(-nx, nx + 1):
                s = math.sin(i / nx * math.pi / 2); rim = max(t ** 3, abs(s) ** 4 * t); wave = ruffle * width * rim * (1.3 * N(s * 2.4, t * 1.5, 5) + 0.5 * N(s * 3.2, t * 2.4, 9)); dent = 0.10 * width * t * N(s * 1.4, t * 1.7, 1); h = wrap * w * abs(s) ** 1.8 + wave + dent
                drop = length * t ** 2.2 * (0.26 * (1 - math.sqrt(max(0.0, 1 - s * s))) + notch * math.exp(-(s / 0.22) ** 2) + 0.02 * N(s * 1.8, 4, 7)); x = s * w * (1 - 0.16 * wrap * abs(s)) + lean * width * t * t
                R, Z = r + nr * h - math.sin(an) * drop, z + nz * h - math.cos(an) * drop; row.append((M @ Vector((R * ca - x * sa, R * sa + x * ca, Z)), ((cell + 0.5 + 0.47 * s) / 4, 0.01 + 0.98 * min(1, t * (1 - 0.2 * s * s)))))
            rows.append(row)
        rows = rows[skip:]
        for back in (0, 1):
            V = [[(self.bm.verts.new(p), uv) for p, uv in row] for row in rows]
            for a, b in zip(V, V[1:]):
                for i in range(2 * nx):
                    q = [a[i], a[i + 1], b[i + 1], b[i]]; q = q if back else q[::-1]; f = self.bm.faces.new([x[0] for x in q]); f.smooth = True
                    for l, x in zip(f.loops, q): l[self.uv].uv = x[1]

    def done(self, name, mat):
        me = bpy.data.meshes.new(name); self.bm.to_mesh(me); self.bm.free(); o = add(name, me, mat, role="dynamic"); smooth(o, 180); return o


def frame(at, axis, spin): return Matrix.Translation(at) @ Vector(axis).normalized().to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(spin, 4, "Z")


def peony(P, at, axis, size, cell, seed, full=True, blown=0.0):
    """A double flower: a bowl of broad guard petals, a ring of smaller ones, and a ball of ruffles in the middle. blown: 0 just open, 1 wide open."""
    M, R = frame(at, axis, seed * 1.1), size / 2; r = random.Random(seed); u = r.uniform; k = 0; mid = HEART if cell == CREAM else cell; fine = (4, 4) if full else (3, 3); less = (3, 3) if full else (2, 3); few = (2, 3)
    def put(n, open_, L, wide, cup, wrap, ruffle, start, res, c, base=0.0):
        nonlocal k
        for i in range(n): P.petal(M, k * GOLD, open_ + u(-0.10, 0.10), R * L * u(0.92, 1.08), R * L * wide * u(0.90, 1.10), c, cup + u(-0.1, 0.1), wrap, ruffle, R * start * u(0.8, 1.2), *res, seed * 100 + k, base=R * base, skip=1 if res is few else 0); k += 1
    put(9 if full else 4, -0.10, 0.60, 0.80, 0.95, 0.80, 0.16, 0.10, few, mid, 0.14)
    put(11 if full else 6, 0.12, 0.70, 0.75, 1.05, 0.65, 0.20, 0.05, few, mid, 0.12)
    put(13 if full else 7, 0.38, 0.80, 0.78, 1.15, 0.55, 0.20, 0.16, few, mid, 0.08)
    put(11 if full else 7, 0.72 + 0.10 * blown, 0.92, 0.86, 1.15, 0.45, 0.14, 0.22, less, cell, 0.03)
    put(8 if full else 6, 1.05 + 0.14 * blown, 1.04, 1.00, 1.10 - 0.2 * blown, 0.40, 0.09, 0.22, fine, cell)
    put(7 if full else 5, 1.34 + 0.16 * blown, 1.12, 1.08, 1.00 - 0.3 * blown, 0.34, 0.07, 0.20, fine, cell, -0.03)


def bud(P, L, at, axis, size, cell, seed):
    M = frame(at, axis, seed); A = M.to_3x3(); k = size / 0.034
    for i in range(6): P.petal(M, i * GOLD, 0.30, 0.040 * k, 0.040 * k, cell, 1.75, 0.75, 0.03, 0.003 * k, 3, 5, 700 + seed * 10 + i, notch=0.0)
    for i in range(5): a = i * 2 * math.pi / 5; L.leaf(Vector(at) + A @ Vector((0.006 * k * math.cos(a), 0.006 * k * math.sin(a), -0.003)), A @ Vector((0.62 * math.cos(a), 0.62 * math.sin(a), 0.78)), A @ Vector((-math.cos(a), -math.sin(a), 0.5)), 0.029 * k, 0.018 * k, SEPAL, 0, cells=1, nx=1, ny=5, fold=0.4, droop=-1.3, seed=i)


SEPAL = lambda t: math.sin(math.pi * min(1, t ** 0.72)) ** 0.85 if 0 < t < 1 else 0
LANCE = lambda t: math.sin(math.pi * min(1, t ** 0.78)) ** 0.95 if 0 < t < 1 else 0


def spray(L, at, out, up, size, seed):
    """Peony leaf: three long pointed leaflets on one stalk."""
    f = Vector(out).normalized(); side = f.cross(Vector(up)).normalized(); r = random.Random(seed)
    for a, k in ((0, 1.0), (0.62, 0.82), (-0.62, 0.82)): L.leaf(at, f * math.cos(a) + side * math.sin(a), up, size * k * r.uniform(0.92, 1.08), size * k * 0.34, LANCE, 0, cells=1, nx=2, ny=6, fold=0.30, droop=r.uniform(0.35, 0.8), curl=0.22, seed=seed * 3 + int(a * 10))


def build():
    t = 0.008; sides = [box("board", (-W / 2, y, 0), (W / 2, y + t, H), "wood-whitewash", bevel=0.0012) for y in (-D / 2, D / 2 - t)] + [box("board", (x, -D / 2 + t, 0.0), (x + t, D / 2 - t, H - 0.0004), "wood-whitewash", bevel=0.0012) for x in (-W / 2, W / 2 - t)]
    sides.append(box("floor", (-W / 2 + t, -D / 2 + t, 0.004), (W / 2 - t, D / 2 - t, H - 0.022), "soil-mulch", bevel=0.001)); join("box", sides)
    heads = [(0.052, -0.030, 0.286, .124, CREAM, 1, 0.5), (0.052, -0.108, 0.186, .134, CREAM, 1, 0.8), (-0.104, -0.106, 0.116, .122, CREAM, 1, 0.4), (0.152, -0.026, 0.246, .108, CORAL, 1, 0.3), (0.146, -0.078, 0.134, .100, CORAL, 1, 0.2), (-0.064, -0.100, 0.218, .120, CORAL, 1, 0.6), (-0.138, -0.012, 0.242, .104, CORAL, 1, 0.2), (-0.036, 0.058, 0.294, .110, CORAL, 0, 0.5),
             (0.004, -0.122, 0.102, .112, PINK, 1, 0.5), (0.158, -0.010, 0.186, .098, PINK, 0, 0.4), (-0.166, -0.050, 0.158, .104, PINK, 1, 0.3), (-0.034, -0.030, 0.296, .100, PINK, 1, 0.2), (0.098, 0.070, 0.210, .112, PINK, 0, 0.5), (-0.108, 0.080, 0.170, .108, CREAM, 0, 0.5), (0.018, 0.108, 0.170, .108, CORAL, 0, 0.5)]
    P, S, L = Petals(), Stalks(), Leaves(); heart = Vector((0, 0.005, 0.085)); axis = lambda p: ((Vector(p) - heart).normalized() + Vector((0, -0.18 if p[1] < 0.06 else 0.1, 0.22))).normalized(); root = lambda x, y: Vector((x * 0.35, y * 0.35, H - 0.02))
    for k, (x, y, z, size, cell, full, blown) in enumerate(heads):
        p = Vector((x, y, z)); a = axis(p); at = p - a * size * 0.30; peony(P, at, a, size, cell, k + 1, bool(full), blown); S.stalk([root(x, y), root(x, y).lerp(at, 0.5) + Vector((0, 0, 0.03)), at], 0.0024, 0.0020, sides=5, steps=4)
        for i in range(5): b = i * 2 * math.pi / 5 + k; o = a.orthogonal().normalized(); o = o * math.cos(b) + a.cross(o) * math.sin(b); L.leaf(at + o * 0.003, o * 0.9 + a * 0.45, a, size * 0.24, size * 0.13, SEPAL, 0, cells=1, nx=1, ny=3, fold=0.3, droop=-0.8, seed=k + i)
        for i in range(2): b = k * 1.9 + i * 3.0; o = a.orthogonal().normalized(); o = o * math.cos(b) + a.cross(o) * math.sin(b); spray(L, p - a * size * 0.50 + o * size * 0.10, o + a * 0.12, a, size * rnd.uniform(0.62, 0.80), k * 5 + i)
    for (x, y, z), way, size, cell, seed in (((-0.108, -0.052, 0.290), (-0.35, -0.3, 1), 0.034, CORAL, 1), ((0.112, 0.012, 0.292), (0.35, -0.1, 1), 0.030, PINK, 2), ((-0.196, -0.022, 0.214), (-1, -0.2, 0.55), 0.029, PINK, 3)):
        bud(P, L, (x, y, z), way, size, cell, seed); S.stalk([root(x, y), Vector((x * 0.6, y * 0.6, z * 0.72)), Vector((x, y, z))], 0.0021, 0.0017, sides=5, steps=5)
    for i in range(34):                                             # leaves that fill the middle
        a, h = i * GOLD, (i + 0.5) / 34; d = Vector((math.cos(a) * math.sqrt(1 - h * h), math.sin(a) * math.sqrt(1 - h * h) * 0.75, h)); q = heart + Vector((d.x * 0.125, d.y * 0.115, d.z * 0.165)) * rnd.uniform(0.60, 0.85); L.leaf(q, d + Vector((rnd.uniform(-.7, .7), rnd.uniform(-.7, .7), 0.3)), d, rnd.uniform(0.055, 0.080), rnd.uniform(0.019, 0.026), LANCE, 0, cells=1, nx=1, ny=5, fold=0.3, droop=0.5, curl=0.2, seed=200 + i)
    for i, x in enumerate((-0.070, -0.022, 0.034, 0.082)): spray(L, Vector((x, -D / 2 + 0.010, H - 0.004)), (rnd.uniform(-.5, .5), -1, 0.35), (0, 0.25, 1), rnd.uniform(0.058, 0.072), 90 + i)      # and hang over the front edge
    P.done("petals", "petal-peony"); S.done("stems", "stem-green"); L.done("leaves", "leaf-peony")
