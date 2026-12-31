"""A large dark desk mat with a sewn edge. The picture on it covers it exactly once."""
from bl.common import *
from famkit import *


def build():
    W, D, T = 0.80, 0.30, 0.0036; pts = rounded([(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)], 0.012, 6); o = slab("mat", pts, 0, T, "mat-desk-wave", edge=0.0012, steps=2)
    for p in o.data.polygons:
        for l in p.loop_indices: v = o.data.vertices[o.data.loops[l].vertex_index].co; o.data.uv_layers[0].data[l].uv = (0.5 + v.x / W * 0.998, 0.5 + v.y / D * 0.998)
    edge = rounded([(-W / 2 + 0.0012, -D / 2 + 0.0012), (W / 2 - 0.0012, -D / 2 + 0.0012), (W / 2 - 0.0012, D / 2 - 0.0012), (-W / 2 + 0.0012, D / 2 - 0.0012)], 0.011, 4)
    rod("binding", [(x, y, T - 0.0004) for x, y in edge], 0.0011, "fabric-thread-slate", segments=6, closed=True)
