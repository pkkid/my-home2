"""The ottoman of the ivory armchair: a soft block with a crowned top, drawn in toward the floor."""
from molded import *


def body(X, Y, Z):
    s = 1 - 0.10 * (1 - ease(0.03, 0.26, Z)); crown = 0.020 * np.clip(1 - (X / 0.31) ** 2, 0, 1) * np.clip(1 - (Y / 0.25) ** 2, 0, 1); 
    return block(X / s, Y / s, Z, (-0.31, -0.25, 0.035), (0.31, 0.25, 0.410), 0.050) - crown * ease(0.25, 0.40, Z) + waves(X, Y, Z, 0.30, 0.0020, 4)


def build():
    o = solid("ottoman", body, (-0.33, -0.27, 0), (0.33, 0.27, 0.45), "fabric-linen-ivory", 3600, 0.0075, hide=lambda c, n: n.z < -0.9 and c.z < 0.06)
    parts = [o]
    for x in (-0.22, 0.22):
        for y in (-0.17, 0.17): f = box("foot", (x - 0.022, y - 0.022, 0), (x + 0.022, y + 0.022, 0.05), "wood-espresso", bevel=0.002); world_uv(f); parts.append(f)
    join("ottoman", parts)
