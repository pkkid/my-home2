"""Gray meter box: a deep steel box with a raised ring and a round glass meter in its upper half, and a hinged breaker cover with a latch below. The meter's face has marks but no figures. The back is at y=0, the origin in the middle of the back."""
from bl.common import *
from porchkit import *

GRAY, LIGHT = "enamel-gray-outdoor", "enamel-white-outdoor"


def disc(parts, at, spin=0): return [place(o, at, (0, -1, 0), spin) for o in parts]


def build():
    w, h, d = 0.125, 0.385, 0.098; p = [prism("box", [(0, w - 0.002, h, 0.004), (0.002, w, h + 0.001, 0.005), (d - 0.004, w, h + 0.001, 0.005), (d - 0.001, w - 0.0012, h - 0.0002, 0.005), (d, w - 0.004, h - 0.003, 0.004)], GRAY, wall=True, corner=4)]
    p.append(prism("cover", [(d - 0.0002, w - 0.010, 0.176, 0.004), (d + 0.0030, w - 0.010, 0.176, 0.004), (d + 0.0042, w - 0.0115, 0.1745, 0.004)], GRAY, wall=True, center=(0, 0.194))); p.append(prism("cover", [(d - 0.0002, w - 0.010, 0.180, 0.004), (d + 0.0030, w - 0.010, 0.180, 0.004), (d + 0.0042, w - 0.0115, 0.1785, 0.004)], GRAY, wall=True, center=(0, -0.186)))
    # meter: ring, lip, glass dome, face with four small dials and a disc edge
    c = (0.018, -d - 0.0040, 0.215); p += disc([turned("collar", [(0.0960, -0.002), (0.0960, 0.0040), (0.0930, 0.0075), (0.0885, 0.0085), (0.0870, 0.0120)], GRAY, 64), turned("ring", [(0.0868, 0.0060), (0.0895, 0.0085), (0.0905, 0.0130), (0.0890, 0.0185), (0.0855, 0.0205), (0.0825, 0.0195)], "metal-aluminum-satin", 64), turned("base", [(0.0835, 0.0160), (0.0720, 0.0165), (0.0700, 0.0180), (0, 0.0180)], LIGHT, 56)], c)
    f = [prism("plate", [(0.0182, 0.050, 0.030, 0.004), (0.0205, 0.050, 0.030, 0.004), (0.0212, 0.049, 0.029, 0.004)], LIGHT, center=(0, 0.016))]
    for i in range(4):
        x = (i - 1.5) * 0.0225; f.append(turned("dial", [(0.0094, 0.0212), (0.0094, 0.0216), (0.0088, 0.0216), (0.0088, 0.0212)], "plastic-black-matte", 24)); place(f[-1], (x, 0.018, 0)); a = 0.9 + 1.7 * i; f.append(place(box("needle", (-0.0005, -0.002, 0.0213), (0.0005, 0.0080, 0.0217), "plastic-black-matte", 0), (x, 0.018, 0), spin=a))
        for k in range(10): f.append(place(place(box("tick", (-0.00025, 0.0068, 0.0213), (0.00025, 0.0086, 0.0215), "plastic-black-matte", 0), spin=k * math.pi / 5), (x, 0.018, 0)))
    f += [prism("window", [(0.0181, 0.040, 0.0060, 0.002), (0.0186, 0.040, 0.0060, 0.002)], "plastic-black-matte", center=(0, -0.034)), box("wheel", (-0.0375, -0.0355, 0.0186), (0.0375, -0.0325, 0.0196), "metal-aluminum-satin", 0.0004)]; p += disc(f, c)
    dome = lathe("meter-glass", [(0.0828, 0.0190), (0.0824, 0.0400), (0.0812, 0.0455), (0.0770, 0.0485), (0.0500, 0.0502), (0, 0.0505)], "glass-clear", segments=56, role="glass"); smooth(dome, 40); place(dome, c, (0, -1, 0))
    # breaker cover with hinge pins, latch, and a small lock loop
    p.append(prism("flap", [(d + 0.0038, 0.062, 0.056, 0.006), (d + 0.0200, 0.060, 0.054, 0.008), (d + 0.0235, 0.056, 0.050, 0.008)], GRAY, wall=True, center=(0.020, 0.012), corner=5)); p.append(rod("hinge", [(-0.040, -d - 0.0100, 0.0705), (0.080, -d - 0.0100, 0.0705)], 0.0042, GRAY, 10, role="shell")); p.append(box("latch", (0.008, -d - 0.0300, -0.054), (0.032, -d - 0.0225, -0.030), "metal-aluminum-satin", 0.0015))
    p.append(rod("loop", [(0.020 + 0.006 * math.cos(a), -d - 0.0305, -0.047 + 0.007 * math.sin(a)) for a in (2 * math.pi * k / 12 for k in range(12))], 0.0013, "steel-galvanized", 6, role="shell", closed=True))
    for x, z in ((-0.102, 0.350), (0.102, 0.350), (-0.102, -0.350), (0.102, -0.350), (-0.102, -0.022)): p += screw((x, -d - 0.0040, z), (0, -1, 0), 0.0050, "metal-aluminum-satin", role="shell")
    p.append(box("hasp", (-0.012, -d - 0.0085, -h + 0.018), (0.012, -d - 0.0030, -h + 0.042), "metal-aluminum-satin", 0.001))
    for x, z, s in ((-0.022, h + 0.001, 1), (0.018, -h - 0.001, -1)): p.append(place(turned("hub", [(0.0360, -0.001), (0.0360, 0.0030), (0.0320, 0.0070), (0.0300, 0.0140), (0.0270, 0.0145)], GRAY, 32), (x, -0.045, z), (0, 0, s)))
    fuse("meter", p)
