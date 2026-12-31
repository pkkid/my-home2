"""White two-piece toilet with a slim rectangular tank and a chrome button in two halves on its lid."""
from bl.common import *
from toilet import *

W, D, H, RIM = 0.38, 0.72, 0.735, 0.408
plan = lambda hw, f, b: poly([(-hw, f + 0.004), (0, f - 0.004), (hw, f + 0.004), (hw, b), (-hw, b)], [0.026, 0.40, 0.026, 0.012, 0.012])


def build():
    parts, front = tank(W, D, H, 0.178, plan, RIM + 0.004, taper=0.90); china = [bowl(D, RIM, D / 2 - 0.040)] + parts; hinges = seat_and_lid(D, RIM, 0.080, hw=0.182)
    caps = [turned("cap", [(0.0145, 0.0), (0.0145, 0.008), (0.0115, 0.0145), (0.006, 0.0175), (0, 0.018)], CHINA, segments=16, at=(s * 0.112, 0.085, 0.022)) for s in (-1, 1)]; base = box("seal", (-0.075, D / 2 - 0.140, RIM - 0.002), (0.075, D / 2 - 0.05, RIM + 0.006), "rubber-black", bevel=0)
    fuse("china", china + hinges + caps + [base], "shell"); fuse("supply", supply(D, -0.15, RIM + 0.004), "dynamic")
    y = D / 2 - 0.012 - 0.082; plate = stack("plate", [(rrect(0.064, 0.036, 0.005, cy=y), H - 0.002), (rrect(0.064, 0.036, 0.005, cy=y), H + 0.0012), (rrect(0.0615, 0.0335, 0.004, cy=y), H + 0.0024)], CHROME, role="dynamic", angle=40); plate.name = "plate"
    for name, x0, x1 in (("button-half", -0.0285, -0.0095), ("button-full", -0.0080, 0.0285)): o = stack(name, [(rrect(x1 - x0 - 2 * i, 0.0285 - 2 * i, 0.003, cx=(x0 + x1) / 2, cy=y), H + h) for i, h in ((0, 0.0010), (0, 0.0046), (0.0012, 0.0056), (0.004, 0.0058))], CHROME, role="dynamic", angle=40); pivot(o, ((x0 + x1) / 2, y, H))
