"""Black molded ledge: a flat top with a small step, a hollow that swings out to a lip at the bottom. Back at y=0.045."""
from bl.common import *
from bathkit import *


def build():
    W, D = 0.59, 0.09; prof = [(0.010, 0.0), (0.0025, 0.0), (0.0006, 0.0010), (0.0, 0.0028), (0.0, 0.0058), (0.0012, 0.0078), (0.0040, 0.0086), (0.0046, 0.0100), (0.0050, 0.0125), (0.0062, 0.0165), (0.0085, 0.0205), (0.0118, 0.0240), (0.0140, 0.0270), (0.0150, 0.0300), (0.0150, 0.0318), (0.0190, 0.0322), (0.0194, 0.0330), (0.0196, 0.0376), (0.0204, 0.0394), (0.0222, 0.0400)]
    ring = lambda i, z: [(-W / 2 + i, D / 2, z), (-W / 2 + i, -D / 2 + i, z), (W / 2 - i, -D / 2 + i, z), (W / 2 - i, D / 2, z)]; o = loft("ledge", [ring(i, z) for i, z in prof], "paint-ledge-black", wrap=False, first=True, last=True, angle=30)
    s = sum(p.normal.y * p.area for p in o.data.polygons if abs(p.normal.y) > 0.5)
    o.data.flip_normals() if s > 0 else None
    for p in o.data.polygons:
        if (p.center.z < 1e-4 and p.normal.z > 0) or (p.center.z > 0.0399 and p.normal.z < 0): p.flip()
    harden(o, 30); world_uv(o); back = box("back", (-W / 2 + 0.003, D / 2 - 0.004, 0.001), (W / 2 - 0.003, D / 2 - 0.0005, 0.0315), "paint-ledge-black", bevel=0)
    fuse("ledge", [o, back])
