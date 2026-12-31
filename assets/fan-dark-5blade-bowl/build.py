"""A dark ceiling fan that sits against the ceiling, with a deep frosted bowl and a small finial. Everything that turns is one object, `spin`. Origin: on the ceiling."""
from famkit import *


DARK, WOOD = "metal-bronze-dark", "wood-black-brown-foil"


def blade():
    """Seen from above: narrow at the iron, widest near the end, the tip cut in a slant with round corners."""
    up = [(0.170, 0.040), (0.176, 0.0465), (0.186, 0.0500), (0.300, 0.0575), (0.420, 0.0640), (0.540, 0.0685), (0.590, 0.0690), (0.622, 0.0640), (0.638, 0.0520), (0.6435, 0.0360)]; low = [(0.638, 0.0060), (0.6260, -0.0230), (0.606, -0.0480), (0.580, -0.0610), (0.540, -0.0660), (0.420, -0.0625), (0.300, -0.0565), (0.186, -0.0495), (0.176, -0.0460), (0.170, -0.0400)]
    tip = smooth_line(up[6:] + low[:5], 24); ring = [Vector(p) for p in (up[:6] + tip + low[5:])][::-1]; o = slab("blade", [(p.x, p.y) for p in ring], -0.003, 0.003, WOOD, edge=0.0014, steps=1, role="dynamic", seed=3); return o


def build():
    fixed = [turned("ceiling-plate", [(0.0850, 0), (0.0865, -0.003), (0.0865, -0.022), (0.0840, -0.026), (0.0700, -0.028), (0.0700, -0.040)], DARK, segments=40)]
    fixed.append(turned("light-kit", [(0.050, -0.1360), (0.0900, -0.1380), (0.0960, -0.1410), (0.0960, -0.1490), (0.1000, -0.1520), (0.1380, -0.1560), (0.1475, -0.1590), (0.1490, -0.1620), (0.1490, -0.1680), (0.1465, -0.1705), (0.1300, -0.1710), (0.0100, -0.1710), (0.0042, -0.1740), (0.0042, -0.2850)], DARK, segments=44, angle=32))
    outside = [(0.1440, -0.1690), (0.1452, -0.1760), (0.1450, -0.1880), (0.1425, -0.2050), (0.1365, -0.2230), (0.1260, -0.2400), (0.1105, -0.2550), (0.0900, -0.2675), (0.0660, -0.2765), (0.0400, -0.2820), (0.0160, -0.2843), (0.0060, -0.2846)]; inside = [(max(r - 0.0040, 0.0055), z + 0.0036 * min(1, i / 4)) for i, (r, z) in enumerate(outside)]
    bowl = turned("bowl", [(0.1420, -0.1676)] + outside + inside[::-1] + [(0.1420, -0.1676)], "glass-frosted-white", segments=56); smooth(bowl, 70)
    fixed.append(turned("finial", [(0.0050, -0.2790), (0.0205, -0.2815), (0.0215, -0.2840), (0.0200, -0.2870), (0.0130, -0.2900), (0.0085, -0.2930), (0.0072, -0.2960), (0.0088, -0.2990), (0.0090, -0.3025), (0.0062, -0.3065), (0.0030, -0.3090), (0, -0.3098)], DARK, segments=22, angle=45))
    g = lathe("bulb-1", [(0.0101, -0.0016), (0.0123, 0.0088), (0.0160, 0.0184), (0.0205, 0.0288), (0.0232, 0.0376), (0.0240, 0.0448), (0.0230, 0.0520), (0.0197, 0.0592), (0.0136, 0.0652), (0.0067, 0.0685), (0, 0.0693)], "bulb-warm", segments=20, role="light"); smooth(g, 60); place(g, (0.040, 0, -0.1960), (0.55, 0, -0.62)); sock = turned("socket", [(0, -0.026), (0.0135, -0.026), (0.0150, -0.022), (0.0150, 0), (0.0120, 0.001)], "plastic-white", segments=16, role="dynamic"); fixed.append(place(sock, (0.040, 0, -0.1960), (0.55, 0, -0.62))); fuse("fan-fixed", fixed)
    motor = turned("motor", [(0.0700, -0.0345), (0.1040, -0.0350), (0.1230, -0.0385), (0.1300, -0.0450), (0.1310, -0.0520), (0.1310, -0.0860), (0.1330, -0.0880), (0.1330, -0.0930), (0.1310, -0.0950), (0.1300, -0.1040), (0.1220, -0.1150), (0.1040, -0.1240), (0.0800, -0.1290), (0.0600, -0.1300)], DARK, segments=52, angle=32, role="dynamic"); parts = [motor]; z = -0.1085; tilt = Matrix.Rotation(math.radians(-12), 4, "X")
    for i in range(5):
        b = blade(); b.data.transform(tilt); shift(b, (0, 0, z)); arm = [bar("iron", [(0.100, 0, z - 0.014), (0.128, 0, z - 0.0135), (0.150, 0, z - 0.0085), (0.172, 0, z - 0.0062)], [0.044, 0.034, 0.028, 0.034], [0.0060, 0.0065, 0.0060, 0.0044], DARK, across=(0, 1, 0), r=0.002, corner=1, role="dynamic")]
        leaf = slab("iron-leaf", [(0.166, -0.016), (0.186, -0.030), (0.212, -0.038), (0.232, -0.036), (0.240, -0.028), (0.246, -0.012), (0.262, 0.0), (0.246, 0.012), (0.240, 0.028), (0.232, 0.036), (0.212, 0.038), (0.186, 0.030), (0.166, 0.016)], -0.0070, -0.0031, DARK, edge=0.0010, steps=1, role="dynamic"); arm.append(leaf); arm += [place(turned("screw", [(0, 0.0022), (0.0030, 0.0018), (0.0045, 0.0004), (0.0045, 0)], DARK, segments=10, role="dynamic"), (x, y, -0.0070), (0, 0, -1)) for x, y in ((0.222, -0.024), (0.222, 0.024), (0.248, 0.0))]
        for o in arm[1:]: o.data.transform(tilt); shift(o, (0, 0, z))
        for o in [b] + arm: o.data.transform(Matrix.Rotation(2 * math.pi * i / 5 + 0.35, 4, "Z")); parts.append(o)
    fuse("spin", parts)
