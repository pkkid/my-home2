"""Three small peppers side by side in a low paper tray, to cook with."""
from groceries import *


def build():
    X, Y, P = 0.112, 0.040, []; s = lambda d, z, r=0.012: (-X + d, X - d, -Y + d, Y - d, r, z)
    P.append(loft("tray", [s(0.006, 0.0), s(0.004, 0.0015), s(-0.0010, 0.022), s(-0.0050, 0.0235), s(-0.0055, 0.0250), s(-0.0045, 0.0258), s(0.0005, 0.0245), s(0.0060, 0.0030), s(0.020, 0.0026)], "pulp-gray", plane="xy", k=4, caps=(True, True), hard=False, angle=50))
    for (skin, seed, turn_), x in zip((("pepper-red", 1, 20), ("pepper-yellow", 2, 80), ("pepper-red", 4, 200)), (-0.073, 0.0, 0.073)): P += [place(o, (x, 0, 0.0035), (4 if x else -5, 3 * (x > 0) - 2, turn_), 0.90) for o in pepper(skin, seed)]
    together("peppers", P, "dynamic")
