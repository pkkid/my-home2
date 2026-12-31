"""Half round hall table in dark cherry: a molded top, a curved apron with a string of inlay, and four slim square legs. Its flat side is the back, at +y."""
from shapes import *
W, L = "wood-cherry-umber", "wood-boxwood"; R, D = .36, .32


def build():
    f = lambda r, d, n=40: [(r * math.cos(a), .16 + d * math.sin(a)) for a in (math.pi + math.pi * k / n for k in range(n + 1))]; slab("top", f(R, D), .690, .712, W, edge=.007, strips=[-.05, .06], seed=3, steps=3); slab("lip", f(R - .016, D - .016), .680, .6905, W, edge=.003, seed=5); p = []
    out, inn = f(R - .030, D - .030), f(R - .048, D - .048); rings = [[(a[0], a[1], .600), (a[0], a[1], .6805), (b[0], b[1], .6805), (b[0], b[1], .600)] for a, b in zip(out, inn)]; p.append(loft("apron", rings, W, seed=2)); p.append(board("rear", (-R + .035, .142, .600), (R - .035, .158, .6805), W, "x", .002, 7))
    line = [(x * 1.0025, .16 + (y - .16) * 1.003, .607) for x, y in out]; p.append(ribbon("inlay", line, .004, .0016, L, up=(0, 0, 1), bevel=.0003))
    for a in (math.pi + .045, math.pi + 1.02, 2 * math.pi - 1.02, 2 * math.pi - .045): x, y = (R - .042) * math.cos(a), .16 + (D - .042) * math.sin(a) - (.018 if abs(math.sin(a)) < .2 else 0); p.append(bar("leg", [(x, y, .681), (x, y, .60), (x, y, .10), (x, y, 0)], [.036, .036, .021, .018], [.036, .036, .021, .018], W, across=(1, 0, 0), r=.003, seed=int(a * 9), ease=0))
    fuse("base", p)
