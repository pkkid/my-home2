"""White wall cabinet left of the kitchen window, two doors. See ../kitchen-cabinet-kit/kitchenkit.py. z 0 is the underside, 1.372 above the floor."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.58, 'dd', True)]


def build():
    P, H = run(UNITS, 0.0, 0.762, 0.305, False, arch=True, shelves=[0.262, 0.505])
    P.append(crown([(0, 0), (0.58, 0), (0.58, 0.305)], 0.748, (0.7071, 0.7071), None)); finish("cabinets", P); finish("hardware", H) if H else None; move_all(-0.29, -0.1225)
