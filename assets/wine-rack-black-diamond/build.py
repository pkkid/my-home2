"""Wall wine rack: slats that cross each other and form 14 diamond cells in a hexagon, and each slat runs a little past its last crossing, so the slanting sides are ribbed. Its back is where the wall is when it stands where the layout has it (0.07 behind the origin)."""
from bl.common import *
from tablekit import *


A, B, T, BACK, DEEP, OUT = 0.0612, 0.0565, 0.0060, 0.070, 0.200, 0.020        # half a cell across and up, slat thickness, how far a slat runs past its last crossing
ROWS = {3: (1, 3, 5, 7), 2: (2, 4, 6), 4: (2, 4, 6), 1: (3, 5), 5: (3, 5)}


def build():
    up, down = {}, {}
    for j, cs in ROWS.items():
        for i in cs:
            for c, a, b in ((i - j - 1, (i - 1, j), (i, j + 1)), (i - j + 1, (i, j - 1), (i + 1, j))): up.setdefault(c, []).extend([a, b])
            for c, a, b in ((i + j - 1, (i - 1, j), (i, j - 1)), (i + j + 1, (i, j + 1), (i + 1, j))): down.setdefault(c, []).extend([a, b])
    s = math.hypot(A, B); parts = []; z0 = OUT * B / s + T * 0.5 * A / s
    for k, (lines, sign) in enumerate(((up, 1), (down, -1))):
        for c, pts in sorted(lines.items()):
            a, b = min(pts), max(pts); p = Vector(((a[0] - 4) * A, 0, a[1] * B + z0)); q = Vector(((b[0] - 4) * A, 0, b[1] * B + z0)); L = (q - p).length / 2 + OUT; d = (q - p).normalized(); front = 0.0 if k else 0.0012
            o = board("slat", (-L, BACK - DEEP + front, -T / 2), (L, BACK - 0.0006 * k, T / 2), "paint-black-wood", "x", c * 7 + k, bevel=0.0012); o.data.transform(Matrix.Translation((p + q) / 2) @ Matrix.Rotation(-math.atan2(d.z, d.x), 4, "Y")); parts.append(o)
    fuse("rack", parts)
