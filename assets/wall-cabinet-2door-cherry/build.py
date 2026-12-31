"""Dark cherry wall cabinet: two mitred raised-panel doors with rubbed edges, crown on three sides, arched bronze pulls. Back at y=0.079."""
from bl.common import *
from bathkit import *

M, E = "wood-cherry-dark", "wood-cherry-rubbed"; W, D, HH = 0.585, 0.158, 0.740; BW, BACK = 0.264, D / 2; BF = -0.0355; TOP = HH - 0.050      # half width of the box, its front
RUB = "metal-bronze-dark"


def door(x0, x1):
    k = 0.050; R = [(0, 0, 0.002), (0, 0.0135, 0.002), (0.0010, 0.0162, 0.002), (0.0036, 0.0182, 0.002), (0.0060, 0.0190, 0.002), (k, 0.0190, 0.0012), (k + 0.0020, 0.0182, 0.0012), (k + 0.0050, 0.0190, 0.0012), (k + 0.0075, 0.0175, 0.0012), (k + 0.0090, 0.0125, 0.0012), (k + 0.0120, 0.0100, 0.0012), (k + 0.0150, 0.0100, 0.0012), (k + 0.0156, 0.0110, 0.0012), (k + 0.0400, 0.0166, 0.0012), (k + 0.0406, 0.0180, 0.0012), (k + 0.0420, 0.0184, 0.0012)]
    z0, z1 = 0.004, TOP - 0.003; o = panel("door", x1 - x0, z1 - z0, R, M, at=((x0 + x1) / 2, BF, (z0 + z1) / 2), corner=2, angle=28); grain(o, "z", x0 * 40 + 3); o.data.materials.append(material(E)); cx, w, h = (x0 + x1) / 2, (x1 - x0) / 2, (z1 - z0) / 2
    for p in o.data.polygons:
        c = p.center; e = min(w - abs(c.x - cx), h - abs(c.z - (z0 + z1) / 2))
        if 0.0006 < e < 0.0040 or k + 0.0022 < e < k + 0.0080: p.material_index = 1
        if e > 0.006 and e < k and h - abs(c.z - (z0 + z1) / 2) < w - abs(c.x - cx):                      # rails run across, joined at 45 degrees
            for li in p.loop_indices: u = o.data.uv_layers[0].data[li]; u.uv = (u.uv.y, u.uv.x)
    miter = [rod("joint", [(cx + s * (w - 0.004), BF - 0.0191, (z0 + z1) / 2 + t * (h - 0.004)), (cx + s * (w - k), BF - 0.0191, (z0 + z1) / 2 + t * (h - k))], 0.00025, "wood-brown-black", 4, role="shell") for s in (-1, 1) for t in (-1, 1)]; return [o] + miter


def pull(x, z):
    """Arched pull: spade ends flat on the door, a round bow that is thickest in the middle."""
    y = BF - 0.019; L = 0.048; P = spline([(x, y - 0.0015, z - L), (x, y - 0.0065, z - L + 0.004), (x, y - 0.0165, z - 0.030), (x, y - 0.0235, z), (x, y - 0.0165, z + 0.030), (x, y - 0.0065, z + L - 0.004), (x, y - 0.0015, z + L)], 22, closed=False); r = np.interp(np.linspace(0, 1, 22), [0, 0.12, 0.5, 0.88, 1], [0.0052, 0.0034, 0.0050, 0.0034, 0.0052])
    o = sweep("bow", P, [oval(a * 1.15, a, 14) for a in r], RUB, side=(-1, 0, 0), angle=70); feet = []
    for s in (-1, 1): feet.append(stack("foot", [([(x + a, (z + s * L) + s * b * (1.25 if b > 0 else 0.9)) for a, b in oval(q, q, 20)], t) for q, t in ((0.0092, 0), (0.0094, 0.0012), (0.0082, 0.0028), (0.0050, 0.0036))], "metal-bronze-copper", role="dynamic", angle=50))
    for f in feet:
        f.data.transform(Matrix(((1, 0, 0, 0), (0, 0, -1, y), (0, 1, 0, 0), (0, 0, 0, 1)))); f.data.flip_normals() if sum(p.normal.y * p.area for p in f.data.polygons if p.center.y < y - 0.0025) > 0 else None
    return [o] + feet


def build():
    b = lambda lo, hi, e=0.0015: box("part", lo, hi, M, bevel=e); body = [b((-BW, BF, 0), (-BW + 0.018, BACK, TOP)), b((BW - 0.018, BF, 0), (BW, BACK, TOP)), b((-BW + 0.0175, BF + 0.001, 0.0005), (BW - 0.0175, BACK, 0.018), 0), b((-BW + 0.0175, BF + 0.001, TOP - 0.018), (BW - 0.0175, BACK, TOP), 0), b((-BW + 0.0175, BF + 0.004, 0.0175), (BW - 0.0175, BF + 0.006, TOP - 0.0175), 0)]
    for i, o in enumerate(body): grain(o, "z", i + 1)
    prof = [(0.0215, -0.0100), (0.0195, -0.0100), (0.0190, -0.0060), (0.0205, -0.0025), (0.0195, 0.0010), (0.0190, 0.0060), (0.0172, 0.0140), (0.0130, 0.0225), (0.0075, 0.0300), (0.0040, 0.0330), (0.0030, 0.0345), (0.0030, 0.0375), (0.0005, 0.0385), (0.0, 0.0400), (0.0, 0.0475), (0.0010, 0.0496), (0.0030, 0.0500)]
    ring = lambda i, z: [(-W / 2 + i, BACK, z), (-W / 2 + i, -D / 2 + i, z), (W / 2 - i, -D / 2 + i, z), (W / 2 - i, BACK, z)]; crown = loft("crown", [ring(i, TOP + z) for i, z in prof], M, wrap=False, last=True, flat=True, angle=30)
    if sum(p.normal.y * p.area for p in crown.data.polygons if abs(p.normal.y) > 0.5) > 0: crown.data.flip_normals()
    harden(crown, 30); world_uv(crown); grain(crown, "x", 7); doors = door(-BW, -0.0016) + door(0.0016, BW); fuse("cabinet", body + [crown] + doors); fuse("pulls", pull(-0.026, 0.094) + pull(0.026, 0.094), "dynamic")
