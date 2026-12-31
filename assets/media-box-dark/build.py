"""Small matte black media box: a lid over a body with a thin shadow line, a smooth front strip, side vents, and rubber feet."""
from bl.common import *

W, D, H, B = 0.30, 0.22, 0.05, "plastic-black-matte"


def build():
    r = "dynamic" if W < 0.25 else "shell"; f = -D / 2
    base = box("base", (-W / 2 + 0.002, f + 0.003, 0.004), (W / 2 - 0.002, D / 2 - 0.001, 0.0175), B, bevel=0.0015, role=r); lid = box("lid", (-W / 2, f, 0.0185), (W / 2, D / 2, H), B, bevel=0.0028, role=r)
    parts = [base, lid, box("seam", (-W / 2 + 0.004, f + 0.005, 0.016), (W / 2 - 0.004, D / 2 - 0.004, 0.0200), "rubber-black", bevel=0, role=r)]
    for s in (-1, 1):                                          # vents
        for k in range(9): x, y = s * W / 2, -0.056 + k * 0.014; cut(lid, (x - 0.002, y - 0.0045, 0.030), (x + 0.002, y + 0.0045, 0.0335))
    harden(lid, 40)
    parts += [box("strip", (-W / 2 + 0.012, f - 0.0004, 0.0245), (W / 2 - 0.012, f + 0.002, 0.0425), "lacquer-black-gloss", bevel=0.0004, role=r), box("button", (W / 2 - 0.034, f - 0.0014, 0.0315), (W / 2 - 0.022, f + 0.001, 0.0355), B, bevel=0.0006, role=r)]
    parts += [box("foot", (x - 0.009, y - 0.009, 0), (x + 0.009, y + 0.009, 0.0045), "rubber-black", bevel=0.001, role=r) for x in (-W / 2 + 0.03, W / 2 - 0.03) for y in (f + 0.03, D / 2 - 0.03)]
    world_uv(join("box", parts))
