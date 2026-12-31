"""Three large picture books, a little out of line."""
import math
from bl.common import *
from book import lying


def build():
    z, parts = 0.0, []
    for key, x, y, turn in (("tide", 0, 0, 0), ("house", 0.004, 0.003, 2.5), ("clay", -0.006, -0.004, -3.5)):
        o = lying(key); o.data.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")); z = max(v.co.z for v in o.data.vertices) + 0.0002; parts.append(o)
    join("books", parts)
