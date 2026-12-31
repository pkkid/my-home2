"""Bath light: a beveled mirror plate with cut corners, a chrome bar, and three ribbed frosted bowls in chrome rims, open at the top. Wall at y=0, z=0 is the middle of the bowls."""
from bl.common import *
from bathkit import *

from bulbs import bulb
C, G = "metal-chrome-polished", "glass-frosted-white"; XS = (-0.290, 0.0, 0.300); Y, R = -0.108, 0.0850; RIM = 0.036


def build():
    w, h, c = 0.870, 0.130, 0.040; cut = lambda i: [(x, z) for x, z in ((-w / 2 + c + i * 0.41, -h / 2 + i), (w / 2 - c - i * 0.41, -h / 2 + i), (w / 2 - i, -h / 2 + c + i * 0.41), (w / 2 - i, h / 2 - c - i * 0.41), (w / 2 - c - i * 0.41, h / 2 - i), (-w / 2 + c + i * 0.41, h / 2 - i), (-w / 2 + i, h / 2 - c - i * 0.41), (-w / 2 + i, -h / 2 + c + i * 0.41))]
    p = loft("plate", [[(x, y, z - 0.012) for x, z in cut(i)] for i, y in ((0, 0), (0, -0.0030), (0.0006, -0.0036), (0.0180, -0.0062))], "metal-mirror-bevel", last=True, role="dynamic", angle=5, flat=True)
    if sum(q.normal.y * q.area for q in p.data.polygons) > 0: p.data.flip_normals()
    edge = loft("edge", [[(x, y, z - 0.012) for x, z in cut(-0.0004)] for y in (0, -0.0028)], "glass-edge-aqua", role="dynamic", flat=True); edge.data.flip_normals() if sum(q.normal.x * q.center.x for q in edge.data.polygons) < 0 else None
    parts = [p, edge, turned("bar", [(0.0060, -0.330), (0.0060, 0.340)], C, segments=16, at=(0, -0.0200, RIM - 0.010), toward=(1, 0, 0))]
    for x in (-0.145, 0.150): parts.append(turned("post", [(0.0150, 0), (0.0155, 0.0015), (0.0145, 0.0040), (0.0080, 0.0065), (0.0065, 0.0100), (0.0065, 0.0200)], C, segments=24, at=(x, -0.0045, RIM - 0.010), toward=(0, -1, 0)))
    for x in (-0.330, 0.340): parts.append(turned("end", [(0.0060, -0.004), (0.0092, -0.003), (0.0100, 0.002), (0.0080, 0.007), (0, 0.009)], C, segments=20, at=(x, -0.0200, RIM - 0.010), toward=(1 if x > 0 else -1, 0, 0)))
    bulbs, bowls = [], []
    for x in XS:
        parts.append(turned("rim", [(R - 0.0030, RIM - 0.0030), (R + 0.0010, RIM - 0.0052), (R + 0.0036, RIM - 0.0036), (R + 0.0046, RIM), (R + 0.0036, RIM + 0.0036), (R + 0.0010, RIM + 0.0050), (R - 0.0020, RIM + 0.0044), (R - 0.0034, RIM + 0.0010), (R - 0.0030, RIM - 0.0030)], C, segments=64, at=(x, Y, 0))); parts.append(rod("arm", spline([(x, -0.0060, RIM - 0.012), (x, -0.0160, RIM - 0.010), (x, -0.0240, RIM - 0.002)], 8, closed=False), 0.0060, C, 12))
        parts.append(turned("holder", [(0.0190, 0.0), (0.0200, 0.0020), (0.0190, 0.0100), (0.0150, 0.0130)], C, segments=24, at=(x, -0.0060, 0.0080), toward=(0, -1, 0))); prof = [(R - 0.0010, RIM), (R - 0.0012, RIM - 0.006), (R - 0.0030, RIM - 0.016), (R - 0.0090, RIM - 0.028), (R - 0.0190, RIM - 0.041), (R - 0.0330, RIM - 0.053), (R - 0.0490, RIM - 0.062), (R - 0.0600, RIM - 0.0655), (R - 0.0665, RIM - 0.0690), (R - 0.0700, RIM - 0.0750), (R - 0.0745, RIM - 0.0790), (R - 0.0800, RIM - 0.0808), (0.0, RIM - 0.0812)]
        q = spline([(r, 0, z) for r, z in prof], 34, closed=False); rib = [(r + (0.0012 if i % 2 and 2 < i < 24 else 0), z) for i, (r, _, z) in enumerate(q) if i < 25 or i % 2 == len(q) % 2 - 1 or i == len(q) - 1]; inner = [(max(r - 0.0030, 0), z + (0.0030 if r < 0.05 else 0.0012)) for r, _, z in q[::5]][::-1]; bowls.append(turned("bowl", rib + [(0, inner[0][1])] + inner[1:] + [(R - 0.0010, RIM)], G, segments=38, role="shell", at=(x, Y, 0), angle=60)); bulbs.append((x, -0.0400, 0.0080))
    fuse("frame", parts, "dynamic"); fuse("bowls", bowls, "shell"); pairs = [bulb("bulb", b, toward=(0, -1, 0), size=0.72, segments=16) for b in bulbs]; fuse("bulb", [a for a, _ in pairs], "light"); fuse("bulb-base", [b for _, b in pairs], "dynamic")
