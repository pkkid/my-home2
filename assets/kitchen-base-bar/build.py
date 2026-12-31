"""White bar cabinet with room for a beverage fridge, quartz top. See ../kitchen-cabinet-kit/kitchenkit.py."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.6, 'D/dd', True)]


def build():
    P, H = run(UNITS, 0.1, 0.884, 0.6, True, shelves=[0.40])
    P += [board((-0.390, 0.585, 0), (0, 0.60, 0.884), bevel=0, seed=62)]
    finish("cabinets", P); finish("hardware", H) if H else None
    C = [top("counter", [(-0.392, -0.045), (0.612, -0.045), (0.612, 0.6), (-0.392, 0.6)], ())]
    C.append(splash((-0.392 + 0.0004, 0.6 - 0.020, TOP + 0.0296), (0.612 - 0.0004, 0.6, 1.014)))
    finish("counter", C); move_all(-0.3, -0.27749999999999997)
