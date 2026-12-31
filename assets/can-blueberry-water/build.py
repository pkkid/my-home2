"""Can of blueberry sparkling water, original design. Its parts are those of can-citrus-soda."""
from groceries import *


def build():
    can("can-art-blueberry"); o = lathe("drink", [(0.0, 0.0960), (0.0312, 0.0960)], "drink-blueberry", segments=24, role="dynamic"); o.data.polygons[0].normal.z < 0 and o.data.flip_normals()
