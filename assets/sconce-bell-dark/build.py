"""Wall light: domed dark bronze plate, a short arm, an open ring holder, and a frosted bell that points down. Wall at y=0."""
from bl.common import *
from lampkit import *

DARK, OUT = "metal-bronze-dark", 0.092                     # OUT: from the wall to the middle of the glass


def build():
    plate = turned("plate", [(0.0630, 0), (0.0630, 0.0035), (0.0605, 0.0055), (0.0595, 0.0085), (0.0555, 0.0155), (0.0475, 0.0225), (0.0350, 0.0285), (0.0200, 0.0318), (0.0125, 0.0326), (0.0112, 0.0350), (0.0085, 0.0360)], DARK, segments=40, role="dynamic"); smooth(plate, 32); parts = [place(plate, (0, 0, 0), (0, -1, 0))]
    parts.append(tube("arm", [Vector((0, -0.030, 0)), Vector((0, -0.052, 0.0008)), Vector((0, -0.070, 0.0010)), Vector((0, -OUT, 0.0))], [0.0072, 0.0062, 0.0066, 0.0070], DARK, segments=8, role="dynamic"))
    stem = turned("stem", [(0, 0.0215), (0.0040, 0.0208), (0.0062, 0.0180), (0.0055, 0.0145), (0.0040, 0.0130), (0.0085, 0.0112), (0.0125, 0.0080), (0.0135, 0.0030), (0.0120, -0.0030), (0.0100, -0.0070), (0.0155, -0.0095), (0.0235, -0.0125), (0.0262, -0.0150), (0.0262, -0.0180), (0.0230, -0.0195), (0.0195, -0.0205), (0.0190, -0.0400), (0.0150, -0.0405)], DARK, segments=20, role="dynamic"); smooth(stem, 40); parts.append(place(stem, (0, -OUT, 0)))
    ring = turned("ring", [(0.0330, -0.0370), (0.0372, -0.0372), (0.0398, -0.0390), (0.0408, -0.0415), (0.0405, -0.0445), (0.0380, -0.0460), (0.0345, -0.0455), (0.0330, -0.0370)], DARK, segments=30, role="dynamic"); smooth(ring, 40); parts.append(place(ring, (0, -OUT, 0)))
    for i in range(6):                                      # little posts, with light showing between them
        a = 2 * math.pi * (i + 0.5) / 6; c, s = math.cos(a), math.sin(a); parts.append(rod("post", [Vector((c * 0.0245, s * 0.0245 - OUT, -0.017)), Vector((c * 0.0300, s * 0.0300 - OUT, -0.027)), Vector((c * 0.0358, s * 0.0358 - OUT, -0.039))], 0.0021, DARK, segments=6, role="dynamic"))
    for i in range(3):                                      # thumb screws that hold the glass
        a = 2 * math.pi * i / 3 + 0.5; t = lathe("screw", [(0.0014, 0), (0.0014, 0.004), (0.0034, 0.0042), (0.0038, 0.0065), (0.0030, 0.0085), (0, 0.0088)], DARK, segments=6, role="dynamic"); parts.append(place(t, (math.cos(a) * 0.0395, math.sin(a) * 0.0395 - OUT, -0.0420), (math.cos(a), math.sin(a), 0)))
    fuse("sconce", parts)
    outside = [(0.0318, -0.0385), (0.0320, -0.0470), (0.0338, -0.0510), (0.0372, -0.0560), (0.0393, -0.0640), (0.0404, -0.0780), (0.0412, -0.0950), (0.0422, -0.1120), (0.0440, -0.1280), (0.0470, -0.1420), (0.0515, -0.1550), (0.0565, -0.1645), (0.0602, -0.1692)]
    inside = [(r - 0.0030, z - (0.0004 if i > 9 else 0)) for i, (r, z) in enumerate(outside)]
    g = turned("glass", outside + [(0.0600, -0.1700), (0.0585, -0.1700)] + inside[::-1] + [outside[0]], "glass-frosted-cream", segments=32, role="shell"); smooth(g, 60); place(g, (0, -OUT, 0))
    bulb("bulb", Vector((0, -OUT, -0.045)), (0, 0, -1), size=0.80, segments=14)
