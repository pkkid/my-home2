"""Cream ottoman: one plump padded block with a seam below the top, on tapered pale wood legs."""
import loungekit as lk
from shapes import *
F, W = "fabric-suede-cream", "wood-maple"


def build():
    lk.pad("ottoman", (-.365, -.265, .165), (.365, .265, .435), .05, F, 2600, puff=.016, soft_=.006, step=.022, skip=(), shape=lambda p: Vector((p.x, p.y, p.z)))
    box("board", (-.33, -.23, .150), (.33, .23, .170), W, bevel=.002); legs = []
    for x in (-1, 1):
        for y in (-1, 1):
            o = turned("leg", [(0, 0), (.0125, 0), (.0140, .002), (.021, .155), (0, .155)], W, segments=18); o.data.transform(Matrix.Translation((x * .315, y * .215, 0)) @ Matrix.Shear("XY", 4, (-x * .14, -y * .14))); world_uv(ground(o)); legs.append(o)
    fuse("legs", legs)
