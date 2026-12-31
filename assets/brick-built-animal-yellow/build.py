"""A sitting yellow hare of toy bricks, with a white belly, brown paws, and a carrot. Our own design."""
from famkit import *


def build():
    b = Bricks()
    def fn(*p):
        x, y, z = p; ax = abs(x)
        if z < 0.019 and egg((ax, y, z), (0.028, -0.026, 0.006), (0.014, 0.022, 0.016)): return "brown"
        if egg(p, (0, 0.046, 0.030), (0.011, 0.010, 0.013)): return "white"
        if egg((ax, y, z), (0.022, -0.030, 0.078), (0.0085, 0.011, 0.009)): return "brown"
        if near((ax, y, z), [(0.036, -0.004, 0.090, 0.010), (0.034, -0.022, 0.080, 0.009)]): return "yellow"
        if egg(p, (0, -0.030, 0.121), (0.0145, 0.011, 0.011)): return "white"
        if egg(p, (0, 0.002, 0.134), (0.036, 0.032, 0.030)): return "yellow"
        if 0.150 < z < 0.236 and abs(ax - 0.014 - (z - 0.150) * 0.13) < (0.0085 if z < 0.226 else 0.005) and abs(y - 0.006) < 0.0085: return "yellow"
        if egg(p, (0, 0.006, 0.052), (0.043, 0.037, 0.060)): return "white" if y < -0.018 and ax < 0.018 and z < 0.090 else "yellow"
    b.sculpt((14, 14, 25), fn, seg=8)
    for s in (-1, 1): b.round((s * 0.018, -0.0245, 0.1375), (s * 0.018, -0.0268, 0.1375), 0.0046, "black"); b.round((s * 0.0168, -0.0266, 0.1392), (s * 0.0168, -0.0273, 0.1392), 0.0013, "white", 8)
    b.block((-0.0038, -0.0425, 0.1235), (0.0038, -0.0395, 0.1295), "pink")
    for s in (-1, 1): b.block((s * 0.0165 - 0.0036, -0.0042, 0.166), (s * 0.0165 + 0.0036, -0.0014, 0.196), "cream"); b.block((s * 0.0200 - 0.0036, -0.0042, 0.199), (s * 0.0200 + 0.0036, -0.0014, 0.222), "cream")
    b.M = Matrix.Translation((0.004, -0.0445, 0.080)) @ Matrix.Rotation(math.radians(62), 4, "Y")
    for k, r in enumerate((0.0030, 0.0046, 0.0060, 0.0070, 0.0074)): b.round((0, 0, -0.024 + k * 0.0096), (0, 0, -0.0145 + k * 0.0096), r, "orange", 12)
    for k in range(3): q = k * 2.1; b.round((0.002 * math.cos(q), 0.002 * math.sin(q), 0.024), (0.006 * math.cos(q), 0.006 * math.sin(q), 0.041), 0.0022, "green", 8)
    center([b.done()])
