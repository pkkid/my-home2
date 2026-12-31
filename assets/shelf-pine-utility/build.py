"""Pine shelf on posts with peg holes."""
from cellarkit import *


def build():
    P = "wood-pine-pale"; W, D, H = 0.72, 0.40, 1.75; wood, holes = [], []
    for x in (-W / 2 + 0.019, W / 2 - 0.019):
        for y in (-D / 2 + 0.022, D / 2 - 0.022):
            wood.append(box("p", (x - 0.019, y - 0.022, 0), (x + 0.019, y + 0.022, H), P, 0.002)); post = wood[-1]; world_uv(post, "x")
            for k in range(14): c = lathe("h", [(0, 0), (0.004, 0)], "backing-black", segments=8, role="dynamic"); c.rotation_euler = (math.radians(90), 0, 0); c.location = (x, y - 0.0224, 0.12 + k * 0.12); holes.append(c)
    for n, z in enumerate((0.10, 0.52, 0.98, 1.36, 1.72)):
        for y in (-D / 2 + 0.050, D / 2 - 0.050): wood.append(box("r", (-W / 2 + 0.038, y - 0.010, z - 0.050), (W / 2 - 0.038, y + 0.010, z - 0.016), P, 0.0015))
        for k in range(4): a = -D / 2 + 0.004 + k * 0.0985; o = box("s", (-W / 2 + (0.0382 if k in (0, 3) else 0.004), a, z - 0.016), (W / 2 - (0.0382 if k in (0, 3) else 0.004), a + 0.094, z), P, 0.0015); shift(o, 0.17 * k + 0.31 * n, 0.13 * k); wood.append(o)
    join("shelf", wood); join("holes", holes)
