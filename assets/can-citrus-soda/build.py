"""Can of green citrus soda, the owner's usual, in its retro look (their decision). can: the closed body with a real opening. mouth: the scored piece that folds in. tab: the pull tab. drink: the soda inside."""
from groceries import *


def build():
    can("can-art-citrus"); o = lathe("drink", [(0.0, 0.0960), (0.0312, 0.0960)], "drink-citrus", segments=24, role="dynamic"); o.data.polygons[0].normal.z < 0 and o.data.flip_normals()
