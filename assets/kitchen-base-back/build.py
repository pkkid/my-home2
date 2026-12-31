"""White base cabinets under the window, sink and three fronts, quartz top. See ../kitchen-cabinet-kit/kitchenkit.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.914, 'F/dd', True), (0.914, 1.524, 'D/dd', True)]


HOLE = bathkit.rrect(0.742, 0.412, 0.022, corner=5, cx=0.457, cy=0.262)
HOLE_OUT = bathkit.rrect(2.1455, 0.645, 0.0015, corner=5, cx=0.46325, cy=0.27749999999999997)      # the top goes on over the dishwasher, 0.61 to the left


def build():
    P, H = run(UNITS, 0.1, 0.884, 0.6, True, shelves=[0.40])
    finish("cabinets", P); finish("hardware", H) if H else None
    C = [top("counter", HOLE_OUT, [HOLE])]
    C.append(splash((-0.6091, 0.6 - 0.020, TOP + 0.0296), (1.536 - 0.0004, 0.6, 1.014)))
    finish("counter", C); move_all(-0.762, -0.27749999999999997)
