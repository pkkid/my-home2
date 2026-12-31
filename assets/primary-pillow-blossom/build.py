"""A bed pillow that leans on the one behind it."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "primary-kit"))
from primkit import *


import bedding


def build():
    wall = box("wall", (-1, .20, 0), (1, .30, 1.4), "fabric-cotton-white", 0); bedding.pillow("pillow", .92, .50, "fabric-white-blossom-gray", 6400, bedding.lean(0, .02, .84, 72), hits=[wall], seed=5, thick=.19, floor=.602, slack=.034); bpy.data.objects.remove(wall); middle()
