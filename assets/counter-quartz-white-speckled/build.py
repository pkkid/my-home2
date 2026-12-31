"""White quartz counter for the hall bath: eased edges, a rectangular cut-out for the sink, and a splash along the wall. Its underside is z=0."""
from bl.common import *
from bathkit import *

STONE, W, D, T = "quartz-white-speckled", 1.23, 0.59, 0.030
SINK = (-0.045, -0.020)                                      # middle of the cut-out, matches where the layout puts the sink


def build():
    top = slab("top", rrect(W, D, 0.003), [rrect(0.437, 0.297, 0.019, cx=SINK[0], cy=SINK[1])], 0, T, STONE, ease=0.0028)
    splash = box("splash", (-W / 2 + 0.0005, D / 2 - 0.0195, T - 0.0002), (W / 2 - 0.0005, D / 2, 0.155), STONE, bevel=0.002)
    fuse("counter", [top, splash])
