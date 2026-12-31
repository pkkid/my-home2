"""Low table: a black wooden frame on square legs with two panes of beveled glass on top, a steel corner clip at each corner, and a black shelf below."""
from shapes import *


def build():
    M = "wood-black-brown-foil"; W, D, H = 0.60, 0.37, 0.450; p = []; r = 0.075; t = 0.050
    for s in (-1, 1): p.append(board("rail", (-W, s * D, H - 0.012 - t), (W, s * (D - r), H - 0.012), M, "x", 0.003, seed=s + 2)); p.append(board("rail", (s * W, -D + r, H - 0.012 - t), (s * (W - r), D - r, H - 0.012), M, "y", 0.003, seed=s + 5))
    p.append(board("mid", (-0.032, -D + r, H - 0.012 - t), (0.032, D - r, H - 0.012), M, "y", 0.003, seed=9)); p += [board("leg", (sx * (W - 0.006), sy * (D - 0.006), 0), (sx * (W - 0.076), sy * (D - 0.076), H - 0.012 - t), M, "z", 0.003, seed=20 + sx + 3 * sy) for sx in (-1, 1) for sy in (-1, 1)]
    p.append(board("shelf", (-W + 0.05, -D + 0.05, 0.120), (W - 0.05, D - 0.05, 0.145), M, "x", 0.003, seed=31)); fuse("table", p); g = []
    top = box("glass", (-W + 0.004, -D + 0.004, H - 0.0118), (W - 0.004, D - 0.004, H - 0.0018), "glass-clear", bevel=0.003, role="glass"); world_uv(top)
    clips = [turned("clip", [(0, 0), (0.011, 0), (0.011, 0.0010), (0.0095, 0.0018), (0, 0.0018)], "metal-chrome-brushed", 20) for _ in range(4)];
    for c in clips: world_uv(c)
    fuse("clips", [place(c, (sx * (W - 0.036), sy * (D - 0.036), H - 0.0018)) for c, (sx, sy) in zip(clips, ((-1, -1), (1, -1), (1, 1), (-1, 1)))])
