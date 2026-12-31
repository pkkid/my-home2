"""Fresh air and exhaust of the furnace: two white plastic pipes that come out of the wall, one turned down at once, one led along the wall and then turned down. Open ends, dark inside."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "outside-kit"))
from outsidekit import *


M = "plastic-pvc-white"


def socket(at, d, r=0.0375, long=0.05): return place(turned("socket", [(r - 0.004, 0), (r, 0), (r, long), (r - 0.004, long)], M, 24), at, d)


def build():
    r = 0.030; p = []
    p += tube("down", elbow((0, 0, 0), (0, -0.20, 0), (-0.02, -0.215, -0.17), 0.065)[:-1] + [V((0, -0.205, -0.15))], r, M, 24, True); p += [socket((0, -0.10, 0), (0, -1, 0)), socket((0, -0.203, -0.09), (0, -0.02, -1))]
    a = elbow((0.10, 0, 0.035), (0.10, -0.13, 0.035), (0.70, -0.13, 0.035), 0.065); b = elbow((0.45, -0.13, 0.035), (0.70, -0.13, 0.035), (0.70, -0.22, -0.055), 0.07)[1:]
    b = [V((0.63, -0.13, 0.035)), V((0.665, -0.137, 0.030)), V((0.690, -0.158, 0.010)), V((0.700, -0.185, -0.020)), V((0.700, -0.235, -0.078))]; p += tube("along", a[:-1] + b, r, M, 24, True); p += [socket((0.165, -0.13, 0.035), (1, 0, 0)), socket((0.575, -0.13, 0.035), (1, 0, 0)), socket((0.700, -0.190, -0.026), (0, -0.05, -0.058), long=0.045)]
    p += [place(turned("ring", [(0.030, 0), (0.046, 0), (0.046, 0.004), (0.040, 0.007), (0.030, 0.007)], M, 28), (x, 0, z), (0, -1, 0)) for x, z in ((0, 0), (0.10, 0.035))]
    o = fuse("pipes", p); settle([o]); world_uv(o)
