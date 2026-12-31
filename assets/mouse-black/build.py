"""A plain black mouse with two buttons and a wheel."""
from famkit import *


def build():
    n, m = 28, 9; prof = lambda t: 0.038 * (max(0.0, 1 - ((t - 0.62) / (0.64 if t < 0.62 else 0.40)) ** 2) ** 0.55); half = lambda t: 0.032 * (1 - 0.10 * math.exp(-((t - 0.45) / 0.18) ** 2)) * max(0.0, 1 - abs(2 * t - 1) ** 3.4) ** 0.5
    rows = []; T = [0.5 - 0.5 * math.cos(math.pi * (0.03 + 0.94 * i / n)) for i in range(n + 1)]
    for t in T:
        w, h, y = half(t), max(0.0042, prof(t)), -0.057 + 0.114 * t; r = [(-w * 0.94, y, 0.0)]
        for k in range(2 * m + 1): a = math.pi * k / (2 * m); r.append((-w * math.copysign(abs(math.cos(a)) ** 0.62, math.cos(a)), y, 0.0016 + (h - 0.0016) * math.sin(a) ** 0.72))
        rows.append(r + [(w * 0.94, y, 0.0)])
    o = loft("mouse", rows, "plastic-black-matte", role="dynamic", hard=False, angle=60); world_uv(o); z = lambda y: prof((y + 0.057) / 0.114); parts = [o]
    line = [(0, y, z(y) + 0.00015) for y in np.linspace(-0.0535, 0.004, 9)]; parts.append(rod("gap", line, 0.0006, "rubber-black", segments=6, role="dynamic"))
    arc = [(x, 0.004 + 0.35 * abs(x) ** 1.2 * 0, 0) for x in np.linspace(-0.024, 0.024, 9)]; parts.append(rod("gap", [(x, y, z(y) * max(0.0, math.sin(math.acos(min(1, (abs(x) / half((y + 0.057) / 0.114)) ** (1 / 0.62))))) ** 0.72 + 0.0002) for x, y, _ in arc], 0.0006, "rubber-black", segments=6, role="dynamic"))
    w = lathe("wheel", [(0.0060, -0.0032), (0.0082, -0.0024), (0.0086, 0), (0.0082, 0.0024), (0.0060, 0.0032)], "plastic-graphite", segments=20, role="dynamic"); smooth(w, 30); parts.append(place(w, (0, -0.030, z(-0.030) - 0.0048), (1, 0, 0))); parts.append(box("slot", (-0.0042, -0.0400, z(-0.040) - 0.002), (0.0042, -0.0200, z(-0.040) + 0.0004 + 0.0045), "rubber-black", bevel=0.001, role="dynamic"))
    fuse("mouse", parts)
