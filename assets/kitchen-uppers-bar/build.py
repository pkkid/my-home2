"""White wall cabinet over the bar with a rack for stemware. See ../kitchen-cabinet-kit/kitchenkit.py. z 0 is the underside, 1.372 above the floor."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "kitchen-cabinet-kit"))
from kitchenkit import *

UNITS = [(0, 0.98, 'dd', True)]


def build():
    P, H = run(UNITS, 0.0, 0.762, 0.305, False, arch=True, shelves=[0.262, 0.505])
    for x in (0.14, 0.24, 0.34, 0.44, 0.54, 0.64, 0.74, 0.84): P += [board((x - 0.004, 0.035, -0.022), (x + 0.004, 0.290, 0), PULL, 0, 80), board((x - 0.017, 0.035, -0.030), (x + 0.017, 0.290, -0.0216), PULL, 0.001, 81)]
    P.append(crown([(0, 0), (0.98, 0), (0.98, 0.305)], 0.748, None, None)); finish("cabinets", P); finish("hardware", H) if H else None; move_all(-0.49, -0.1225)
