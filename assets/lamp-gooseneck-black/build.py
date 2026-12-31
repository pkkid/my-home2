"""A desk lamp on a round wood base. Its bulb is a frosted globe whose front half is painted black, so the light goes back to the wall."""
from bl.common import *
from stem import *


def build():
    parts, at, d = stand(0.418, 34); R = 0.0475; c = 0.0665              # radius of the globe and how far its middle hangs below the socket
    neck = [(0.0128, -0.006), (0.0132, 0.002), (0.0160, 0.010), (0.0230, 0.0205)]; a0 = math.asin(0.0290 / R)
    ball_ = [(R * math.sin(a), c - R * math.cos(a)) for a in (a0 + (math.pi - a0) * k / 18 for k in range(19))]; ball_[-1] = (0, c + R); g = lathe("bulb", neck + ball_, "bulb-warm", segments=36, role="light"); smooth(g, 60); place(g, at, d)
    cap = [((R + 0.0007) * math.sin(a), c - (R + 0.0007) * math.cos(a)) for a in (math.radians(86) + math.radians(94) * k / 11 for k in range(12))]; cap[-1] = (0, c + R + 0.0007); o = turned("cap", [(R - 0.0002, cap[0][1])] + cap, "plastic-black-satin", segments=36, angle=60); place(o, at, d)
    fuse("lamp", parts + [o, cord((0, 0.073), 0.014)]); middle()
