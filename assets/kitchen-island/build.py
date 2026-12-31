"""The island. Its drawers and doors look to -Y, toward the sink. Seen from there the stools stand at the left end."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.61, 'D/dl', True), (0.61, 1.12, 'D/dr', True)]


def build():
    LOOK["paint"] = BLUE; P, H = run(UNITS, 0.100, 0.884, 0.62, True, shelves=[0.40])
    for x, s in ((0, -1), (1.12, 1)):                            # flat end panels with a frame, and the back
        P.append(board((min(x, x + s * 0.014), 0.002, 0.10), (max(x, x + s * 0.014), 0.634, 0.884), seed=70))
        P += [board((min(x + s * 0.0138, x + s * 0.020), y0, z0), (max(x + s * 0.0138, x + s * 0.020), y1, z1), bevel=0.0018, seed=71) for y0, y1, z0, z1 in ((0.002, 0.075, 0.10, 0.884), (0.561, 0.634, 0.10, 0.884), (0.0748, 0.5612, 0.80, 0.884), (0.0748, 0.5612, 0.10, 0.19))]
    P.append(board((-0.014, 0.62, 0.10), (1.134, 0.634, 0.884), seed=75)); P += [board((a, 0.6338, z0), (b, 0.640, z1), bevel=0.0018, seed=76) for a, b, z0, z1 in ((-0.014, 0.06, 0.10, 0.884), (0.523, 0.597, 0.19, 0.80), (1.06, 1.134, 0.10, 0.884), (0.0598, 1.0602, 0.80, 0.884), (0.0598, 1.0602, 0.10, 0.19))]
    P.append(board((0, 0.60, 0), (1.12, 0.62, 0.1005), bevel=0, seed=78))
    finish("cabinets", P); finish("hardware", H) if H else None
    finish("counter", [top("counter", bathkit.rrect(1.55, 0.95, 0.006, corner=3, cx=0.37499999999999994, cy=0.43))]); move_all(-0.37499999999999994, -0.43)
