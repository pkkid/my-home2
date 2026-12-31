"""A two-masted sailing ship of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    def hull(x, y, z):
        t = x / 0.094; w = 0.0285 * max(0, 1 - abs(t) ** (2.4 if t > 0 else 5)) * (0.55 + 0.45 * min(1, z / 0.022)); deck = 0.026 + (0.013 if t < -0.55 else 0.0065 if t > 0.62 else 0)
        if abs(t) > 1 - 0.18 * max(0, 1 - z / 0.026): return None
        if z > deck: return None
        if abs(y) < w: return "dark-tan" if z > deck - F and abs(y) < w - 0.008 else "white" if 0.0160 < z < 0.0195 else "brown"
    b.sculpt((24, 8, 13), hull, h=F, seg=8, origin=(0, 0, 0.012))
    for x in (-0.066, 0.040): b.block((x - 0.012, -0.020, 0), (x + 0.012, 0.020, 0.0125), "dark-gray")
    for x, top in ((-0.034, 0.158), (0.034, 0.178)):
        b.round((x, 0, 0.034), (x, 0, top), 0.0030, "brown", 10); b.block((x - 0.007, -0.007, top), (x + 0.007, 0.007, top + 0.0055), "dark-tan")
        for z0, z1, w in ((0.052, 0.102, 0.030), (0.110, top - 0.006, 0.0225)):
            n = max(2, round((z1 - z0) / F)); w = round(w / P) * P
            for k in range(n):
                q = (k + 0.5) / n; d = 0.0145 * math.sin(math.pi * q) ** 0.8; h = (z1 - z0) / n; b.block((x + 0.0036 + d, -w, z0 + k * h), (x + 0.0070 + d, w, z0 + (k + 1) * h), "coral" if k in (n // 2, n // 2 - 1) else "cream", bottom=True)
            b.round((x + 0.0045, -w - 0.003, z1 + 0.0012), (x + 0.0045, w + 0.003, z1 + 0.0012), 0.0016, "brown", 8)
    b.round((0.080, 0, 0.038), (0.110, 0, 0.052), 0.0022, "brown", 8)
    for k in range(4): b.block((-0.034 - 0.004 - (k + 1) * 0.006, -0.0012 + 0.0012 * math.sin(k * 1.4), 0.1655), (-0.034 - 0.004 - k * 0.006, 0.0012 + 0.0012 * math.sin(k * 1.4), 0.1760), "teal")
    b.round((-0.034, 0, 0.163), (-0.034, 0, 0.180), 0.0015, "brown", 8)
    for x in (-0.05, -0.016, 0.018, 0.052):
        for s in (-1, 1): b.round((x, s * 0.0262, 0.0285), (x, s * 0.0300, 0.0285), 0.0026, "black", 10)
    b.block((-0.088, -0.012, 0.0515), (-0.068, 0.012, 0.0610), "brown"); b.block((-0.090, -0.014, 0.0610), (-0.066, 0.014, 0.0642), "dark-tan", studs=False)
    center([b.done()])
