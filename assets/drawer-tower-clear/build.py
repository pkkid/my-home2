"""Tower of cloudy plastic drawers in a white frame."""
from cellarkit import *


def build():
    W, D, H = 0.34, 0.36, 1.30; parts, fronts = [box("t", (-W / 2, -D / 2 + 0.012, H - 0.030), (W / 2, D / 2, H), LIGHT, 0.008), box("b", (-W / 2, -D / 2 + 0.012, 0), (W / 2, D / 2, 0.026), LIGHT, 0.006)], []; n = 7; h = (H - 0.058) / n
    for s in (-1, 1): parts.append(box("s", (s * W / 2, -D / 2 + 0.014, 0.02), (s * (W / 2 - 0.012), D / 2, H - 0.02), LIGHT, 0.003))
    parts.append(box("k", (-W / 2 + 0.01, D / 2 - 0.008, 0.02), (W / 2 - 0.01, D / 2 - 0.001, H - 0.02), LIGHT, 0))
    for k in range(n):
        z = 0.028 + h * k; parts.append(box("r", (-W / 2 + 0.010, -D / 2 + 0.013, z + h - 0.012), (W / 2 - 0.010, D / 2 - 0.01, z + h), LIGHT, 0.002)); q = [(x, -D / 2 + 0.016 - 0.014 * (1 - (x / 0.155) ** 2)) for x in np.linspace(-0.155, 0.155, 11)]
        fronts.append(filled(sheet_of("f", [[(x, y, z + v) for x, y in q] for v in (0.003, 0.006, h * 0.55, h - 0.018, h - 0.015)], "plastic-milky-full"), z, z + 0.22, 0.47 * k)); lip = (sheet_of("l", [[(x, y - o, z + v) for x, y in q] for o, v in ((0, h - 0.040), (0.006, h - 0.036), (0.008, h - 0.022), (0.004, h - 0.016), (-0.010, h - 0.0155))], "plastic-milky")); world_uv(lip); fronts.append(lip)
    join("frame", parts); join("fronts", fronts)
