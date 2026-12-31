"""Bedside lamp: a turned post in glossy black, slim at the bottom and full at the shoulder, on a wide round foot, under a plain cream cone shade."""
from bl.common import *
from lightkit import *
BLACK = "lacquer-black-gloss"


def build():
    post = [(0, 0), (.0630, 0), (.0648, .0012), (.0652, .0040), (.0648, .0068), (.0632, .0082), (.0605, .0088), (.0598, .0100), (.0600, .0118), (.0580, .0150), (.0520, .0190), (.0420, .0235), (.0320, .0285), (.0240, .0345), (.0185, .0420), (.0152, .0510), (.0138, .0610), (.0140, .0690), (.0156, .0715), (.0190, .0728), (.0204, .0755), (.0204, .0785), (.0190, .0812), (.0156, .0825), (.0132, .0845), (.0126, .0890),
            (.0128, .0980), (.0138, .1120), (.0156, .1320), (.0182, .1580), (.0212, .1860), (.0242, .2140), (.0268, .2400), (.0284, .2600), (.0290, .2760), (.0284, .2880), (.0264, .2970), (.0230, .3040), (.0186, .3085), (.0160, .3105), (.0158, .3125), (.0186, .3140), (.0200, .3165), (.0200, .3190), (.0184, .3215), (.0150, .3230), (.0122, .3250), (.0108, .3300), (.0100, .3400), (.0098, .3520), (.0104, .3620), (.0130, .3680), (.0136, .3700), (.0130, .3720), (.0090, .3735)]
    o = lathe("post", post, BLACK, segments=44, role="dynamic"); smooth(o, 32); world_uv(o)
    zs = .4340; metal = [turned("stem", [(.0046, .372), (.0046, zs - .040)], "metal-brass", segments=14, role="dynamic")] + socket((0, 0, zs), mat="metal-brass"); bulb("bulb", (0, 0, zs + .002), size=.96)
    top = .6180; metal += [harp(.3930, top + .0004, width=.050, mat="metal-brass")] + spider(top, (.0880, .0880), mat="metal-brass", corners=False, dip=.006)
    cap = turned("cap", [(.0028, .6160), (.0040, .6200), (.0072, .6210), (.0085, .6235), (.0085, .6265), (.0072, .6300), (.0040, .6330), (0, .6338)], "metal-brass", segments=20, role="dynamic"); smooth(cap, 40); metal.append(cap)
    lo, hi, r0, r1 = .3850, .6350, .1445, .0850; R = lambda z: r0 + (r1 - r0) * (z - lo) / (hi - lo); n = 56
    ring = lambda z, e=0: [((R(z) + e) * math.cos(2 * math.pi * k / n + math.pi / 2), (R(z) + e) * math.sin(2 * math.pi * k / n + math.pi / 2), z) for k in range(n)]
    shell("shade", [ring(lo + (hi - lo) * i / 6) for i in range(7)], "fabric-shade-ivory", thick=.0011, wrap=True, angle=42); trim = []
    for zz in ((lo, lo + .0050, lo + .0100), (hi - .0100, hi - .0050, hi)):   # the cloth turned over the wire at both ends
        trim.append(shell("hem", [ring(q, .0007) for q in zz], "fabric-shade-ivory", thick=.0009, wrap=True))
        z = zz[0] + .0004 if zz[0] == lo else zz[2] - .0004; c = [Vector(p) for p in ring(z, -.0002)][::2]; trim.append(hoop("edge", c, .0015, "fabric-shade-ivory"))
    a = math.pi / 2; pts = [Vector(((R(z) + .0003) * math.cos(a), (R(z) + .0003) * math.sin(a), z)) for z in (lo, (lo + hi) / 2, hi)]; s = rod("seam", pts, .0010, "fabric-shade-ivory", segments=5); trim.append(s)
    fuse("shade-hems", trim); fuse("metal", metal)
