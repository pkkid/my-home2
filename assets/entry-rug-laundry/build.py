"""Dark plum runner with LAUNDRY woven in cream."""
from shapes import *


def build():
    W, D = 0.60, 0.25; o = slab("rug", rounded([(-W, -D), (W, -D), (W, D), (-W, D)], 0.012), 0, 0.008, "entry-rug-laundry", edge=0.0025); uv = o.data.uv_layers[0].data
    for l in o.data.loops: v = o.data.vertices[l.vertex_index].co; uv[l.index].uv = ((v.x + W) / (2 * W), (v.y + D) / (2 * D))
