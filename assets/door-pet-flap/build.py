"""The basement door under the stairs, with a small pet flap. It hinges on the right and opens into the passage."""
from openkit import *

W, TOP, T, BRASS = 0.78, 1.92, 0.035, "metal-brass-polished"
X = W / 2 - 0.0135                                       # the hinge line
FLAP = (0.284, 0.150, 0.468, 0.362)                      # measured from the left edge of the leaf


def build():
    door_frame(-W / 2, W / 2, TOP, THIN, T); w = 0.753; a = -w - 0.0015; b = -0.0015; v = 0.235; m = 0.108; z1 = TOP - 0.0155
    d = leaf("door", a, b, 0.010, z1, T, panels=[(p, q, p + v, r) for p in (a + m, b - m - v) for q, r in ((0.440, 0.700), (0.875, 1.415), (1.515, z1 - 0.115))])
    x0, z0, x1, z1 = FLAP; x0 += a; x1 += a; c = (x0 + x1) / 2
    for side, y, out in (("in", 0.0, -1), ("out", T, 1)):
        parts = []; knob(a + 0.062, y, 0.93, out, BRASS, parts); join(f"knob-{side}", parts).parent = d
        walk = soft([(-0.002, -0.0005), (-0.002, 0.010), (0.013, 0.010), (0.016, 0.004), (0.016, -0.0005)], 0.0025); parts = [ring("f", rect(x0, z0, x1, z1), [(i, y + out * h) for i, h in (walk if out < 0 else walk[::-1])], "plastic-black-satin", role="dynamic")]
        for s in (x0 + 0.0055, x1 - 0.0055):
            for z in (z0 + 0.028, z1 - 0.028): parts.append(spun([(0, 0.0108), (0.0028, 0.0108), (0.0036, 0.0098)], s, y, z, out, "metal-black", 12))
        join(f"flap-frame-{side}", parts).parent = d
        lo, hi = sorted((y + out * 0.0005, y + out * 0.0045)); box(f"flap-{side}", (x0 + 0.018, lo, z0 + 0.018), (x1 - 0.018, hi, z1 - 0.020), "plastic-charcoal-shell", bevel=0.0015, role="dynamic").parent = d
        lo, hi = sorted((y + out * 0.003, y + out * 0.008)); box(f"flap-lip-{side}", (x0 + 0.030, lo, z0 + 0.021), (x1 - 0.030, hi, z0 + 0.030), "plastic-black-satin", bevel=0.002, role="dynamic").parent = d
    box("latch", (a - 0.0002, T * 0.24, 0.90), (a + 0.0012, T * 0.76, 0.96), BRASS, bevel=0.0005, role="dynamic").parent = d
    hinges("hinge", d, 0.0, -1, (0.19, 0.93, 1.66), BRASS, T, at=(X, -THIN, 0)); hang(d, X, -THIN); finish()
