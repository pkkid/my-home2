"""A work bench: a thick bamboo top on black steel legs with a steel frame under it and a cross bar low at each end."""
from garagekit import *


def build():
    w, d, h, t = 1.68, 0.55, 0.94, 0.038; S = BLACK; parts = []; u = h - t
    fuse("top", [grain(plate(rrect(-w / 2, -d / 2, w / 2, d / 2, 0.009, 5), t, "bamboo-butcher-block", 0.0035, "xy", u, segments=3), "x", (0.37, 0.08))], "shell"); L = 0.064; X, Y = w / 2 - 0.050, d / 2 - 0.022
    for sx in (-1, 1):
        for sy in (-1, 1):                                 # a leg is a deep folded channel, open to the inside
            x0 = sx * X; y0 = sy * Y; c = [(x0, y0), (x0, y0 - sy * L), (x0 - sx * 0.0025, y0 - sy * L), (x0 - sx * 0.0025, y0 - sy * 0.0025), (x0 - sx * L, y0 - sy * 0.0025), (x0 - sx * L, y0)]; parts.append(plate(soften(c, 0.0012, 1), u - 0.012, S, 0.0004, "xy", 0.012)); q = (x0 - sx * 0.026, y0 - sy * 0.026)
            parts += [turned([(0, 0), (0.020, 0), (0.021, 0.002), (0.021, 0.007), (0.008, 0.010), (0.005, 0.010), (0.005, 0.030), (0, 0.030)], (*q, 0), (0, 0, 1), "plastic-black-satin", 18), box("foot", (min(x0 - sx * 0.002, x0 - sx * 0.050), min(y0 - sy * 0.002, y0 - sy * 0.050), 0.0125), (max(x0 - sx * 0.002, x0 - sx * 0.050), max(y0 - sy * 0.002, y0 - sy * 0.050), 0.0150), S, bevel=0.0004)]
            for z in (u - 0.020, u - 0.052): parts += hexbolt((x0 - sx * 0.040, y0, z), (0, sy, 0), 0.0065, 0.005, "metal-black"); parts += hexbolt((x0, y0 - sy * 0.040, z), (sx, 0, 0), 0.0065, 0.005, "metal-black")
            for z in (0.225, 0.265): parts += hexbolt((x0, y0 - sy * 0.040, z), (sx, 0, 0), 0.0065, 0.005, "metal-black")
        a = sx * (X - 0.0030); C = lambda z0, z1: [(a, z0), (a, z1), (a - sx * 0.028, z1), (a - sx * 0.028, z1 - 0.002), (a - sx * 0.002, z1 - 0.002), (a - sx * 0.002, z0 + 0.002), (a - sx * 0.028, z0 + 0.002), (a - sx * 0.028, z0)]
        for z0, z1 in ((0.200, 0.290), (u - 0.072, u - 0.0005)): parts.append(plate(C(z0, z1), 2 * Y - 0.012, S, 0.0005, "xz", -Y + 0.006))
    for sy in (-1, 1): b = sy * (Y - 0.0030); parts.append(plate([(b, u - 0.072), (b, u - 0.0005), (b - sy * 0.028, u - 0.0005), (b - sy * 0.028, u - 0.0025), (b - sy * 0.002, u - 0.0025), (b - sy * 0.002, u - 0.070), (b - sy * 0.028, u - 0.070), (b - sy * 0.028, u - 0.072)], 2 * X - 0.012, S, 0.0005, "yz", -X + 0.006))
    fuse("frame", parts, "shell")
