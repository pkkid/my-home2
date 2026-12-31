"""A low stand of light wood: two boards on four square legs."""
from kidkit import *


def build():
    g = "wood-pine-pale"; W, D, H = 0.24, 0.145, 0.36; board("top", (-W, -D, H - 0.018), (W, D, H), g, "x", 0.0030, 3); board("shelf", (-W + 0.012, -D + 0.012, 0.100), (W - 0.012, D - 0.012, 0.116), g, "x", 0.0022, 7); parts = []
    for i, (x, y) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))): a, b = x * (W - 0.014), y * (D - 0.014); parts.append(board("leg", (min(a, a - x * 0.028), min(b, b - y * 0.028), 0), (max(a, a - x * 0.028), max(b, b - y * 0.028), H - 0.018), g, "z", 0.0024, 11 + i))
    for y in (-1, 1): b = y * (D - 0.019); parts.append(board("rail", (-W + 0.042, min(b, b - y * 0.016), H - 0.056), (W - 0.042, max(b, b - y * 0.016), H - 0.018), g, "x", 0.0016, 20 + y))
    for x in (-1, 1): a = x * (W - 0.019); parts.append(board("rail", (min(a, a - x * 0.016), -D + 0.042, H - 0.056), (max(a, a - x * 0.016), D - 0.042, H - 0.018), g, "y", 0.0016, 24 + x))
    fuse("legs", parts)
