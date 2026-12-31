"""Pieces that come in several sizes: shelf boards on brackets, desks, raised cellular shades."""
from kidkit import *


def shelf_board(name, x0, x1, y0, y1, mat, seed, t=0.020):
    """A rustic board, y1 at the wall, with a slightly uneven front edge. Underside at z=0."""
    n = max(8, round((x1 - x0) / 0.02)); rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; q = -0.0022 + 0.0030 * noise.noise(Vector((x * 11, seed * 3.1, 0))) + 0.0014 * noise.noise(Vector((x * 34, seed * 1.7, 0))); e = 0.0016 if i in (0, n) else 0; f = y0 - q
        rings.append([(x, y, z) for y, z in ((y1 - 0.0002, 0.0012 + e), (y1 - 0.0012, 0.0002 + e), (f + 0.002 + e, 0.0002 + e), (f + 0.0004 + e, 0.0020 + e), (f + e, t * 0.5), (f + 0.0008 + e, t - 0.0030 - e), (f + 0.003 + e, t - 0.0006 - e), (y1 - 0.0012, t - e), (y1 - 0.0002, t - 0.0012 - e))])
    return loft(name, rings, mat, seed=seed, angle=40)


def bracket(x, wall, reach, drop=0.098, w=0.026):
    """Black steel under the board: a flat bar bent to an L, with a small brace in the corner."""
    a = round_corners([(x, wall - 0.0024, -drop), (x, wall - 0.0024, -0.0022), (x, wall - reach, -0.0022)], 0.006, 4); parts = [bar("bracket", a, w, 0.004, "metal-black-powder", across=(1, 0, 0), r=0.0006, corner=1, ease=0.0006), bar("brace", round_corners([(x, wall - 0.0046, -0.066), (x, wall - 0.024, -0.030), (x, wall - 0.058, -0.0046)], 0.05, 4), 0.012, 0.0032, "metal-black-powder", across=(1, 0, 0), r=0.0006, corner=1, ease=0.0005)]
    for z in (-0.087, -0.074): parts += screw((x, wall - 0.0043, z), (0, -1, 0), 0.0040, "metal-black-powder")
    return parts


def shelf(W, D, seed, places):
    """Origin: under the middle of the board, so the brackets hang below z=0. The wall is at y = D/2."""
    shelf_board("board", -W / 2, W / 2, -D / 2, D / 2, "wood-walnut-warm", seed); parts = []
    for x in places: parts += bracket(x, D / 2, min(D - 0.012, 0.105))
    fuse("brackets", parts)


def desk(W, D, H, seed):
    """A bamboo top on two black steel frames whose legs lean, joined by a rail at the back."""
    T = 0.018; g = "bamboo-butcher-block"; top = board("top", (-W / 2, -D / 2, H - T), (W / 2, D / 2, H), g, "x", bevel=0.0028, seed=seed); k = "metal-black-powder"; parts = []; z1 = H - T
    for s in (-1, 1):
        x = s * (W / 2 - 0.085); foot = s * (W / 2 - 0.030)
        for y, fy in ((-D / 2 + 0.075, -D / 2 + 0.028), (D / 2 - 0.075, D / 2 - 0.028)):
            parts.append(bar("leg", [(foot, fy, 0.009), (x, y, z1 - 0.030)], 0.036, 0.022, k, across=(0, 1, 0), r=0.003, corner=2, ease=0.0008)); parts.append(turned("glide", [(0, 0), (0.011, 0), (0.0125, 0.0015), (0.0125, 0.007), (0.006, 0.008), (0.006, 0.014), (0, 0.014)], "plastic-black-matte", 14)); parts[-1].data.transform(Matrix.Translation((foot, fy, 0)))
        parts.append(box("beam", (x - 0.018, -D / 2 + 0.040, z1 - 0.032), (x + 0.018, D / 2 - 0.040, z1 - 0.012), k, 0.002)); parts.append(box("plate", (x - 0.034, -D / 2 + 0.055, z1 - 0.0125), (x + 0.034, D / 2 - 0.055, z1), k, 0.001))
    parts.append(box("rail", (-W / 2 + 0.10, D / 2 - 0.105, z1 - 0.032), (W / 2 - 0.10, D / 2 - 0.085, z1 - 0.012), k, 0.002)); parts.append(box("rail", (-W / 2 + 0.10, -D / 2 + 0.085, z1 - 0.032), (W / 2 - 0.10, -D / 2 + 0.105, z1 - 0.012), k, 0.002)); fuse("frame", parts)


def shade(W, cloth, plastic, seed=1):
    """A cellular shade pulled up: head rail, pressed pleats, bottom rail. Front at -Y."""
    z0, z1, x = 0.0190, 0.1190, W / 2; parts = []; n = 13; r = random.Random(seed); sec = [(-0.0160, z1), (-0.0190, z1 + 0.003), (-0.0190, 0.147), (-0.0170, 0.150), (0.0170, 0.150), (0.0190, 0.147), (0.0190, z1 + 0.003), (0.0160, z1)]
    q = loft("rail", [[(a, y, z) for y, z in sec] for a in (-x + 0.003, x - 0.003)], plastic, angle=40); world_uv(q); parts.append(q)
    for s in (-1, 1): parts.append(box("cap", (min(s * x, s * (x - 0.0032)), -0.0200, z1 - 0.0008), (max(s * x, s * (x - 0.0032)), 0.0200, 0.1500), plastic, 0.0010))
    cols = 15; h = (z1 - z0) / n; edge = []
    for i in range(n):
        j = 1 + 0.10 * r.uniform(-1, 1)
        for k, d in ((0.03, 0.0062), (0.16, 0.0122), (0.36, 0.0160), (0.50, 0.0167), (0.64, 0.0160), (0.84, 0.0122)): edge.append((i + k, d * j if k in (0.36, 0.5, 0.64) else d))
    rows = [[(-x + 0.004 + (W - 0.008) * c / (cols - 1), -d - 0.0012 * noise.noise(Vector((c * 0.9, int(k) * 3.1, seed))) * (d > 0.01), z0 + h * k + 0.0011 * noise.noise(Vector((c * 0.5, int(k) * 0.4, seed + 5)))) for c in range(cols)] for k, d in edge]
    ring = lambda c: [p[c] for p in rows] + [(p[c][0], -p[c][1], p[c][2]) for p in rows[::-1]]; o = loft("pleats", [ring(c) for c in range(cols)], cloth, angle=50, hard=False); world_uv(o); parts.append(o)
    sec = [(-0.0135, 0.0), (-0.0170, 0.003), (-0.0170, 0.0165), (-0.0145, 0.0195), (0.0145, 0.0195), (0.0170, 0.0165), (0.0170, 0.003), (0.0135, 0.0)]; q = loft("bottom", [[(a, y, z) for y, z in sec] for a in (-x + 0.0036, x - 0.0036)], plastic, angle=40); world_uv(q); parts.append(q)
    parts.append(box("grip", (-0.045, -0.0205, 0.004), (0.045, -0.0165, 0.0075), plastic, 0.0014)); fuse("shade", parts)


def book(w, h, t, cover, band, at, turn=0.0, hard=True):
    """A book without a title, standing: spine to the front (-Y), w deep, h high, t thick. Two bands on the spine. at: a Matrix."""
    c = 0.0022 if hard else 0.0006; e = 0.0030 if hard else 0.0004; parts = [box("cover", (s * t / 2 - (c if s > 0 else 0), -w / 2 + 0.004, 0), (s * t / 2 + (c if s < 0 else 0), w / 2, h), cover, 0.0005) for s in (-1, 1)]
    n = 9; A = np.linspace(-1, 1, n); out = [(t / 2 * a, -w / 2 + 0.0052 - (0.0050 if hard else 0.0012) * (1 - a * a)) for a in A]; inn = [(x * (1 - 2 * c / t), y + c) for x, y in out][::-1]; parts.append(extrude("spine", out + inn, h, cover, "z", 0.0)); parts[-1].data.update()
    parts.append(box("pages", (-t / 2 + c, -w / 2 + 0.0045, e), (t / 2 - c, w / 2 - e - 0.0005, h - e), "paper-pages", 0))
    for z0, z1 in ((0.10 * h, 0.115 * h), (0.84 * h, 0.90 * h)): q = [(x * 1.004, y - 0.00025) for x, y in out]; parts.append(sheet("band", [[(x, y, z) for x, y in q] for z in (z0, z1)], band, thick=0.0002))
    for o in parts: o.data.transform(at @ o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
    return parts
