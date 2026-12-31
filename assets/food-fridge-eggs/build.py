"""A dozen brown eggs in an open paper tray."""
from groceries import *


def build():
    R = random.Random(3); nx, ny, p = 6, 2, 0.0475; X, Y = nx * p / 2 + 0.004, ny * p / 2 + 0.004; C = [((i - 2.5) * p, (j - 0.5) * p) for i in range(nx) for j in range(ny)]; gx, gy = 72, 26; V = []
    def h(x, y):                                                # cups sunk between low posts
        d = min(math.hypot(x - a, y - b) for a, b in C); k = min(max((d - 0.012) / 0.0125, 0), 1); return 0.0065 + 0.0275 * (3 * k * k - 2 * k ** 3) + 0.006 * max(0, min(1, (d - 0.027) / 0.006))
    for i in range(gx + 1):
        for j in range(gy + 1): x, y = -X + 2 * X * i / gx, -Y + 2 * Y * j / gy; V.append((x, y, h(x, y) if 0 < i < gx and 0 < j < gy else 0.0335))
    me = bpy.data.meshes.new("tray"); me.from_pydata(V, [], [(a, a + gy + 1, a + gy + 2, a + 1) for i in range(gx) for a in (i * (gy + 1) + j for j in range(gy))]); o = add("tray", me, "pulp-gray"); world_uv(o); smooth(o, 60); P = [o]
    s = lambda d, z: (-X + d, X - d, -Y + d, Y - d, 0.012, z); P.append(loft("skirt", [s(0.0085, 0.0), s(0.0080, 0.002), s(0.0010, 0.0320), s(-0.0040, 0.0330), s(-0.0045, 0.0345), s(-0.0036, 0.0355), s(0.0012, 0.0352), s(0.0020, 0.0325)], "pulp-gray", plane="xy", k=4, caps=(True, False), hard=False, angle=50))
    P.append(picture("eggs", [(-0.030, 0, 0), (0.030, 0, 0), (0.030, 0, 0.0265), (-0.030, 0, 0.0265)])); q = P[-1]; q.data.transform(Matrix.Translation((0, -Y + 0.0068, 0.0040)) @ Matrix.Rotation(math.atan2(0.0070, 0.030), 4, "X"))
    egg = [(0.0, 0.0), (0.0075, 0.0011), (0.0140, 0.0045), (0.0192, 0.0110), (0.0216, 0.0190), (0.0214, 0.0270), (0.0190, 0.0360), (0.0148, 0.0450), (0.0092, 0.0520), (0.0045, 0.0548), (0.0, 0.0555)]
    for a, b in C: e = lathe("egg", egg, "eggshell-brown", segments=16); world_uv(e); smooth(e, 90); k = R.uniform(0.96, 1.03); place(e, (a, b, 0.0085), (R.uniform(-5, 5), R.uniform(-5, 5), R.uniform(0, 360)), k); P.append(e)
    together("eggs", P, "dynamic")
