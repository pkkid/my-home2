"""Small flush dome: a white ring, frosted white glass, and one bulb. Ceiling at z=0."""
from bl.common import *
from hallkit import *



def build():
    W = "paint-trim-white"; base = turned("base", [(0.120, 0.0), (0.1270, -0.0004), (0.1280, -0.0030), (0.1275, -0.0160), (0.1262, -0.0200), (0.1235, -0.0222), (0.1205, -0.0216), (0.1190, -0.0190), (0.1186, -0.0040), (0.0, -0.0040)], W, segments=64)
    arc = [(0.1180 * math.cos(t) ** 0.86, -0.0170 - 0.0700 * math.sin(t)) for t in (math.pi / 2 * i / 16 for i in range(17))]; arc[-1] = (0.0, -0.0870); inside = [(max(r - 0.0030, 0), z + 0.0030) for r, z in arc]; dome = turned("dome", arc + inside[::-1], "glass-frosted-white", segments=56, angle=60); knob = turned("knob", [(0.0, -0.1000), (0.0040, -0.0990), (0.0062, -0.0955), (0.0055, -0.0920), (0.0040, -0.0900), (0.0095, -0.0880), (0.0100, -0.0862), (0.0070, -0.0852)], "metal-nickel-brushed", segments=20)
    sock = turned("socket", [(0.0, -0.034), (0.0150, -0.034), (0.0162, -0.031), (0.0168, -0.004), (0.0180, -0.002), (0.0180, 0.002), (0.0150, 0.002)], "plastic-ivory-gloss", segments=24); at, v = Vector((-0.030, 0, -0.030)), Vector((1, 0, -0.10)); place(sock, at, v); foot = box("foot", (-0.060, -0.018, -0.046), (-0.038, 0.018, -0.0035), W, 0.002); g, c = bulb("bulb", at, v, 0.80, 24); fuse("base", [base, sock, foot, c, knob])
