"""A galvanized watering can: beaded round body, half cover, long spout with a rose and a brace, a handle on top and one behind. Spout toward +X."""
from garagekit import *

D = dict(role="dynamic")

Z = "steel-galvanized"


def build():
    p = []; r = 0.078; cx = -0.062; h = 0.165; at = V((cx, 0, 0))
    prof = [(0, 0.004), (r - 0.006, 0.004), (r - 0.005, 0.0), (r + 0.0012, 0.0), (r + 0.0018, 0.003), (r + 0.0002, 0.006)]
    for z in (0.030, 0.135): prof += [(r, z - 0.0055), (r + 0.0022, z - 0.0025), (r + 0.0028, z), (r + 0.0022, z + 0.0025), (r, z + 0.0055)]
    prof += [(r, h - 0.004), (r + 0.0024, h - 0.0025), (r + 0.0028, h), (r + 0.0010, h + 0.0018), (r - 0.0012, h), (r - 0.0014, h - 0.006), (r - 0.0014, 0.008), (0, 0.008)]; p.append(turned(prof, at, (0, 0, 1), Z, 56))
    # seam down the back, half cover toward the spout with a raised lip
    p.append(box("seam", (cx - r - 0.0016, -0.0035, 0.006), (cx - r + 0.0010, 0.0035, h - 0.004), Z, bevel=0.0007)); n = 26; arc = [(cx + (r - 0.0006) * math.cos(a), (r - 0.0006) * math.sin(a)) for a in (math.radians(-100 + 200 * k / n) for k in range(n + 1))]; rows = [[V((x, y, h - 0.0010)) for x, y in arc], [V((cx + 0.010 + (x - cx - 0.010) * 0.62, y * 0.70, h + 0.0150)) for x, y in arc], [V((cx + 0.012 + (x - cx - 0.012) * 0.22, y * 0.34, h + 0.0200)) for x, y in arc]]
    cov = rows + [[q - V((0, 0, 0.0014)) for q in row] for row in rows[::-1]]; p.append(loft(cov, Z, 60, caps=(False, False), sharp=False)); e = [row[0] for row in rows] + [row[-1] for row in rows[::-1]]; p.append(pipe(e, 0.0021, Z, bend=0, segments=8))
    # spout: a cone from the foot of the body, a collar, and the rose
    a, b = V((cx + r - 0.012, 0, 0.040)), V((0.168, 0, 0.226)); d = (b - a).normalized(); L = (b - a).length; p.append(turned([(0.0245, 0), (0.0210, L * 0.18), (0.0165, L * 0.45), (0.0128, L * 0.75), (0.0112, L)], a, d, Z, 28, 60)); p.append(turned([(0.0250, 0), (0.0275, 0.0015), (0.0270, 0.0040), (0.0235, 0.0060)], a + d * 0.0125, d, Z, 28, 60))
    p.append(turned([(0.0112, 0), (0.0150, 0.0008), (0.0150, 0.0140), (0.0125, 0.0155), (0.0150, 0.0200), (0.0270, 0.0400), (0.0295, 0.0425), (0.0295, 0.0455), (0.0270, 0.0475), (0.0140, 0.0515), (0, 0.0530)], b - d * 0.012, d, Z, 32, 40)); u = d.orthogonal().normalized(); w = d.cross(u); c = b - d * 0.012
    for rr, k, z in ((0.0, 1, 0.0531), (0.0075, 6, 0.0526), (0.0145, 12, 0.0514), (0.0215, 18, 0.0492)):
        for i in range(k): t = 2 * math.pi * i / k; p.append(turned([(0.0011, 0), (0, 0.0002)], c + d * z + (u * math.cos(t) + w * math.sin(t)) * rr, d, "backing-black", 6, **D))
    p.append(pipe([V((cx + r * 0.86, 0, h + 0.004)), V((cx + r + 0.034, 0, h + 0.010)), a + d * L * 0.66 + V((0, 0, 0.012))], 0.0030, Z, bend=0.03, segments=10))
    # handles: flat bands with rolled edges
    def band(pts, wide): return pipe(pts, 0.5, Z, bend=0.045, segments=12, steps=7, squash=(wide, 0.0052))
    p.append(band([(cx + 0.045, 0, h + 0.006), (cx + 0.036, 0, h + 0.106), (cx - 0.040, 0, h + 0.106), (cx - r + 0.004, 0, h - 0.004)], 0.018)); p.append(band([(cx - r + 0.001, 0, h - 0.020), (cx - r - 0.046, 0, h - 0.014), (cx - r - 0.046, 0, 0.074), (cx - r + 0.001, 0, 0.046)], 0.018))
    for x, z, s in ((cx - r - 0.003, h - 0.0190, -1), (cx - r - 0.003, 0.0475, -1)): p += [turned([(0.0030, 0), (0.0026, 0.0012), (0, 0.0018)], (x - 0.0015, y, z), (-1, 0, 0), Z, 10, **D) for y in (-0.0045, 0.0045)]
    fuse("can", p, "shell")
