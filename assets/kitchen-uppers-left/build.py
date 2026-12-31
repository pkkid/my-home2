"""White wall cabinets around the microwave. See ../kitchen-cabinet-kit/kitchenkit.py. z 0 is the underside, 1.372 above the floor."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.61, 'dd', True)]


def build():
    P, H = run(UNITS, 0.0, 0.762, 0.305, False, arch=True, shelves=[0.262, 0.505])
    for part in (run([(0.61, 1.372, "dd", False)], 0.381, 0.762, 0.305, False, arch=True), run([(1.372, 1.677, "dr", False)], 0, 0.762, 0.305, False, arch=True)): P += part[0]; H += part[1]
    P.append(crown([(0, 0.305), (0, 0), (1.677, 0)], 0.748, None, (0.7071, -0.7071))); finish("cabinets", P); finish("hardware", H) if H else None; move_all(-0.8385, -0.1225)
