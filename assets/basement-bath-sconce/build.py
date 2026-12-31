"""Wall light: dark bronze arm on a tall plate, cream glass bell facing up."""
from lowerkit import *
from lampkit import bulb


D = "metal-bronze-dark"


def build():
    y = -0.095; p = [box("plate", (-0.040, -0.012, -0.150), (0.040, 0, 0.030), D, 0.005, role="dynamic"), box("plate2", (-0.030, -0.018, -0.138), (0.030, -0.010, 0.018), D, 0.005, role="dynamic")]
    p.append(rod("arm", bend([(0, -0.014, -0.085), (0, -0.045, -0.105), (0, -0.080, -0.085), (0, y, -0.040)], 6), 0.0075, D, segments=10)); p.append(rod("leaf", bend([(0, -0.016, -0.02), (0, -0.045, -0.045), (0, -0.062, -0.075)], 5), 0.0045, D, segments=8))
    p.append(place(turned("cup", [(0, -0.045), (0.012, -0.044), (0.010, -0.034), (0.022, -0.024), (0.038, -0.010), (0.041, 0.0), (0.037, 0.002), (0.030, -0.006), (0, -0.010)], D, segments=30, role="dynamic"), (0, y, 0)))
    fuse("sconce", p); out = [(0.030, -0.004), (0.036, 0.012), (0.040, 0.040), (0.044, 0.075), (0.052, 0.108), (0.064, 0.132), (0.0765, 0.148)]; inn = [(r - 0.003, z) for r, z in out]
    g = turned("glass", out + [(0.0755, 0.1495)] + inn[::-1] + [out[0]], "glass-frosted-cream", segments=36, role="shell"); smooth(g, 60); place(g, (0, y, 0)); bulb("bulb", Vector((0, y, 0.004)), (0, 0, 1), size=0.80, segments=14)
