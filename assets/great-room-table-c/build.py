"""Round walnut side table that reaches over a sofa: a slanted flat post on a long oval foot."""
from shapes import *
W = "wood-walnut-mahogany"


def build():
    ring = [(.245 * math.cos(a), .245 * math.sin(a)) for a in (2 * math.pi * k / 72 for k in range(72))]; slab("top", ring, .577, .600, W, edge=.004, strips=[-.14, -.05, .04, .13], seed=2, under=.014)
    foot = [(.13 * math.copysign(1, math.cos(a)) + .110 * math.cos(a), .115 * math.sin(a) + .06) for a in (2 * math.pi * (k + .5) / 48 for k in range(48))]; slab("foot", foot, 0, .032, W, edge=.006, seed=5); p = [bar("post", [(0, .125, .028), (0, .02, .578)], [.090, .080], [.030, .026], W, across=(1, 0, 0), r=.008, seed=3, ease=0), box("plate", (-.06, -.05, .562), (.06, .07, .5775), W, .003)]; fuse("post", p)
