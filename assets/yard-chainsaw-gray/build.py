"""A cordless chainsaw that hangs by its rear handle, bar down in a sheath, bar knob toward the room. z = 0 is the top of the prongs, the wall is y = 0."""
from garagekit import *

GRA, DARK, BLK, GRN, RUB, SIL = "plastic-gray-tool", "plastic-graphite", "plastic-black-satin", "plastic-green-tool", "rubber-black", "metal-silver-satin"
D = dict(role="dynamic")


def build():
    Y = -0.066; p = []
    L = [(-0.026, Y, 0.0140), (0.036, Y, 0.0140), (0.066, Y, -0.060), (0.058, Y, -0.165), (-0.060, Y, -0.165), (-0.064, Y, -0.070)]; p.append(pipe(L, 0.0155, GRA, bend=0.034, segments=16, steps=6, closed=True, squash=(1.15, 0.95), **D)); p.append(plate(soften([(0.040, -0.060), (0.028, -0.072), (0.026, -0.098), (0.034, -0.122), (0.044, -0.126)][::-1], 0.005, 3), 0.014, BLK, 0.003, "xz", Y - 0.007, **D)); p.append(box("lock", (0.0720, Y - 0.006, -0.082), (0.0835, Y + 0.006, -0.056), GRN, bevel=0.0025, **D))
    # body: gray motor block, black cover of the sprocket with the green knob
    p.append(plate(soften([(-0.072, -0.150), (0.062, -0.150), (0.084, -0.190), (0.080, -0.300), (0.052, -0.352), (-0.050, -0.352), (-0.082, -0.300), (-0.088, -0.190)], 0.024, 5), 0.098, GRA, 0.016, "xz", Y - 0.040, segments=4, **D))
    p.append(plate(soften([(-0.074, -0.196), (0.066, -0.190), (0.076, -0.238), (0.062, -0.336), (0.040, -0.366), (-0.044, -0.366), (-0.072, -0.326)], 0.020, 5), 0.026, BLK, 0.0075, "xz", Y - 0.0620, segments=3, **D))
    k = V((-0.004, Y - 0.0610, -0.282)); p.append(turned([(0.0400, 0), (0.0400, 0.002), (0.0360, 0.004), (0, 0.004)], k, (0, -1, 0), DARK, 32, **D)); star = [(k.x + (0.0310 + 0.0022 * math.cos(9 * t)) * math.cos(t), k.z + (0.0310 + 0.0022 * math.cos(9 * t)) * math.sin(t)) for t in (2 * math.pi * i / 54 for i in range(54))]; p.append(plate(star, 0.017, GRN, 0.0030, "xz", k.y - 0.0200, segments=3, **D)); q = [V(v) for v in ((-0.024, 0), (0.024, 0))]
    p.append(moved(plate(rrect(-0.0255, -0.0055, 0.0255, 0.0055, 0.0050, 4), 0.0065, GRN, 0.0022, "xy", 0, **D), (k.x, k.y - 0.0195, k.z), (0, -1, 0))); p[-1].data.transform(Matrix.Translation((k.x, 0, k.z)) @ Matrix.Rotation(math.radians(38), 4, "Y") @ Matrix.Translation((-k.x, 0, -k.z)))
    for i in range(6): p.append(plate(rrect(-0.048 + i * 0.0145, -0.186, -0.0415 + i * 0.0145, -0.166, 0.0028, 3), 0.003, "backing-black", 0.0004, "xz", Y - 0.0415, **D))
    p += [screw((x, Y - 0.0618, z), (0, -1, 0), 0.0036, SIL, 10) for x, z in ((-0.056, -0.212), (0.056, -0.214), (0.034, -0.348))]
    p.append(plate(soften([(-0.078, -0.180), (-0.116, -0.186), (-0.120, -0.292), (-0.078, -0.300)][::-1], 0.010, 4), 0.074, BLK, 0.008, "xz", Y - 0.028, segments=3, **D)); p.append(box("latch", (-0.1240, Y - 0.006, -0.206), (-0.1130, Y + 0.024, -0.192), GRN, bevel=0.003, **D))
    p.append(turned([(0.0150, 0), (0.0165, 0.002), (0.0165, 0.008), (0.0145, 0.010), (0, 0.010)], (0.079, Y + 0.012, -0.262), (1, 0, 0.1), BLK, 20, **D))                             # oil cap
    # front handle across the body, hand guard before it, bucking spikes
    zf = -0.262; p.append(pipe([(0.062, Y - 0.052, zf + 0.030), (0.108, Y - 0.052, zf + 0.004), (0.116, Y + 0.048, zf + 0.004), (0.060, Y + 0.052, zf + 0.030)], 0.0125, BLK, bend=0.030, segments=14, steps=5, **D))
    g = soften([(Y - 0.058, 0), (Y + 0.040, 0), (Y + 0.046, 0.050), (Y + 0.030, 0.074), (Y - 0.050, 0.074), (Y - 0.064, 0.050)], 0.014, 4); o = plate(g, 0.0080, BLK, 0.0026, "yz", 0, segments=2, **D); o.data.transform(Matrix.Translation((0.048, 0, -0.330)) @ Matrix.Rotation(math.radians(68), 4, "Y")); o.data.update(); p.append(o)
    for i in range(4): p.append(plate([(-0.040 + i * 0.018, -0.362), (-0.026 + i * 0.018, -0.362), (-0.033 + i * 0.018, -0.378)][::-1], 0.003, SIL, 0.0004, "xz", Y - 0.030, **D))
    # bar in its sheath
    p.append(box("bar", (-0.031, Y - 0.0225, -0.420), (0.031, Y - 0.0180, -0.355), "steel-brushed", bevel=0.0005, **D)); p += [box("chain", (s * 0.0330 - 0.0032, Y - 0.0245, -0.420), (s * 0.0330 + 0.0032, Y - 0.0160, -0.355), "metal-silver-satin", bevel=0.0010, **D) for s in (-1, 1)]
    p.append(plate(soften([(-0.047, -0.400), (0.047, -0.400), (0.046, -0.730), (0.030, -0.772), (-0.030, -0.772), (-0.046, -0.730)], 0.014, 5), 0.026, BLK, 0.0050, "xz", Y - 0.0335, segments=3, **D))
    for s in (-1, 0, 1): p.append(plate(rrect(s * 0.024 - 0.004, -0.725 + abs(s) * 0.0, s * 0.024 + 0.004, -0.425, 0.0035, 3), 0.004, BLK, 0.0012, "xz", Y - 0.0352, **D))
    fuse("chainsaw", p, "dynamic")
