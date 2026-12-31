"""Half bath vanity: a white cabinet with one framed door over a drawer, and a one-piece white top with a wide rectangular basin. Back at y=0.22, the faucet stands at (0, 0.158)."""
from bl.common import *
from bathkit import *

from drain import popup
P = "paint-cabinet-white"; W, D, TOP = 0.600, 0.440, 0.840; EDGE = 0.046; CW, F, B = 0.268, -0.186, 0.219; CT = TOP - EDGE + 0.004       # half width of the cabinet, its front and back, its upper end


def top():
    n = 7; o = lambda i, r=0.010: rrect(W - 2 * i, D - 2 * i, max(r - i * 0.3, 0.003), n); cx, cy = 0.0, -0.0400; bw, bh = 0.506, 0.284; i_ = lambda ix, iy, r, dy=0.0: rrect(bw - 2 * ix, bh - 2 * iy, r, n, cx, cy + dy); z = TOP
    R = [(o(0.030), z - EDGE + 0.004), (o(0.004), z - EDGE + 0.0004), (o(0.0012), z - EDGE + 0.0012), (o(0), z - EDGE + 0.004), (o(0), z - 0.0075), (o(0.0010), z - 0.0035), (o(0.0035), z - 0.0010), (o(0.0075), z), (o(0.018), z - 0.0003)]
    R += [(i_(-0.006, -0.006, 0.026), z - 0.0004), (i_(-0.002, -0.002, 0.024), z - 0.0012), (i_(0.0008, 0.0008, 0.022), z - 0.0040), (i_(0.0030, 0.0022, 0.022), z - 0.0100), (i_(0.0150, 0.0060, 0.024), z - 0.0300), (i_(0.0340, 0.0110, 0.027), z - 0.0520), (i_(0.0580, 0.0180, 0.031), z - 0.0730), (i_(0.0830, 0.0280, 0.036), z - 0.0890), (i_(0.1100, 0.0430, 0.042), z - 0.0985), (i_(0.1450, 0.0640, 0.048), z - 0.1035)]
    R = around(R, (0, cy)); R += drained(*R[-1], (0, cy), 0.0215, z - 0.1100, 0.058)
    t = loft("top", [lay(p, q) for p, q in R], "porcelain-white", angle=60)
    if sum(p.normal.z * p.area for p in t.data.polygons if p.center.z > z - 0.002) < 0: t.data.flip_normals()
    ring = turned("overflow", [(0.0, -0.004), (0.0062, -0.004), (0.0068, 0.0012), (0.0088, 0.0016), (0.0104, 0.0008), (0.0106, -0.002)], "metal-chrome-polished", segments=24, at=(0, cy + bh / 2 - 0.0056, z - 0.0270), toward=(0, -0.985, 0.17)); hole = turned("hole", [(0, 0.0002), (0.0064, 0.0002)], "rubber-black", segments=20, at=(0, cy + bh / 2 - 0.0058, z - 0.0270), toward=(0, -0.985, 0.17)); fuse("overflow", [ring, hole], "dynamic"); popup("drain", (0, cy, z - 0.1096), "metal-black")


def build():
    b = lambda lo, hi, e=0.0012: box("part", lo, hi, P, bevel=e); X = CW; st = 0.044; z0, zd, zu = 0.052, 0.168, CT - 0.034; body = []
    for s in (-1, 1): body += [b((s * X, F + 0.0004, 0.030), (s * (X - 0.016), B, CT)), b((s * X, F, 0.030), (s * (X - st), F + 0.019, CT), 0.0010)]
    x = X - st; body += [b((-x - 0.0005, F + 0.0004, zu), (x + 0.0005, F + 0.019, CT), 0), b((-x - 0.0005, F + 0.0004, 0.030), (x + 0.0005, F + 0.019, z0), 0), b((-x - 0.0005, F + 0.0100, z0 - 0.001), (x + 0.0005, F + 0.0130, zu + 0.001), 0), b((-X + 0.002, F + 0.03, 0.0), (X - 0.002, B, 0.035), 0)]
    prof = [(0.0100, 0.0), (0.0110, 0.0015), (0.0110, 0.0280), (0.0100, 0.0310), (0.0075, 0.0330), (0.0065, 0.0350), (0.0060, 0.0385), (0.0035, 0.0425), (0.0010, 0.0450), (-0.0010, 0.0460)]; ring = lambda o, z: [(-X - o, B, z), (-X - o, F - o, z), (X + o, F - o, z), (X + o, B, z)]; foot = loft("foot", [ring(o, z) for o, z in prof], P, wrap=False, flat=True, angle=30)
    if sum(p.normal.y * p.area for p in foot.data.polygons if abs(p.normal.y) > 0.5) > 0: foot.data.flip_normals()
    harden(foot, 30); world_uv(foot); body.append(foot); k = 0.052; rim = [(0, 0, 0.0015), (0, 0.0090, 0.0015), (0.0008, 0.0104, 0.0015), (0.0022, 0.0110, 0.0015)]; g = 0.0022
    zz0, zz1 = zd + 0.006, zu - g; door = panel("door", 2 * (x - g), zz1 - zz0, rim + [(k, 0.0110, 0.0010), (k + 0.0010, 0.0100, 0.0010), (k + 0.0030, 0.0070, 0.0010), (k + 0.0050, 0.0062, 0.0010), (k + 0.0090, 0.0062, 0.0010), (k + 0.0100, 0.0042, 0.0010), (k + 0.0120, 0.0030, 0.0010)], P, at=(0, F + 0.0110, (zz0 + zz1) / 2), corner=2)
    dz0, dz1 = z0 + g, zd; drawer = panel("drawer", 2 * (x - g), dz1 - dz0, rim + [(0.010, 0.0110, 0.0010), (0.0110, 0.0098, 0.0010), (0.0130, 0.0090, 0.0010)], P, at=(0, F + 0.0110, (dz0 + dz1) / 2), corner=2); fuse("cabinet", body + [door, drawer]); K = "metal-black"
    h = [knob((-x + g + 0.027, F, 0.640), K, 1.05)]; zc = (dz0 + dz1) / 2; h.append(turned("bar", [(0, -0.0720), (0.0052, -0.0718), (0.0056, -0.0710), (0.0056, 0.0710), (0.0052, 0.0718), (0, 0.0720)], K, segments=16, at=(0, F - 0.0290, zc), toward=(1, 0, 0)))
    for s in (-1, 1): h.append(turned("stem", [(0.0044, -0.003), (0.0044, 0.030)], K, segments=12, at=(s * 0.048, F, zc), toward=(0, -1, 0)))
    fuse("handles", h, "dynamic"); top()
