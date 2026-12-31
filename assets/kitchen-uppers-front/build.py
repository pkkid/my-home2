"""White wall cabinets, four doors and a low pair over the refrigerator. See ../kitchen-cabinet-kit/kitchenkit.py. z 0 is the underside, 1.372 above the floor."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.73, 'dd', True)]


def build():
    P, H = run(UNITS, 0.0, 0.762, 0.305, False, arch=True, shelves=[0.262, 0.505])
    for part in (run([(0.73, 1.46, "dd", False)], 0, 0.762, 0.305, False, arch=True), run([(1.46, 2.40, "dd", False)], 0.44, 0.762, 0.305, False, arch=True)): P += part[0]; H += part[1]
    P.append(crown([(0, 0.305), (0, 0), (2.4, 0)], 0.748, None, None)); finish("cabinets", P); finish("hardware", H) if H else None; move_all(-1.2, -0.1225)
