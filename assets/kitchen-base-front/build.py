"""White base cabinets, four drawers over four doors, quartz top. See ../kitchen-cabinet-kit/kitchenkit.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.73, 'DD/dd', True), (0.73, 1.46, 'DD/dd', False)]


def build():
    P, H = run(UNITS, 0.1, 0.884, 0.6, True, shelves=[0.40])
    finish("cabinets", P); finish("hardware", H) if H else None
    C = [top("counter", [(-0.012, -0.045), (1.46, -0.045), (1.46, 0.6), (-0.012, 0.6)], ())]
    C.append(splash((-0.012 + 0.0004, 0.6 - 0.020, TOP + 0.0296), (1.46 - 0.0004, 0.6, 1.014)))
    finish("counter", C); move_all(-0.73, -0.27749999999999997)
