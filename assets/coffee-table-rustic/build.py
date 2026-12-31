"""Rustic coffee table: five long planks for the top, square black steel legs, and a plank shelf resting on two steel bars."""
from bl.common import *
from boards import planks

W, D, H, TOP = 1.285, 0.80, 0.42, 0.047
LEG, IN, SHELF, THICK = 0.055, 0.066, 0.115, 0.026            # leg width, distance from the end, top of the shelf, its thickness


def build():
    top = planks("top", (-W / 2, -D / 2, H - TOP), (W / 2, D / 2, H), "wood-plank-rustic", [2, 6, 3, 0, 4], widths=[1.02, 0.95, 1.05, 0.92, 1.06], every=0.05, edge=0.0016, gap=0.0002, uneven=0.0003, seed=4)
    join("top", top)
    x, w = W / 2 - 0.006, D / 2 - 0.008 - LEG - 0.012
    join("shelf", planks("shelf", (-x, -w, SHELF - THICK), (x, w, SHELF), "wood-plank-rustic", [5, 8, 10, 9], widths=[1, 1.06, 0.96, 1], every=0.1, edge=0.002, gap=0.001, seed=9))
    steel = []
    for sx in (-1, 1):
        a = sx * (W / 2 - IN - LEG / 2)
        for sy in (-1, 1):
            b = sy * (D / 2 - 0.008 - LEG / 2)
            steel.append(box("leg", (a - LEG / 2, b - LEG / 2, 0.004), (a + LEG / 2, b + LEG / 2, H - TOP - 0.004), "metal-black-powder", bevel=0.004))
            steel.append(box("foot", (a - 0.02, b - 0.02, 0), (a + 0.02, b + 0.02, 0.0045), "metal-black-powder", bevel=0.001))
        steel.append(box("plate", (a - LEG / 2, -D / 2 + 0.012, H - TOP - 0.0045), (a + LEG / 2, D / 2 - 0.012, H - TOP + 0.0002), "metal-black-powder", bevel=0.001))
        steel.append(box("bar", (a - 0.019, -D / 2 + 0.05, SHELF - THICK - 0.026), (a + 0.019, D / 2 - 0.05, SHELF - THICK + 0.0002), "metal-black-powder", bevel=0.002))
    join("legs", steel)
