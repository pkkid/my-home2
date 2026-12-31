"""Woven roman shade: a flat valance around a head board that stays, and thin linen that glows in the sun. Raised, the linen lies in soft folds under the valance."""
from bl.common import *
from bl.covers import roman
from lampkit import *

CLOTH, DROP = "linen-oatmeal-slub", 0.885      # down to just above the window sill


def shade(width, seed=1):
    rng = np.random.default_rng(seed); ph = rng.uniform(0, 6.28, 12); wave = lambda x, a, k: a * (math.sin(x * k + ph[0]) + 0.6 * math.sin(x * k * 2.3 + ph[1]) + 0.35 * math.sin(x * k * 4.1 + ph[2])) / 1.95
    W, D, TOP = width / 2, 0.040, 0.310
    # valance: one piece of cloth with folded ends, closed on top by the board
    r = 0.010; path = [(-W, D, 0), (-W, D * 0.35, 0), (-W, -D * 0.35, 0), (-W, -D + r, 0)] + [(-W + r - r * math.cos(a), -D + r - r * math.sin(a), 0) for a in (0.5, 1.05)] + [(-W + r + (2 * W - 2 * r) * i / 36, -D, 1) for i in range(37)] + [(W - r + r * math.sin(a), -D + r - r * math.cos(a), 0) for a in (0.5, 1.05)] + [(W, -D + r, 0), (W, -D * 0.35, 0), (W, D * 0.35, 0), (W, D, 0)]
    rows = []
    for z, soft in ((0.1200, 1.0), (0.1230, 1.0), (0.1500, 0.85), (0.1900, 0.6), (0.2400, 0.3), (0.2900, 0.06), (0.3060, 0.0), (TOP, 0.0)):
        rows.append([(x, y + (0.0035 * soft + (wave(x, 0.0032, 7.0) + 0.0016 * math.sin(x * 23 + z * 30 + ph[4])) * soft if f else 0.0022 * (1 if z > 0.309 else 0)), z + (wave(x, 0.0013, 5.0) * soft if z < 0.13 else 0)) for x, y, f in path])
    valance = shell("valance", rows, CLOTH, thick=0.0022, angle=60)
    hem = shell("valance-hem", [[(x * 0.9985, y + 0.0032, z) for x, y, z in row[4:-4]] for row in ([(p[0], p[1], 0.1212 + k * 0.0150) for p in rows[1 + k]] for k in range(2))], CLOTH, thick=0.0010, angle=60)
    fuse("valance", [valance, hem]); board = box("board", (-W + 0.004, -D + 0.006, 0.288), (W - 0.004, D, 0.3085), "paint-trim-white", 0.0015)
    roman(width, DROP, "linen-oatmeal-sheer", seed, "linen-oatmeal-tuck")


def build():
    shade(1.61)
