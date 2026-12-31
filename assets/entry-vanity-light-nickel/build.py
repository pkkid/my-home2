"""Bath light: a brushed nickel bar on a round plate, three clear glass bells that open downward, each with a clear bulb. Wall at y=0, z=0 at the bar."""
from shapes import *
from bulbs import bulb


def build():
    M = "metal-nickel-brushed"; Y = -0.125; p = [place(turned("plate", [(0, 0), (0.060, 0), (0.060, 0.006), (0.052, 0.014), (0.020, 0.020), (0, 0.021)], M, 40), (0, 0, 0), (0, -1, 0)), rod("arm", [(0, -0.015, 0), (0, Y, 0)], 0.0085, M, 14), rod("bar", [(-0.215, Y, 0), (0.215, Y, 0)], 0.0080, M, 14)]; g, b = [], []
    for x in (-0.195, 0, 0.195):
        p.append(place(turned("cup", [(0, 0.030), (0.010, 0.030), (0.013, 0.022), (0.013, 0.010), (0.024, 0.004), (0.0275, -0.010), (0.0275, -0.034), (0.0245, -0.034), (0.0245, -0.030), (0, -0.030)], M, 30), (x, Y, 0))); out = smooth_line([(0.0280, -0.030), (0.0300, -0.050), (0.0400, -0.085), (0.0500, -0.120), (0.0570, -0.150)], 12); g.append(place(turned("glass", out + [(r - 0.0022, z) for r, z in out[::-1]] + [out[0]], "glass-clear", 32, angle=60, role="glass"), (x, Y, 0)))
        a, c = bulb("bulb", (x, Y, -0.040), (0, 0, -1), 0.75, 16); b.append(a); p.append(c)
    for o in p: o["role"] = "dynamic"
    fuse("frame", p); o = fuse("shades", g); o["role"] = "glass"; o = fuse("bulbs", b); o["role"] = "light"
