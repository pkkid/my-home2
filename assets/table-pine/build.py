"""A plain honey pine table: planked top, four square legs, an apron set back. Long side is x."""
from famkit import *


def build():
    X, Y, H, T, L = 1.20, 0.75, 0.73, 0.028, 0.062; top = slab("table-top", rounded([(-X / 2, -Y / 2), (X / 2, -Y / 2), (X / 2, Y / 2), (-X / 2, Y / 2)], 0.012, 4), H - T, H, "wood-pine-honey", edge=0.004, seed=4, steps=3); parts = []; i = 0.012
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))): x, y = sx * (X / 2 - i), sy * (Y / 2 - i); parts.append(pine(box("leg", (min(x, x - sx * L), min(y, y - sy * L), 0), (max(x, x - sx * L), max(y, y - sy * L), H - T), "wood-pine-honey", bevel=0.0035), "z", k * 3 + 1, 0.17 * k))
    q = 0.020; z0, z1 = H - T - 0.085, H - T
    for k, s in enumerate((-1, 1)):
        y = s * (Y / 2 - i - q); parts.append(pine(box("apron", (-X / 2 + i + L, min(y, y - s * 0.020), z0), (X / 2 - i - L, max(y, y - s * 0.020), z1), "wood-pine-honey", bevel=0.002), "x", k * 2 + 5, 0.3 * k))
        x = s * (X / 2 - i - q); parts.append(pine(box("apron", (min(x, x - s * 0.020), -Y / 2 + i + L, z0), (max(x, x - s * 0.020), Y / 2 - i - L, z1), "wood-pine-honey", bevel=0.002), "y", k * 2 + 6, 0.4 * k + 0.2))
    fuse("table", [top] + parts)
