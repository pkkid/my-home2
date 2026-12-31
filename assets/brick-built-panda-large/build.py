"""The big panda that sits at the left end of the mantel, all of bricks and studs."""
import sys
from bl.common import ROOT
sys.path.insert(0, str(ROOT / "assets/brick-kit"))
from mantelkit import *


from famkit import egg, near
def build():
    k = Kit()
    def fn(x, y, z):
        x, y, z = x / MM, y / MM, z / MM; a = abs(x); p = (a, y, z)
        if egg(p, (70, 14, 236), (23, 15, 22)) and not egg(p, (0, 0, 176), (90, 72, 66)): return "black"
        if egg(p, (0, 0, 176), (94, 76, 70)):                  # the head, with sleepy black patches, nose, and mouth
            if y < -30:
                if ((a - 42) / 22) ** 2 + ((z - 182 + (a - 42) * 0.55) / 12) ** 2 < 1: return "white" if abs(a - 36) < 5 and abs(z - 187) < 5 else "black"
                if (x / 15) ** 2 + ((z - 158) / 9) ** 2 < 1: return "black"
                if a < 17 and abs(z - 139) < 5: return "dark-gray"
            return "white"
        if near(p, [(84, 0, 112, 22), (102, -28, 74, 24), (92, -62, 44, 19)]): return "black"
        if near(p, [(66, -20, 24, 25), (88, -78, 22, 23)]): return "black"
        if egg(p, (0, 4, 62), (90, 76, 78)): return "black" if z > 102 or y > 24 or a > 62 else "white"
    k.sculpt((30, 26, 27), fn, seg=6); center([k.done()])
