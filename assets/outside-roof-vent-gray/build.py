"""Clean galvanized vent pipe that stands plumb on a roof with a slope of 7 in 12, falling toward -Y. A flat flashing sheet follows the slope, with a cone and a storm collar around the pipe. The origin is the middle of the pipe on the roof surface."""
from bl.common import *
from porchkit import *


def build():
    m, R, L, k = "steel-galvanized", 0.0550, 0.42, 7 / 12; n = 48; slope = lambda x, y, z=0.0: (x, y, y * k + z); p = []
    p.append(turned("pipe", [(R, -0.13), (R, L - 0.0012), (R - 0.0010, L), (R - 0.0030, L), (R - 0.0036, L - 0.0014), (R - 0.0036, L - 0.10)], m, n)); p.append(turned("dark", [(R - 0.0036, L - 0.10), (0, L - 0.10)], "plastic-black-matte", 24)); p.append(turned("seam", [(R, 0.250), (R + 0.0014, 0.251), (R + 0.0014, 0.256), (R, 0.257)], m, n))
    ang = [math.radians(-86.25 + 360 / n * i) for i in range(n)]; plate = [(x, y + 0.03) for x, y in outline(0.165, 0.195, 0.012, 11)]; circ = lambda r: [(r * math.cos(a), r * math.sin(a)) for a in ang]
    low = 0.092; cone = [slope(*q, z=0.0040) for q in circ(low)]; p.append(loft_("flashing", [[slope(x, y, -0.003) for x, y in plate], [slope(x, y, 0.0022) for x, y in plate], [slope(*q, z=0.0026) for q in circ(low + 0.012)], cone, [(x, y, 0.066 + (y * k) * 0.5) for x, y in circ(R + 0.011)], [(x, y, 0.088) for x, y in circ(R + 0.0030)], [(x, y, 0.100) for x, y in circ(R + 0.0012)]], m, angle=40))
    p.append(turned("collar", [(R + 0.0008, 0.128), (R + 0.0040, 0.124), (R + 0.0250, 0.101), (R + 0.0262, 0.0985), (R + 0.0245, 0.0990), (R + 0.0020, 0.1200)], m, n)); p.append(turned("sealant", [(R + 0.0040, 0.1240), (R + 0.0030, 0.1300), (R, 0.1330)], "plastic-black-matte", n))
    p.append(place(box("clamp", (-0.010, -R - 0.012, 0.1035), (0.010, -R - 0.004, 0.1130), m, 0.001), spin=0.9)); fuse("vent", p)
