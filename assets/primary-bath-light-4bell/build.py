"""Bath light: a round chrome bar with ribbed ends on a round plate, four cups, four frosted bells that open downward. Wall at y=0, z=0 is the middle of the bar."""
from bl.common import *
from bathkit import *
from bulbs import bulb
C, G, Y = "metal-chrome-polished", "glass-frosted-white", -.105


def build():
    e = .435; end = [(.0085, 0), (.0125, .001), (.0125, .006), (.0095, .008), (.0095, .012), (.0140, .014), (.0140, .020), (.0095, .023), (.0120, .029), (.0100, .036), (0, .040)]
    P = [rod("bar", [(-e, Y, 0), (0, Y, 0), (e, Y, 0)], .0085, C, 18), turned("plate", [(.058, 0), (.058, .004), (.052, .010), (.034, .016), (.020, .022), (.012, .032), (.011, -Y)], C, 48, toward=(0, -1, 0)), turned("hub", [(.0145, -.025), (.0165, -.022), (.0165, -.012), (.0125, -.010), (.0125, .010), (.0165, .012), (.0165, .022), (.0145, .025)], C, 28, at=(0, Y, 0), toward=(1, 0, 0))]; glass = []; pairs = []
    for s in (-1, 1): P.append(turned("end", end, C, 28, at=(s * e, Y, 0), toward=(s, 0, 0)))
    for x in (-.345, -.115, .115, .345):
        P += [turned("cup", [(0, -.012), (.011, -.004), (.011, .012), (.016, .016), (.023, .024), (.027, .036), (.0275, .048), (.026, .050), (.0200, .050), (.0200, .040), (0, .040)], C, 32, at=(x, Y, 0), toward=(0, 0, -1)), turned("socket", [(.0150, .038), (.0150, .062), (.0120, .063)], "plastic-white", 18, at=(x, Y, 0), toward=(0, 0, -1))]
        out = [(.0235, .036), (.0290, .042), (.0350, .054), (.0390, .072), (.0420, .095), (.0470, .120), (.0560, .142), (.0690, .158), (.0745, .164)]; ins = [(r - .0035, z + .0010) for r, z in out[::-1]]
        glass.append(turned("glass", out + [(.0735, .1665)] + ins, G, 40, role="shell", angle=60, at=(x, Y, 0), toward=(0, 0, -1))); pairs.append(bulb("bulb", (x, Y, -.066), (0, 0, -1), size=.85, segments=14))
    fuse("frame", P, "dynamic"); fuse("shades", glass, "shell"); fuse("bulb", [a for a, _ in pairs], "light"); fuse("bulb-base", [q for _, q in pairs], "dynamic")
