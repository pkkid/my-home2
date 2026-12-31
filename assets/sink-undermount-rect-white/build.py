"""White rectangular undermount basin with a floor that rises in a long curve to both sides, and a chrome pop-up drain. The rim touches the underside of the counter."""
from bl.common import *
from bathkit import *

from drain import popup
TOP = 0.130


def build():
    n = 9; R = [(rrect(0.4505, 0.3105, 0.030, n), TOP - 0.010), (rrect(0.4505, 0.3105, 0.030, n), TOP - 0.0004), (rrect(0.4440, 0.3040, 0.030, n), TOP - 0.0004)]        # rim, hidden under the stone
    for z, ix, iy, r in ((0.127, 0, 0, 0.030), (0.118, 0.0010, 0.0005, 0.030), (0.100, 0.0050, 0.0020, 0.031), (0.080, 0.0120, 0.0040, 0.032), (0.062, 0.0240, 0.0065, 0.034), (0.048, 0.0420, 0.0100, 0.036), (0.037, 0.0660, 0.0150, 0.040), (0.030, 0.0900, 0.0230, 0.045), (0.0255, 0.1130, 0.0360, 0.050), (0.0225, 0.1380, 0.0560, 0.055)):
        R.append((rrect(0.4440 - 2 * ix, 0.3040 - 2 * iy, r, n), z))
    R = around(R, (0, 0)); R += drained(*R[-1], (0, 0), 0.0215, 0.0168, 0.065)
    o = loft("basin", [lay(p, z) for p, z in R], "porcelain-white", angle=80); outward(o)
    if sum(p.normal.z * p.area for p in o.data.polygons if p.center.z < 0.06) < 0: o.data.flip_normals()
    popup("drain", (0, 0, 0.0172), "metal-chrome-polished")
