"""Dark wood rail with a small bead along its lower edge and five black double hooks. Back at y=0.02, z=0 is the lower edge of the rail."""
from bl.common import *
from bathkit import *

M, I = "wood-shelf-walnut-dark", "metal-black"; B = 0.020


def hook(x):
    plate = stack("plate", [([(x + a, 0.030 + b) for a, b in oval(w, h, 24, p=2.6)], t) for w, h, t in ((0.0095, 0.0205, 0), (0.0095, 0.0205, 0.0018), (0.0086, 0.0196, 0.0030))], I, role="dynamic", angle=40); plate.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, B - 0.0160), (0, 1, 0, 0), (0, 0, 0, 1)))); y = B - 0.0185
    if sum(p.normal.y * p.area for p in plate.data.polygons if p.center.y < y) > 0: plate.data.flip_normals()
    up = spline([(x, y, 0.036), (x, y - 0.0120, 0.038), (x, y - 0.0230, 0.0480), (x, y - 0.0290, 0.0680), (x, y - 0.0320, 0.0900), (x, y - 0.0375, 0.1080), (x, y - 0.0455, 0.1160)], 18, closed=False); lo = spline([(x, y, 0.027), (x, y - 0.0110, 0.0200), (x, y - 0.0220, 0.0150), (x, y - 0.0320, 0.0190), (x, y - 0.0360, 0.0290)], 12, closed=False); t = np.linspace(0, 1, 18); parts = [plate, sweep("up", up, [oval(a, b, 12) for a, b in zip(np.interp(t, [0, 0.3, 0.8, 1], [0.0052, 0.0044, 0.0040, 0.0052]), np.interp(t, [0, 0.3, 0.8, 1], [0.0046, 0.0036, 0.0032, 0.0038]))], I, side=(1, 0, 0), angle=70), sweep("low", lo, [oval(0.0042, 0.0034, 12)] * 12, I, side=(1, 0, 0), angle=70)]
    for p in (up[-1], lo[-1]): parts.append(turned("tip", [(0, -0.0052), (0.0040, -0.0036), (0.0058, 0), (0.0040, 0.0036), (0, 0.0052)], I, segments=14, at=p))
    return parts + [turned("screw", [(0.0030, 0), (0.0026, 0.0010), (0, 0.0015)], I, segments=10, at=(x, B - 0.0188, z), toward=(0, -1, 0)) for z in (0.0145, 0.0455)]


def build():
    L = 0.355; prof = [(B, 0.0), (0.0030, 0.0), (0.0008, 0.0012), (0.0, 0.0036), (0.0012, 0.0062), (0.0036, 0.0076), (0.0046, 0.0086), (0.0040, 0.0100), (0.0040, 0.0650), (0.0050, 0.0688), (0.0078, 0.0706), (0.0110, 0.0710), (B, 0.0710)]; o = loft("rail", [[(x, y, z) for y, z in prof[::-1]] for x in (-L, L)], M, first=True, last=True, flat=True, angle=30, role="shell"); harden(o, 30); world_uv(o); grain(o, "x", 3); parts = []
    for i in range(5): parts += hook(0.182 - 0.1125 * i)
    fuse("rail", [o]); fuse("hooks", parts, "dynamic")
