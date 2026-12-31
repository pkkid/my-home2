"""An open shelf of pale pine: four posts with gray caps, end rails, three shelves near the top, and a wire cross at the back."""
from garagekit import *


def build():
    P = "wood-pine-pale"; w, d, h = 0.58, 0.30, 1.65; a, b = 0.032, 0.044; X, Y = w / 2, d / 2; p = []; g = [0]
    def bd(lo, hi, al, bev=0.0022): g[0] += 1; k = g[0]; return board(lo, hi, P, al, (k * 0.381 % 1, k * 0.617 % 1), bev)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, y0 = sx * X, sy * Y; lo, hi = (min(x0, x0 - sx * a), min(y0, y0 - sy * b)), (max(x0, x0 - sx * a), max(y0, y0 - sy * b)); p.append(bd((lo[0] + 0.0008, lo[1] + 0.0008, 0.006), (hi[0] - 0.0008, hi[1] - 0.0008, h - 0.022), "z"))
            p += [plate(rrect(lo[0], lo[1], hi[0], hi[1], 0.003, 3), 0.028, "plastic-gray-tool", 0.0022, "xy", h - 0.028, role="dynamic"), plate(rrect(lo[0], lo[1], hi[0], hi[1], 0.003, 3), 0.012, "plastic-gray-tool", 0.0015, "xy", 0, role="dynamic")]
        for z in (0.16, 0.99, 1.16, 1.49): p.append(bd((min(sx * (X - 0.006), sx * (X - 0.026)), -Y + b - 0.001, z - 0.062), (max(sx * (X - 0.006), sx * (X - 0.026)), Y - b + 0.001, z - 0.020), "y"))      # the rails that carry the boards
    for z in (0.99, 1.16, 1.49):
        n = 4; bw = (d - 0.004) / n
        for k in range(n): y = -Y + 0.002 + k * bw; inner = 0 < k < n - 1; e = X - 0.001 if inner else X - a - 0.0010; p.append(bd((-e, y + 0.0012, z - 0.0195), (e, y + bw - 0.0012, z), "x"))
        for sy in (-1, 1):
            for sx in (-1, 1): p.append(screw((sx * X, sy * (Y - 0.022), z - 0.041), (sx, 0, 0), 0.0045, "steel-galvanized"))
    yb = Y - 0.020; c = [((-X + 0.016, 0.20), (X - 0.016, 0.94)), ((X - 0.016, 0.20), (-X + 0.016, 0.94))]
    for k, (q, r) in enumerate(c): p.append(pipe([(q[0], yb + k * 0.004, q[1]), (r[0], yb + k * 0.004, r[1])], 0.0021, "steel-galvanized", bend=0, segments=8, role="dynamic"))
    p.append(turned([(0, 0), (0.016, 0), (0.016, 0.002), (0, 0.002)], (0, yb - 0.004, 0.57), (0, 1, 0), "steel-galvanized", 20, role="dynamic")); fuse("shelf", p, "shell")
