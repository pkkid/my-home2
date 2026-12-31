"""Small side table: a rustic plank top with clipped corners on thin black steel legs."""
from shapes import *
W, B = "wood-plank-rustic", "metal-black-powder"


def build():
    w, d, c = .255, .19, .035; slab("top", [(-w + c, -d), (w - c, -d), (w, -d + c), (w, d - c), (w - c, d), (-w + c, d), (-w, d - c), (-w, -d + c)], .528, .550, W, edge=.003, strips=[-.06, .07], seed=8); p = []
    for x in (-1, 1): p.append(rod("leg", corner_path([(x * .20, -.145, .528), (x * .215, -.165, .006), (x * .215, .165, .006), (x * .20, .145, .528)], .02), .006, B, 10, role="shell"))
    p += [rod("bar", [(-.2, y, .518), (.2, y, .518)], .006, B, 8, role="shell") for y in (-.145, .145)]; fuse("legs", p)
