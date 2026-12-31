"""The black wall shelf with a chrome wire rack hanging under it. Height 0 is the underside of the board, the rack hangs below. Glasses hang by the foot between pairs of wires."""
from bl.common import *
from tablekit import *


SLOTS = (-0.120, 0.0, 0.120)


def build():
    fuse("shelf", [board("shelf", (-0.230, -0.070, 0), (0.230, 0.070, 0.018), "paint-black-wood", "x", 5, bevel=0.0022)])
    wires = []; m = "metal-chrome-polished"; r = 0.0017; z = -0.040
    for x in (-0.185, 0.185):                                  # end hoops, screwed to the underside of the board by small eyes
        wires.append(rod("hoop", round_corners([(x, -0.056, 0.0), (x, -0.056, z), (x, 0.056, z), (x, 0.056, 0.0)], 0.007, 4), r, m, 8))
        for y in (-0.056, 0.056): wires.append(place(lathe("plate", [(0, -0.0016), (0.0050, -0.0016), (0.0060, -0.0006), (0.0060, 0)], m, segments=14), (x, y, 0)))
    for y in (-0.056, 0.056): wires.append(rod("rail", [(-0.185, y, z - 2 * r), (0.185, y, z - 2 * r)], r, m, 8))
    for x in SLOTS:                                            # the pair of wires a foot rests on, closed at the wall and bent apart at the front
        a = 0.0125; wires.append(rod("slot", round_corners([(x - a - 0.009, -0.069, z - 0.001), (x - a, -0.054, z), (x - a, 0.060, z), (x + a, 0.060, z), (x + a, -0.054, z), (x + a + 0.009, -0.069, z - 0.001)], 0.008, 4), r, m, 8))
    fuse("rack", wires)
