"""Tall white propane cylinder: rounded shoulders, two weld seams, a slotted collar with a lid, lifting eyes, and a foot ring with cut-outs. Plain, without any text."""
from bl.common import *
from porchkit import *

WHITE = "enamel-white-outdoor"


def band(name, r, z0, z1, thick, holes, mat, n=96):
    """A standing ring with openings. holes: (angle, half angle, bottom, top) in degrees and meters."""
    zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]}); bm = bmesh.new(); V = {}
    ang = sorted({round(360 * k / n, 3) for k in range(n)} | {round((h[0] + s * h[1]) % 360, 3) for h in holes for s in (-1, 1)}); m = len(ang)
    def v(side, k, i):
        key = (side, k % m, i)
        if key not in V: a = math.radians(ang[k % m]); q = r if side else r - thick; V[key] = bm.verts.new((q * math.cos(a), q * math.sin(a), zs[i]))
        return V[key]
    def open_(k, i):
        if not 0 <= i < len(zs) - 1: return True
        a = (ang[k % m] + ((ang[(k + 1) % m] - ang[k % m]) % 360) / 2) % 360; z = (zs[i] + zs[i + 1]) / 2; return any(abs((a - h[0] + 180) % 360 - 180) < h[1] and h[2] < z < h[3] for h in holes)
    for k in range(m):
        for i in range(len(zs) - 1):
            if open_(k, i): continue
            bm.faces.new((v(1, k, i), v(1, k + 1, i), v(1, k + 1, i + 1), v(1, k, i + 1))); bm.faces.new((v(0, k + 1, i), v(0, k, i), v(0, k, i + 1), v(0, k + 1, i + 1)))
            if open_(k, i - 1): bm.faces.new((v(1, k + 1, i), v(1, k, i), v(0, k, i), v(0, k + 1, i)))
            if open_(k, i + 1): bm.faces.new((v(1, k, i + 1), v(1, k + 1, i + 1), v(0, k + 1, i + 1), v(0, k, i + 1)))
            if open_(k - 1, i): bm.faces.new((v(1, k, i), v(1, k, i + 1), v(0, k, i + 1), v(0, k, i)))
            if open_(k + 1, i): bm.faces.new((v(1, k + 1, i + 1), v(1, k + 1, i), v(0, k + 1, i), v(0, k + 1, i + 1)))
    o = finish(name, bm, mat, "shell", 30, fix=False); world_uv(o); return o


def build():
    R = 0.3735; zl, zh = 0.2050, 0.8050; dome = lambda z, up, n=11, d=0.150: [(R * math.cos(a) ** 0.62 if a < math.pi / 2 - 1e-6 else 0.0, z + up * d * math.sin(a)) for a in (math.pi / 2 * k / n for k in range(n + 1))]
    low = dome(zl, -1)[::-1]; high = dome(zh, 1); p = [turned("tank", low + high, WHITE, 88, angle=50)]
    for z in (zl + 0.004, zh - 0.004): p.append(turned("weld", [(R - 0.002, z - 0.0055), (R + 0.0008, z - 0.0040), (R + 0.0015, z), (R + 0.0008, z + 0.0040), (R - 0.002, z + 0.0055)], WHITE, 88))
    for k in range(1): p.append(rod("seam", [(R * math.cos(2.2), R * math.sin(2.2), zl + 0.006), (R * math.cos(2.2), R * math.sin(2.2), zh - 0.006)], 0.0028, WHITE, 6, role="shell"))
    # foot ring with openings, collar with slots, lid
    p.append(band("foot", 0.268, 0.0, 0.120, 0.005, [(a, 9, 0.030, 0.062) for a in (20, 110, 200, 290)] + [(a, 5, 0.0, 0.016) for a in (65, 155, 245, 335)], WHITE))
    zc = 0.930; p.append(band("collar", 0.262, zc, 1.118, 0.004, [(a, 6.5, 1.040, 1.062) for a in (30, 150, 270)] + [(a, 3, 0.968, 0.980) for a in (90, 210, 330)], WHITE)); p.append(turned("bead", [(0.2600, zc + 0.004), (0.2660, zc + 0.006), (0.2690, zc + 0.001), (0.2700, zc - 0.006), (0.2680, zc - 0.012)], WHITE, 72))
    p.append(turned("lid", [(0.2640, 1.0960), (0.2690, 1.0960), (0.2700, 1.0975), (0.2700, 1.1360), (0.2680, 1.1440), (0.2610, 1.1510), (0.2450, 1.1570), (0.2200, 1.1610), (0.2150, 1.1650), (0.2080, 1.1690), (0.1600, 1.1800), (0.1000, 1.1900), (0.0450, 1.1950), (0, 1.1965)], WHITE, 80))
    p.append(turned("lid rib", [(0.2695, 1.1130), (0.2715, 1.1145), (0.2715, 1.1185), (0.2695, 1.1200)], WHITE, 80)); p.append(place(ribbon("pull", bend([(-0.045, 0, 1.1945), (-0.036, 0, 1.1985), (-0.020, 0, 1.1995), (0.020, 0, 1.1995), (0.036, 0, 1.1985), (0.045, 0, 1.1945)], 3), 0.022, 0.0025, WHITE, up=(0, 1, 0)), (0, 0, -0.0006)))
    for a in (0.7, 0.7 + math.pi):                                       # lifting eyes, welded where the shoulder begins to round
        d = Vector((math.cos(a), math.sin(a), 0)); t = Vector((-d.y, d.x, 0)); c = d * 0.334 + Vector((0, 0, 0.868)); n = (d * 0.55 + Vector((0, 0, 0.83))).normalized(); P = [c + t * (0.026 * math.cos(q)) + n * (0.034 * math.sin(q) + 0.004) for q in (math.radians(-24 + 228 * k / 12) for k in range(13))]; p.append(rod("eye", P, 0.0068, WHITE, 10, role="shell"))
        for s in (-1, 1): p.append(place(turned("weld", [(0.0135, -0.004), (0.0110, 0.003), (0.0070, 0.006)], WHITE, 14), c + t * 0.0245 * s, n))
    fuse("tank", p)
