"""A sitting panda with a stalk of bamboo, of toy bricks. Our own design."""
from famkit import *


def build():
    b = Bricks()
    def fn(*p):
        x, y, z = p; q = (abs(x), y, z)
        if egg(q, (0.030, -0.030, 0.012), (0.0135, 0.017, 0.015)): return "black"
        if near(q, [(0.034, -0.002, 0.056, 0.0115), (0.034, -0.026, 0.044, 0.0100)]): return "black"
        if egg(q, (0.026, 0.004, 0.110), (0.0105, 0.0085, 0.0105)): return "black"
        if egg(p, (0, -0.032, 0.080), (0.012, 0.010, 0.0095)): return "white"
        if egg(p, (0, 0, 0.088), (0.036, 0.031, 0.028)): return "black" if y < -0.014 and 0.009 < abs(x) < 0.024 and 0.082 < z < 0.096 else "white"
        if egg(p, (0, 0.004, 0.036), (0.038, 0.034, 0.042)): return "black" if z > 0.048 else "white"
    b.sculpt((12, 12, 13), fn, seg=8)
    for s in (-1, 1): b.round((s * 0.0155, -0.0316, 0.0905), (s * 0.0155, -0.0332, 0.0905), 0.0028, "white", 10); b.round((s * 0.0152, -0.0330, 0.0905), (s * 0.0152, -0.0340, 0.0905), 0.0016, "ink", 8)
    b.block((-0.0040, -0.0428, 0.0800), (0.0040, -0.0398, 0.0850), "ink")
    b.M = Matrix.Translation((0.030, -0.042, 0.052)) @ Matrix.Rotation(math.radians(-24), 4, "Y")
    for k in range(4): b.round((0, 0, -0.026 + k * 0.0165), (0, 0, -0.0100 + k * 0.0165), 0.0038, "lime" if k % 2 else "green", 10)
    for k, (x, z) in enumerate(((1, 0.020), (-1, 0.030), (1, 0.038))): b.block((min(0, x * 0.017), -0.0025, z), (max(0, x * 0.017), 0.0025, z + 0.0022), "green")
    b.M = Matrix(); center([b.done()])
