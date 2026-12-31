"""An old ringed notebook, 15 x 21 cm, lying closed: green card with a paper label, browned pages whose corners curl, 22 pairs of wire loops, and a ballpoint pen on top.
What it shows when it is open is drawn by web/src/logbook.ts. Its cover comes from web/src/paper/book.py."""
from famkit import *
W, D, T = 0.150, 0.210, 0.0150                 # the cover, and the height of the closed book
HOLES = [-0.0945 + 0.0090 * i for i in range(22)]


def curl(x, y, k):
    """How far a sheet lifts at its two loose corners, and a slow wave in all of it."""
    a = max(0, 1 - math.hypot(W / 2 - x, y + D / 2) / 0.062) ** 1.8 * 0.0105 + max(0, 1 - math.hypot(W / 2 - x, D / 2 - y) / 0.040) ** 1.8 * 0.0042
    return a * k + 0.0007 * k * math.sin(y * 34 + 1) * (x + W / 2) / W


def sheet(name, z, mat, thick, lift, inset=0.0, shift=(0, 0), nx=16, ny=22, uv=None, r=0.007):
    """One sheet or card with worn round corners at the free side. shift: it never lies exactly on the one below."""
    P, U = [], []
    for j in range(ny + 1):
        y = (j / ny - 0.5) * (D - 2 * inset); near = max(0, abs(y) - (D / 2 - inset - r)); right = W / 2 - inset - (r - math.sqrt(max(0, r * r - near * near))); left = -W / 2 + 0.0015 + inset * 0.4
        row = [(left + (right - left) * i / nx, y) for i in range(nx + 1)]; P.append([(x + shift[0], y + shift[1], z + curl(x, y, lift)) for x, y in row]); U.append([(x + W / 2, y + D / 2) for x, y in row])
    return shell(name, P, mat, thick=thick, uv=U, role="dynamic", angle=60)


def build():
    rnd = random.Random(5); P = [sheet("back", 0.0016, "paint-bike-olive", 0.0014, 0.0)]
    P.append(slab("stack", [(-0.0700, -0.1020), (0.0650, -0.1020), (0.0708, -0.0965), (0.0708, 0.0965), (0.0650, 0.1020), (-0.0700, 0.1020)], 0.0017, 0.0098, "paper-pages-old", edge=0.0004, role="dynamic"))
    for i in range(7): k = i / 6; P.append(sheet(f"page-{i}", 0.0101 + i * 0.0005, "paper-pages-old", 0.00022, 0.30 + 0.55 * k, 0.0022 + rnd.uniform(0, 0.0012), (rnd.uniform(-0.0005, 0.0010), rnd.uniform(-0.0010, 0.0010)), nx=12, ny=16))
    P.append(sheet("cover", T, "paper-log-cover", 0.0010, 1.0, nx=22, ny=30))
    x0, h = -W / 2 + 0.0075, T + 0.0010; loop = [(x0, h - 0.004), (x0 - 0.0006, h + 0.0016), (x0 - 0.0045, h + 0.0036), (x0 - 0.0100, h + 0.0012), (x0 - 0.0128, h * 0.52), (x0 - 0.0100, 0.0009), (x0 - 0.0045, 0.0006), (x0 - 0.0008, 0.0012)]      # through the hole, around the back, and in again from below
    line = smooth_line(loop, 11)
    for y in HOLES:
        for s in (-1, 1): P.append(rod("loop", [(x, y + s * 0.0014, z) for x, z in line], 0.00055, "steel-galvanized", segments=5, role="dynamic", caps=False))
        P.append(box("hole", (x0 - 0.0019, y - 0.0024, T - 0.0002), (x0 + 0.0019, y + 0.0024, T + 0.00012), "metal-black-powder", 0, role="dynamic"))
    # The pen lies across the lower half: a blue barrel, a gray cap with its clip, on the cover where it is flat
    a, b = Vector((-0.062, -0.058, T + 0.0041)), Vector((0.024, -0.036, T + 0.0041)); d = (b - a).normalized(); at = lambda t: a + d * t
    P += [rod("barrel", [at(0.0), at(0.001), at(0.082)], [0.0026, 0.0033, 0.0033], "plastic-pen-blue", segments=12, role="dynamic"), rod("cap", [at(0.080), at(0.081), at(0.136), at(0.138)], [0.0034, 0.0040, 0.0038, 0.0026], "plastic-pen-blue", segments=12, role="dynamic")]
    up = Vector((0, 0, 1)); P.append(bar("clip", [at(0.134) + up * 0.0044, at(0.130) + up * 0.0050, at(0.098) + up * 0.0046], 0.0030, 0.0010, "plastic-pen-blue", across=d.cross(up), r=0.0004, ease=0, role="dynamic", hard=False))
    fuse("log-book", P)["role"] = "dynamic"
