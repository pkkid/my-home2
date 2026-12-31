"""Green garden hose in a neat coil beside the raised bed. From there it runs over the ground to the wall and up to the tap, with a black sleeve and a brass nut. The other end lies by the coil with a brass end. The origin is on the ground right under the mouth of the tap; the coil lies 1.96 m in front of it (-Y) and to its left. The nut reaches 1.012 m. The ground falls a little on the way."""
from bl.common import *
from porchkit import *


def build():
    R, C, G, r = 0.0088, Vector((0.62, -1.96, 0)), "hose-green-teal", random.Random(5); n = 34; turns = 10; rings = [0.262, 0.243, 0.224]; pts = []
    def turn(k): return rings[k % 3 if (k // 3) % 2 == 0 else 2 - k % 3] + (0.006 if (k // 3) % 2 else 0.0), R + 0.0002 + (k // 3) * R * 1.72
    start = math.radians(17); land = lambda p: Vector((-p.x, p.y, p.z + (0 if p.y > -0.2 else (p.y + 0.2) * 0.0125 if p.y > -1.06 else -0.0108 + (p.y + 1.06) * 0.0275)))      # made mirrored and level, then laid on the ground
    for i in range(turns * n + 1):                                       # from the ground up, against the clock seen from above
        k, t = divmod(i / n, 1); k = int(k); a, b = turn(k), turn(min(k + 1, turns - 1)); f = max(0, (t - 0.72) / 0.28); f = f * f * (3 - 2 * f); q = a[0] + (b[0] - a[0]) * f + 0.0022 * math.sin(i / n * 5.1) + 0.0016 * math.sin(i / n * 12.7 + 1); z = a[1] + (b[1] - a[1]) * f; w = start - 2 * math.pi * turns + 2 * math.pi * i / n + 0.0
        pts.append(C + Vector((q * math.cos(w), q * math.sin(w), z)))
    last = pts[-1]; d = (pts[-1] - pts[-2]).normalized(); top = 0.880; rise = bend([last, last + d * 0.13 - Vector((0, 0, 0.022)), Vector((0.735, -1.56, R)), Vector((0.560, -1.20, R)), Vector((0.330, -0.86, R)), Vector((0.225, -0.50, R)), Vector((0.140, -0.22, R)), Vector((0.085, -0.080, 0.075)), Vector((0.050, -0.030, 0.30)), Vector((0.016, -0.012, 0.56)), Vector((0.002, -0.001, 0.78)), Vector((0, 0, top)), Vector((0, 0, top + 0.09))], 7)[1:]
    first = pts[0]; e = (pts[0] - pts[1]).normalized(); tail = bend([first + e * 0.12 + Vector((0.055, 0.010, 0.0)), first + e * 0.06 + Vector((0.014, 0.002, 0)), first], 4)[:-1]
    line = [land(q) for q in tail + pts + rise]; p = [pole("hose", line, R, G, segments=9, along=True, once=True)]
    p += [turned("sleeve", [(R + 0.0002, 0.870), (0.0112, 0.872), (0.0116, 0.876), (0.0116, 0.966), (0.0108, 0.970), (R, 0.971)], "rubber-black", 24), turned("crimp", [(0.0106, 0.968), (0.0125, 0.969), (0.0128, 0.972), (0.0128, 0.982), (0.0120, 0.985)], "metal-brass-satin", 24), turned("nut", [(0.0110, 0.984), (0.0160, 0.985), (0.0168, 0.987), (0.0168, 1.009), (0.0160, 1.0115), (0.0142, 1.0120), (0.0142, 1.002)], "metal-brass-satin", 12, angle=20)]
    s, u = line[0], (line[0] - line[1]).normalized(); th = [(R - 0.001, -0.022), (0.0112, -0.021), (0.0116, -0.018), (0.0116, -0.002), (0.0128, 0.0), (0.0128, 0.006), (0.0112, 0.008)]
    for k in range(4): th += [(0.0112, 0.0085 + k * 0.0026), (0.0124, 0.0092 + k * 0.0026), (0.0112, 0.0104 + k * 0.0026)]
    end = place(turned("end", th + [(0.0108, 0.0200), (0.0088, 0.0200), (0.0086, 0.004), (0, 0.004)], "metal-brass-satin", 24), s + Vector((0, 0, 0.0044)), u); fuse("hose", p + [end])
