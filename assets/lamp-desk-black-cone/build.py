"""A small black desk lamp: a flat round base with a drum on it, a gooseneck that bends forward, and a deep bell shade with a white inside."""
from bl.common import *
import lampkit
from stem import *


def build():
    P = "plastic-black-satin"; yb = 0.028; parts = [turned("base", [(0, 0), (0.0745, 0), (0.0770, 0.0012), (0.0770, 0.0052), (0.0755, 0.0072), (0.0700, 0.0084), (0.0395, 0.0090)], P, segments=56, angle=28), turned("drum", [(0.0392, 0.0080), (0.0392, 0.0250), (0.0380, 0.0278), (0.0350, 0.0290), (0.0150, 0.0300), (0, 0.0300)], P, segments=44, angle=28)]
    parts.append(turned("collar", [(0.0125, 0.0290), (0.0125, 0.0340), (0.0110, 0.0365), (0.0085, 0.0420), (0.0070, 0.0430)], "plastic-black-matte", segments=20)); parts.append(box("switch", (-0.0085, -0.0290, 0.0288), (0.0085, -0.0185, 0.0325), "plastic-graphite", bevel=0.0016))
    neck = [(0, 0, 0.036), (0, 0.004, 0.12), (0, 0.006, 0.20), (0, 0.003, 0.28), (0, -0.012, 0.345), (0, -0.040, 0.385), (0, -0.074, 0.3920)]; line = smooth_line(neck, 40); parts.append(rod("neck", line, [0.0062 + 0.0004 * (k % 2) for k in range(41)], "plastic-black-matte", segments=12, angle=30))
    d = Vector((0, -0.20, -1)).normalized(); top = Vector((0, -0.086, 0.4000)); out = [(0.0, 0.0), (0.0195, 0.0), (0.0212, 0.0015), (0.0212, 0.034), (0.0225, 0.0365), (0.0290, 0.042), (0.0400, 0.058), (0.0490, 0.079), (0.0555, 0.102), (0.0592, 0.124), (0.0602, 0.1375), (0.0618, 0.1385), (0.0618, 0.1425), (0.0600, 0.1430)]
    parts.append(place(turned("shade", out, P, segments=48, angle=30), top, d)); inside = [(0.0600, 0.1430), (0.0588, 0.1380), (0.0575, 0.124), (0.0538, 0.102), (0.0472, 0.079), (0.0382, 0.0585), (0.0280, 0.045), (0.0205, 0.039), (0, 0.0385)]; parts.append(place(turned("inside", inside, "plastic-white", segments=48, angle=50), top, d)); at = top + d * 0.062
    parts.append(place(turned("holder", [(0.0175, -0.028), (0.0175, -0.001), (0.0160, 0.0), (0.0145, -0.002)], "plastic-white", segments=20), at, d)); g, s = lampkit.bulb("bulb", at, d, size=0.86, segments=20); parts.append(s); parts.append(cord((0, 0.076), 0.016))
    fuse("lamp", parts); middle()
