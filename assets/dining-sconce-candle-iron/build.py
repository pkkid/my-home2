"""Black iron wall sconce: a leaf-shaped plate, a curled tail, a dish on a short arm, and a thick ivory candle."""
from shapes import *


def build():
    M = "metal-black-powder"; p = []; y = -0.070; pl = turned("plate", [(0, 0), (0.030, 0), (0.030, 0.004), (0.022, 0.008), (0, 0.010)], M, 28); pl.data.transform(Matrix.Diagonal((0.95, 2.0, 1, 1))); p.append(place(pl, (0, 0, 0.02), (0, -1, 0)))
    p.append(rod("arm", bend([(0, -0.006, 0.035), (0, -0.034, 0.045), (0, -0.060, 0.066), (0, y, 0.095), (0, y, 0.120)], 6), 0.0048, M, 10)); p.append(rod("tail", bend([(0, -0.006, 0.0), (0, -0.018, -0.060), (0, -0.032, -0.115), (0, -0.030, -0.160), (0.004, -0.016, -0.178), (0.012, -0.012, -0.166)], 6), [0.0055 - 0.0028 * i / 30 for i in range(31)], M, 10))
    p.append(place(turned("dish", [(0, 0), (0.010, 0), (0.030, 0.003), (0.046, 0.008), (0.0500, 0.0125), (0.0492, 0.0135), (0.044, 0.0105), (0.030, 0.0065), (0, 0.0055)], M, 36), (0, y, 0.118)))
    r = 0.0305; c = place(turned("candle", [(0, 0), (r, 0), (r, 0.094), (r - 0.0015, 0.0975), (r - 0.005, 0.0985), (r - 0.010, 0.0955), (0.006, 0.0915), (0, 0.0910)], "wax-ivory", 32), (0, y, 0.1235)); w = rod("wick", [(0, y, 0.2140), (0.001, y, 0.2215), (0.0032, y, 0.2275)], 0.0009, "plastic-black-matte", 6); fuse("sconce", p + [c, w])
