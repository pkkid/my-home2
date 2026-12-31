"""Brushed nickel chandelier: five arms sweep down from a ringed crown and curl up under white marbled glass bells. Twisted rods run from a turned finial to the arms. Hangs on a short chain."""
from shapes import *

N = "metal-nickel-brushed"; R, CUP = 0.268, -0.560


def link(z, turn, L=0.046, W=0.026, r=0.0022):
    a, h = W / 2 - r, L / 2 - W / 2; P = [(a * math.cos(q), h + a * math.sin(q)) for q in (math.pi * k / 5 for k in range(6))]; P += [(-x, -y) for x, y in P]; c, s = math.cos(turn), math.sin(turn); return rod("link", [(x * c, x * s, z + y) for x, y in P], r, N, 7, closed=True)


def twisted(points, r):
    P = smooth_line(points, 46); a = [rod("t", [Vector(p) + (Matrix.Rotation(k * math.pi + i * 1.15, 3, "Z") @ Vector((r * 0.62, 0, 0))) for i, p in enumerate(P)], r * 0.72, N, 5) for k in (0, 1)]; return a


def build():
    m = [turned("canopy", [(0, -0.034), (0.010, -0.034), (0.013, -0.030), (0.020, -0.027), (0.034, -0.023), (0.040, -0.015), (0.058, -0.011), (0.0635, -0.005), (0.064, 0)], N, 44)]; m += [link(-0.046 - 0.0385 * k, math.pi / 2 * (k % 2) + 0.4) for k in range(4)]
    m.append(turned("crown", [(0, -0.292), (0.004, -0.290), (0.008, -0.283), (0.006, -0.276), (0.012, -0.270), (0.018, -0.262), (0.021, -0.250), (0.020, -0.242), (0.034, -0.238), (0.052, -0.232), (0.0555, -0.226), (0.050, -0.220), (0.034, -0.216), (0.030, -0.208), (0.020, -0.200), (0.010, -0.194), (0.006, -0.186), (0, -0.184)], N, 40)); m.append(rod("eye", [(0.011 * math.cos(q), 0, -0.177 + 0.011 * math.sin(q)) for q in (math.tau * k / 14 for k in range(14))], 0.0024, N, 7, closed=True))
    m.append(rod("stem", [(0, 0, -0.285), (0, 0, -0.655)], 0.0042, N, 12)); m.append(turned("finial", [(0, -0.745), (0.004, -0.744), (0.0065, -0.739), (0.004, -0.733), (0.007, -0.728), (0.011, -0.720), (0.008, -0.710), (0.0055, -0.704), (0.014, -0.698), (0.021, -0.690), (0.0215, -0.682), (0.014, -0.672), (0.008, -0.664), (0.012, -0.656), (0.009, -0.644), (0.005, -0.632), (0, -0.628)], N, 32)); glass, bulbs = [], []
    for k in range(5):
        a = math.tau * k / 5 + 0.5; o = Vector((math.cos(a), math.sin(a), 0)); at = lambda r, z: o * r + Vector((0, 0, z))
        m.append(rod("arm", smooth_line([tuple(at(*p)) for p in ((0.030, -0.236), (0.036, -0.300), (0.052, -0.400), (0.090, -0.500), (0.150, -0.566), (0.215, -0.592), (0.255, -0.598), (0.290, -0.592), (0.315, -0.602), (0.325, -0.618))], 40), 0.0046, N, 10)); m += twisted([tuple(at(*p)) for p in ((0.018, -0.690), (0.080, -0.690), (0.150, -0.668), (0.215, -0.632), (0.262, -0.600))], 0.0036)
        m.append(place(turned("cup", [(0, CUP - 0.056), (0.004, CUP - 0.055), (0.007, CUP - 0.050), (0.004, CUP - 0.044), (0.010, CUP - 0.036), (0.012, CUP - 0.030), (0.010, CUP - 0.024), (0.022, CUP - 0.018), (0.031, CUP - 0.006), (0.0335, CUP + 0.010), (0.0325, CUP + 0.016), (0.028, CUP + 0.012), (0, CUP + 0.008)], N, 30), at(R, 0)))
        out = smooth_line([(0.031, 0.004), (0.045, 0.012), (0.060, 0.038), (0.070, 0.072), (0.080, 0.098), (0.0925, 0.112)], 14); b = CUP + 0.004; prof = [(r, b + z) for r, z in out] + [(0.0930, b + 0.1140), (0.0910, b + 0.1135)] + [(r - 0.0030, b + z + 0.0006) for r, z in out[-2::-1]]; glass.append(place(turned("shade", prof, "glass-frosted-white", segments=40, angle=60, around=False), at(R, 0)))
        m.append(place(turned("socket", [(0.0135, CUP + 0.008), (0.0135, CUP + 0.040), (0, CUP + 0.041)], "plastic-white", 16), at(R, 0))); z = CUP + 0.040; bulbs.append(place(lathe("bulb", [(0.0120, z)] + smooth_line([(0.0125, z + 0.002), (0.0185, z + 0.018), (0.0245, z + 0.036), (0.0225, z + 0.050), (0.0120, z + 0.060)], 8) + [(0, z + 0.0625)], "bulb-warm", segments=18, role="light"), at(R, 0)))
    for o in m: o["role"] = "shell"
    fuse("frame", m); fuse("shades", glass); o = fuse("bulbs", bulbs); o["role"] = "light"
