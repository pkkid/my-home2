"""Piano bench: four square tapered legs, a lacquered apron, and a padded vinyl top with a welt."""
import math
from bl.common import *

W, D, H = 0.66, 0.34, 0.47


def build():
    top = H - 0.055
    wood = [box("apron", (-W / 2 + 0.012, -D / 2 + 0.012, top - 0.075), (W / 2 - 0.012, D / 2 - 0.012, top), "lacquer-black-gloss", bevel=0.003),
            box("lid", (-W / 2 + 0.002, -D / 2 + 0.002, top - 0.002), (W / 2 - 0.002, D / 2 - 0.002, top + 0.012), "lacquer-black-gloss", bevel=0.004)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            leg = box("leg", (-0.021, -0.021, 0), (0.021, 0.021, top - 0.001), "lacquer-black-gloss", bevel=0.003)
            for v in leg.data.vertices:                    # tapers toward the floor on the two inner sides
                k = 0.012 * max(0.0, 1 - v.co.z / (top - 0.08))
                if v.co.x * sx < 0: v.co.x += sx * k
                if v.co.y * sy < 0: v.co.y += sy * k
            leg.location = (sx * (W / 2 - 0.033), sy * (D / 2 - 0.033), 0); apply_transform(leg); wood.append(leg)
    join("bench-frame", wood)
    pad = pillow_box("bench-pad", (W - 0.012, D - 0.012), 0.043, "vinyl-black", crown=0.003, edge=0.013, corner=0.012, cells=0.03, bulge=0.002); pad.location = (0, 0, top + 0.012); apply_transform(pad)
