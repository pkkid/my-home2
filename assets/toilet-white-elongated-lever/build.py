"""White two-piece toilet with an elongated bowl, a tank with clipped front corners, and a chrome lever on its front, on the left."""
from bl.common import *
from toilet import *

W, D, H, RIM = 0.45, 0.80, 0.745, 0.402
plan = lambda hw, f, b: poly([(-hw * 0.72, f), (0, f - 0.010), (hw * 0.72, f), (hw, f + 0.064), (hw, b), (-hw, b)], [0.10, 0.30, 0.10, 0.10, 0.010, 0.010])        # clipped front corners, front slightly bowed


def build():
    parts, front = tank(W, D, H, 0.196, plan, RIM + 0.004); china = [bowl(D, RIM, D / 2 - 0.045)] + parts; hinges = seat_and_lid(D, RIM, 0.098)
    caps = [turned("cap", [(0.0145, 0.0), (0.0145, 0.008), (0.0115, 0.0145), (0.006, 0.0175), (0, 0.018)], CHINA, segments=16, at=(s * 0.112, 0.085, 0.022)) for s in (-1, 1)]; base = box("seal", (-0.075, D / 2 - 0.150, RIM - 0.002), (0.075, D / 2 - 0.05, RIM + 0.006), "rubber-black", bevel=0)
    fuse("china", china + hinges + caps + [base], "shell"); fuse("supply", supply(D, -0.17, RIM + 0.004), "dynamic")
    x, y, z = -0.150, front - 0.006, H - 0.082; hub = turned("hub", [(0.0150, -0.012), (0.0150, 0.002), (0.0138, 0.0050), (0.0100, 0.0070), (0.0085, 0.0110), (0.0085, 0.0180), (0, 0.0190)], CHROME, segments=24, at=(x, y, z), toward=(0, -1, 0))
    line = [(-0.010, -0.013, 0.0005), (0.0, -0.0150, 0.0005), (0.012, -0.0165, 0.0002), (0.028, -0.0185, -0.001), (0.045, -0.0200, -0.003), (0.060, -0.0205, -0.005), (0.068, -0.0200, -0.0062), (0.0715, -0.0195, -0.0068)]; arm = sweep("arm", [(x + a, y + b, z + c) for a, b, c in line], [oval(p, q, 14, p=2.4) for p, q in ((0.0050, 0.0035), (0.0075, 0.0050), (0.0072, 0.0044), (0.0066, 0.0036), (0.0076, 0.0033), (0.0090, 0.0032), (0.0085, 0.0028), (0.0055, 0.0016))], CHROME, side=(0, 0, 1), angle=60)
    pivot(fuse("lever", [hub, arm], "dynamic"), (x, y, z))
