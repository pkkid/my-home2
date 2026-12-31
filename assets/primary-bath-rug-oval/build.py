"""Long bath rug with round ends. Fine ribs run around in rings that follow its edge."""
from bl.common import *
from bathkit import *


def build():
    W, D, n = 1.30, .56, 12; r = D / 2; R = [[(x, y, 0) for x, y in rrect(W - .004, D - .004, r - .002, n)]]
    for i, z in ((0, .004), (0, .009), (.003, .014), (.009, .017)): R.append(lay(rrect(W - 2 * i, D - 2 * i, r - i - .0005, n), z))
    i = .016
    while i < r - .012: R += [lay(rrect(W - 2 * i, D - 2 * i, r - i - .0005, n), .0135), lay(rrect(W - 2 * i - .020, D - 2 * i - .020, r - i - .0105, n), .0175)]; i += .020
    o = loft("rug", R, "towel-terry-white", last=True, angle=80); outward(o); world_uv(o)
