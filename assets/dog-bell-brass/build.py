"""A small brass bell that the dog rings with its nose: it hangs from a white strap of spring steel that is screwed to the door frame and bows out into the room. Wall at y=0, floor at z=0."""
from bl.common import *
from bathkit import *
B, W = "metal-brass-polished", "paint-trim-white"


def build():
    line = [(-.0011, .080), (-.0011, .100), (-.0016, .112), (-.0060, .1195), (-.0150, .1220), (-.0300, .1190), (-.0450, .1080), (-.0570, .0920), (-.0640, .0740), (-.0670, .0580), (-.0675, .0520)]; P = line
    Q = []                                                      # the bow in short straight pieces, rounded off
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(5):
            t = k / 5; Q.append(tuple(.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a, b, c, d)))
    Q.append(P[-1]); w, h = .0085, .0009; rows = []
    for i, (y, z) in enumerate(Q):
        (ya, za), (yb, zb) = Q[max(i - 1, 0)], Q[min(i + 1, len(Q) - 1)]; l = math.hypot(yb - ya, zb - za); n = (-(zb - za) / l, (yb - ya) / l); rows.append([(x, y + n[0] * e, z + n[1] * e) for x, e in ((-w, -h), (w, -h), (w, h), (-w, h))])
    strap = loft("strap", rows, W, first=True, last=True, role="dynamic", angle=40)
    screws = [turned("screw", [(0, .0016), (.0026, .0013), (.0034, .0004), (.0035, 0)], "metal-nickel-brushed", 14, at=(0, -.0020, z), toward=(0, -1, 0)) for z in (.086, .098)]
    # The bell: a loop through the strap, a crown, a flared mouth with a thick lip, and the clapper
    y = -.0675; bell = turned("bell", [(0, .0480), (.0030, .0478), (.0036, .0450), (.0030, .0432), (.0060, .0424), (.0098, .0400), (.0112, .0360), (.0118, .0290), (.0132, .0225), (.0160, .0175), (.0170, .0150), (.0166, .0138), (.0150, .0142), (.0120, .0215), (.0104, .0290), (.0098, .0360), (.0050, .0395), (0, .0400)], B, 36, at=(0, y, 0))
    ring = rod("ring", [(.0042 * math.cos(a), y, .0510 + .0042 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 21)], .0009, B, 8, caps=False)
    clapper = turned("clapper", [(0, .0380), (.0008, .0380), (.0009, .0190), (.0034, .0170), (.0040, .0140), (.0030, .0112), (0, .0100)], B, 16, at=(0, y, 0)); fuse("bell", [strap, *screws, bell, ring, clapper], "dynamic")
