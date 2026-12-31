"""A square black pegboard with four white pins at its corners and one small wire basket. Origin: middle of its back, on the wall."""
from kidkit import *


def build():
    H = 0.28; r = 0.018; pts = lambda e: [(x, z) for x, z in outline(H - e, H - e, r, 5)]; f = -0.0220; parts = []
    o = loft("board", [[(x, y, z) for x, z in pts(e)] for y, e in ((-0.0170, 0.0012), (-0.0180, 0.0), (f + 0.0012, 0.0), (f, 0.0014))], "plastic-black-matte", angle=35); world_uv(o); parts.append(o)
    face = extrude("face", [(x, z) for x, z in outline(H - 0.012, H - 0.012, 0.010, 4)], 0.0006, "pegboard-black-slots", "y", f - 0.0004); parts.append(face)
    for x in (-0.18, 0.18): parts.append(box("spacer", (x - 0.02, -0.0172, -0.24), (x + 0.02, 0.0, 0.24), "plastic-black-matte", 0.001))
    for x in (-1, 1):
        for z in (-1, 1): p = turned("pin", [(0, 0), (0.0075, 0), (0.0078, 0.0015), (0.0066, 0.0042), (0.0030, 0.0056), (0, 0.0058)], "plastic-white", 20); place(p, (x * 0.250, f - 0.0004, z * 0.250), (0, -1, 0)); parts.append(p)
    w = "metal-black-powder"; x0, x1, z0, z1, y0, y1 = 0.075, 0.235, -0.100, 0.020, f - 0.066, f - 0.003                 # the basket
    loop = lambda z, e=0.0: round_corners([((x0 + x1) / 2, y0 + e, z), (x1 - e, y0 + e, z), (x1 - e, y1, z), (x0 + e, y1, z), (x0 + e, y0 + e, z), ((x0 + x1) / 2, y0 + e, z)], 0.012, 4)[:-1]
    for z, q in ((z1, 0.0019), (z0, 0.0016)): parts.append(rod("rim", loop(z), q, w, 6, closed=True))
    for z in np.linspace(z0, z1, 10)[1:-1]: parts.append(rod("wire", loop(z), 0.0007, w, 4, closed=True))
    for x in np.linspace(x0 + 0.008, x1 - 0.008, 13): parts.append(rod("wire", [(x, y0, z1), (x, y0, z0 + 0.003), (x, y0 + 0.003, z0), (x, y1 - 0.002, z0), (x, y1, z0 + 0.003), (x, y1, z1)], 0.0007, w, 4))
    for y in np.linspace(y0 + 0.012, y1 - 0.010, 4): parts.append(rod("wire", [(x0, y, z1), (x0, y, z0 + 0.002), (x0 + 0.002, y, z0), (x1 - 0.002, y, z0), (x1, y, z0 + 0.002), (x1, y, z1)], 0.0007, w, 4))
    for x in (x0 + 0.03, x1 - 0.03): parts.append(bar("hook", round_corners([(x, y1 + 0.0012, z1 - 0.010), (x, y1 + 0.0012, z1 + 0.012), (x, f + 0.001, z1 + 0.012)], 0.002, 2), 0.008, 0.0016, w, r=0.0004, corner=1, ease=0.0003))
    fuse("pegboard", parts)
